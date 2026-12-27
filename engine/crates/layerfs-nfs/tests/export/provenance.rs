//! `skip_provenance`: what it refuses, what it keeps, and what it loses. The
//! protocol test sends the calls macOS 27.3 sends for a new file.
use crate::client::Client;
use crate::rig;
use std::{fs, net::TcpListener, time::Duration};

/// `NFS3ERR_ACCES`.
const ACCES: u32 = 13;

fn served(name: &str, skip: bool, calls: impl FnOnce(&mut Client, &[u8])) {
    let base =
        std::env::temp_dir().join(format!("layerfs-prov-{name}-{skip}-{}", std::process::id()));
    let _ = fs::remove_dir_all(&base);
    fs::create_dir_all(base.join("src")).unwrap();
    fs::write(base.join("src/old"), b"old\n").unwrap();
    let mut rig = rig::Rig::new(
        &base.join("src"),
        &base.join("work"),
        Duration::from_secs(60),
    );
    rig.skip_provenance = skip;
    let listener = TcpListener::bind("127.0.0.1:0").unwrap();
    let server = rig.export(listener, 501, 20, false);
    let mut nfs = Client::connect(server.local_addr(), 501, 20);
    let root = nfs.mnt("/");
    calls(&mut nfs, &root);
    drop(nfs);
    assert_eq!(rig.stop(server.stop()).1, 0);
    fs::remove_dir_all(&base).unwrap();
}

#[test]
fn only_the_first_two_companions_of_a_new_file_are_refused() {
    served("first", true, |nfs, root| {
        // A file the export did not make keeps its attributes from the start.
        nfs.touch(root, b"._old", 0o644).unwrap();
        nfs.touch(root, b"new", 0o644).unwrap();
        for _ in 0..2 {
            assert_eq!(nfs.touch(root, b"._new", 0o644).err(), Some(ACCES));
        }
        // The user's own attribute comes after those two.
        let kept = nfs.touch(root, b"._new", 0o644).unwrap();
        nfs.write_all(&kept.handle, 0, b"attributes", 10);
        assert_eq!(nfs.read_all(&kept.handle, 100), b"attributes");
    });
}

/// The cost of the guess: a process macOS does not tag sends no attempts of
/// macOS's own, so its own first attribute is the one refused.
#[test]
fn an_untagged_process_loses_the_attribute_it_sets_on_a_new_file() {
    for skip in [false, true] {
        served("untagged", skip, |nfs, root| {
            nfs.touch(root, b"download", 0o644).unwrap();
            let quarantine = nfs.touch(root, b"._download", 0o644);
            assert_eq!(quarantine.err(), skip.then_some(ACCES));
        });
    }
}
