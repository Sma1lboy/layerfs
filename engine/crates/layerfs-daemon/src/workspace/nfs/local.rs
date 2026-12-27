//! Mounting an export over a socket file instead of loopback TCP. The macOS
//! client sends the same calls; each round trip costs less.
use super::helper::{Address, Helper, Helpers, Ran};
use layerfs_nfs::Server;
use std::{
    io::{self, Read},
    os::unix::{
        fs::{DirBuilderExt, MetadataExt},
        net::UnixListener,
    },
    path::{Path, PathBuf},
    sync::Arc,
};

/// The longest socket path `mount_nfs` takes: macOS `sun_path` and its NUL.
const PATH_LIMIT: usize = 103;

/// Where this daemon keeps its sockets, and the mount helper that uses them.
#[derive(Clone, Debug)]
pub struct LocalMount {
    /// This daemon's alone: it is emptied at the daemon's start. Its parent is
    /// a folder only the daemon's user may enter.
    pub folder: PathBuf,
    /// `{socket}`, `{export}` and `{dir}` in its words are replaced.
    pub mount: Helper,
}
impl LocalMount {
    /// macOS only: a folder in the user's own cache folder, which the system
    /// keeps at mode 0700 and which, unlike the temporary folder, it does not
    /// clear of files unused for days. `daemon` tells this daemon's folder
    /// from another's.
    pub fn host(daemon: &Path) -> Option<Self> {
        use std::hash::{BuildHasher, BuildHasherDefault, DefaultHasher};
        let own = BuildHasherDefault::<DefaultHasher>::default().hash_one(daemon);
        let options = super::export::macos_options();
        Some(Self {
            folder: user_cache()?
                .join("layerfs-nfs")
                .join(format!("{own:016x}")),
            mount: Helper(vec![
                "/sbin/mount_nfs".into(),
                "-o".into(),
                format!("proto=ticotsord,port={{socket}},mountport={{socket}},{options}"),
                "<{socket}>:{export}".into(),
                "{dir}".into(),
            ]),
        })
    }
    /// Serves `server` on a new socket and mounts it. None when the socket
    /// could not be made.
    pub(super) fn mount(
        &self,
        server: &mut Server,
        helpers: &Arc<Helpers>,
        directory: &str,
    ) -> Option<Ran> {
        let served = self.bind().and_then(|(listener, path)| {
            server.also_on(listener)?;
            Ok(path)
        });
        let path = match served {
            Ok(path) => path,
            Err(error) => {
                eprintln!("LAYERFS_NFS_LOCAL using TCP: socket: {error}");
                return None;
            }
        };
        let ran = helpers.run(&self.mount, &Address::of(server).at(path), directory);
        if let Ran::Busy(detail) | Ran::Failed(detail) | Ran::Signaled(detail) = &ran {
            eprintln!("LAYERFS_NFS_LOCAL using TCP: mount: {detail}");
        }
        Some(ran)
    }
    fn bind(&self) -> io::Result<(UnixListener, String)> {
        std::fs::DirBuilder::new()
            .recursive(true)
            .mode(0o700)
            .create(&self.folder)?;
        // Another user's folder, or one others may enter, is not used.
        let found = std::fs::symlink_metadata(&self.folder)?;
        let own = nix::unistd::geteuid().as_raw();
        if !found.is_dir() || found.uid() != own || found.mode() & 0o077 != 0 {
            return Err(io::Error::other("the socket folder is open to others"));
        }
        let mut name = [0; 4];
        std::fs::File::open("/dev/urandom")?.read_exact(&mut name)?;
        let path = (self.folder).join(format!("{:08x}", u32::from_ne_bytes(name)));
        let text = (path.to_str())
            .filter(|text| text.len() <= PATH_LIMIT && !text.contains([',', '<', '>', ' ']))
            .ok_or_else(|| io::Error::other("the socket path is too long or has a separator"))?
            .to_owned();
        Ok((UnixListener::bind(&path)?, text))
    }
}

/// `/var/folders/../C/`, by the system's own tool: this crate has no unsafe
/// code to call `confstr` with.
fn user_cache() -> Option<PathBuf> {
    if !cfg!(target_os = "macos") {
        return None;
    }
    let output = std::process::Command::new("/usr/bin/getconf")
        .arg("DARWIN_USER_CACHE_DIR")
        .output()
        .ok()?;
    let folder = PathBuf::from(String::from_utf8(output.stdout).ok()?.trim_end());
    (output.status.success() && folder.is_absolute()).then_some(folder)
}
