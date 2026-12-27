//! The macOS mount over a socket file: a real `mount_nfs` of the daemon's
//! own export, what it keeps, and the TCP mount it falls back to.
#![cfg(target_os = "macos")]
use crate::rig;
use layerfs_daemon::workspace::{
    ExportServing, ExportServingConfig, Helper, LocalMount, Mounter, Service,
};
use layerfs_history::WorkspaceId;
use layerfs_protocol::daemon::{CommitControl, Reply, Request, UnmountControl, WorkspaceToken};
use std::{
    fs,
    os::unix::fs::PermissionsExt,
    path::{Path, PathBuf},
    process::Command,
    sync::Arc,
    time::Duration,
};

struct Case {
    base: PathBuf,
    rig: rig::Rig,
    service: Arc<Service>,
    token: WorkspaceToken,
    /// The mount directory.
    at: PathBuf,
}
fn attach(name: &str, id: u8, mounter: Mounter, local: impl FnOnce(&Path) -> LocalMount) -> Case {
    let base = std::env::temp_dir().join(format!("layerfs-local-{name}-{}", std::process::id()));
    let _ = fs::remove_dir_all(&base);
    let (source, mounts) = (base.join("src"), base.join("mounts"));
    fs::create_dir_all(&source).unwrap();
    fs::create_dir_all(&mounts).unwrap();
    fs::write(source.join("README.md"), b"base\n").unwrap();
    let rig = rig::Rig::new(&source, &base.join("work"), Duration::from_secs(60));
    // SAFETY: neither call has a precondition.
    let (uid, gid) = unsafe { (libc::getuid(), libc::getgid()) };
    let mut config = ExportServingConfig::new(mounts, uid, gid, mounter);
    config.local = Some(local(&base));
    let service = rig.service(Arc::new(ExportServing::start(config)));
    let workspace = WorkspaceId::from_authority([id; 32]).unwrap();
    let branch = rig.branch;
    let bound = service.execute_control(&Request::Mount { workspace, branch });
    let Reply::Bound { token, .. } = bound.unwrap().reply else {
        panic!("not bound")
    };
    let attached = service.execute_control(&Request::Attach(token));
    let Reply::Ready(ready) = attached.unwrap().reply else {
        panic!("not ready")
    };
    Case {
        base,
        rig,
        service,
        token,
        at: ready.directory.into(),
    }
}
impl Case {
    fn commit(&self) {
        let reply = self
            .service
            .execute_control(&Request::Commit(CommitControl {
                caller: None,
                token: self.token,
                force: false,
                message: Some("m".into()),
                expected: None,
            }));
        assert!(matches!(reply.unwrap().reply, Reply::Committed(_)));
    }
    fn end(self) {
        let token = self.token;
        let ended = (self.service)
            .execute_control(&Request::Unmount(UnmountControl {
                token,
                discard: true,
            }))
            .unwrap();
        assert!(matches!(ended.reply, Reply::Unmounted(t) if t == token));
        let released = self.service.export_released(token).unwrap();
        drop(self.service);
        assert_eq!(self.rig.stop(released).1, 0);
        fs::remove_dir_all(&self.base).unwrap();
    }
}
fn xattr(words: &[&str], file: &Path) -> String {
    let ran = (Command::new("/usr/bin/xattr").args(words).arg(file))
        .output()
        .unwrap();
    assert!(ran.status.success(), "{words:?}: {ran:?}");
    String::from_utf8(ran.stdout).unwrap().trim().to_owned()
}
fn mounted_from(directory: &Path) -> Option<String> {
    let table = Command::new("/sbin/mount").output().unwrap().stdout;
    let at = format!(
        " on {} (",
        fs::canonicalize(directory.parent()?)
            .ok()?
            .join(directory.file_name()?)
            .display()
    );
    (String::from_utf8_lossy(&table).lines())
        .find_map(|line| Some(line.split_once(&at)?.0.to_owned()))
}

