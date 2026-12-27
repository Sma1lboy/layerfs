//! Refusing the `._` file macOS makes for `com.apple.provenance` (off by
//! default: [`ExportConfig::skip_provenance`](crate::ExportConfig)).
//!
//! For a process an application started, macOS sets that attribute inside the
//! open(2) that creates a file, which over NFSv3 costs a second CREATE, a
//! WRITE, a SETATTR and several GETATTRs. Refused, it tries once more and lets
//! the open succeed without the attribute.
//!
//! The request does not say which attribute it is for, and its credentials
//! are the user's own, so this is a guess: the first two `._` CREATEs after a
//! file's own CREATE. A process macOS does not tag (one launchd started, for
//! example) that sets an attribute on a file it just made is refused in its
//! place: its call fails with `EPERM`, and the attribute, quarantine
//! included, is not kept. Everything later is served as always.
use crate::kernel::Kernel;
use std::{
    collections::HashMap,
    time::{Duration, Instant},
};

/// macOS's attempts at one new file.
const ATTEMPTS: u8 = 2;
/// How long after a file's CREATE they are expected.
const WITHIN: Duration = Duration::from_secs(1);
/// New files remembered; past it the ones older than [`WITHIN`] are dropped.
const REMEMBERED: usize = 1024;

/// New files by (directory, name), with the attempts left to refuse.
#[derive(Default)]
pub(crate) struct NewFiles(HashMap<(u64, Vec<u8>), (u8, Instant)>);

impl Kernel {
    /// The export made the ordinary file `name`.
    pub(crate) fn provenance_expected(&self, parent: u64, name: &[u8]) {
        if !self.skip_provenance {
            return;
        }
        let mut companions = self.companions();
        let NewFiles(files) = &mut companions.new_files;
        if files.len() >= REMEMBERED {
            files.retain(|_, (_, made)| made.elapsed() < WITHIN);
        }
        files.insert((parent, name.to_vec()), (ATTEMPTS, Instant::now()));
    }
    /// Whether this CREATE of `companion`, a `._` name, is taken for macOS
    /// setting `com.apple.provenance`.
    pub(crate) fn provenance_refused(&self, parent: u64, companion: &[u8]) -> bool {
        if !self.skip_provenance {
            return false;
        }
        let key = (parent, companion[2..].to_vec());
        let mut companions = self.companions();
        let NewFiles(files) = &mut companions.new_files;
        let Some((left, made)) = files.get_mut(&key) else {
            return false;
        };
        let expected = made.elapsed() < WITHIN;
        *left -= 1;
        if *left == 0 || !expected {
            files.remove(&key);
        }
        expected
    }
}