#[test]
fn a_socket_mount_keeps_attributes_and_the_bytes_of_eight_writers() {
    let mut folder = PathBuf::new();
    let case = attach("real", 51, Mounter::host(), |base| {
        let local = LocalMount::host(base).expect("the user's cache folder");
        folder.clone_from(&local.folder);
        local
    });
    let from = mounted_from(&case.at).expect("mounted");
    assert!(
        from.starts_with(&format!("<{}/", folder.display())),
        "{from}"
    );
    let mode = fs::metadata(&folder).unwrap().permissions().mode();
    assert_eq!(mode & 0o777, 0o700);

    // Attributes set right after the file was made, before any of its bytes.
    let tagged = case.at.join("tagged");
    fs::write(&tagged, b"").unwrap();
    xattr(&["-w", "user.note", "hello"], &tagged);
    let quarantine = "0081;00000000;Safari;";
    xattr(&["-w", "com.apple.quarantine", quarantine], &tagged);
    // macOS itself refuses a fork of a few bytes on an NFS mount.
    let fork = "52".repeat(300);
    xattr(&["-wx", "com.apple.ResourceFork", &fork], &tagged);

    let bytes = |thread: usize, file: usize| format!("{thread}/{file};").repeat(700);
    std::thread::scope(|scope| {
        for thread in 0..8 {
            let folder = case.at.join(format!("t{thread}"));
            scope.spawn(move || {
                fs::create_dir(&folder).unwrap();
                for file in 0..100 {
                    fs::write(folder.join(file.to_string()), bytes(thread, file)).unwrap();
                }
            });
        }
    });
    case.commit();
    for thread in 0..8 {
        for file in 0..100 {
            let read = fs::read_to_string(case.at.join(format!("t{thread}/{file}"))).unwrap();
            assert!(read == bytes(thread, file), "t{thread}/{file}");
        }
    }
    assert_eq!(xattr(&["-p", "user.note"], &tagged), "hello");
    assert_eq!(xattr(&["-p", "com.apple.quarantine"], &tagged), quarantine);
    let kept = xattr(&["-px", "com.apple.ResourceFork"], &tagged);
    assert_eq!(kept.replace([' ', '\n'], ""), fork);

    let at = case.at.clone();
    case.end();
    assert_eq!(mounted_from(&at), None);
    assert_eq!(fs::read_dir(&folder).unwrap().count(), 0, "socket left");
    fs::remove_dir(&folder).unwrap();
}

/// The TCP helper runs when the socket mount failed, and when the socket's
/// folder is one other users may enter; the export serves either way.
#[test]
fn tcp_is_used_when_the_socket_mount_fails_or_its_folder_is_open() {
    let shell = |line: String| Helper(vec!["sh".into(), "-c".into(), line]);
    for (id, open) in [(52, false), (53, true)] {
        let told = std::env::temp_dir().join(format!("layerfs-local-told-{}", std::process::id()));
        let _ = fs::remove_file(&told);
        let note = |word: &str| format!("echo {word} >> {}", told.display());
        let mounter = Mounter {
            mount: shell(note("tcp")),
            unmount: shell("true".into()),
            force: shell("true".into()),
            flush: None,
        };
        let case = attach("fallback", id, mounter, |base| {
            // Short enough for a socket path, unlike the temporary folder's.
            let folder = base.join("s");
            fs::create_dir(&folder).unwrap();
            let mode = if open { 0o755 } else { 0o700 };
            fs::set_permissions(&folder, fs::Permissions::from_mode(mode)).unwrap();
            LocalMount {
                folder,
                mount: shell(format!("{}; exit 1", note("socket"))),
            }
        });
        let ran = fs::read_to_string(&told).unwrap();
        let expected = if open { "tcp\n" } else { "socket\ntcp\n" };
        assert_eq!(ran, expected);
        assert_eq!(
            fs::read_dir(case.base.join("s")).unwrap().count(),
            usize::from(!open)
        );
        case.end();
        fs::remove_file(&told).unwrap();
    }
}
