// SPDX-License-Identifier: GPL-2.0-or-later
//! File chooser: folders and PKG files only.
use std::os::unix::fs::MetadataExt;
use std::path::{Path, PathBuf};

#[derive(Clone, Copy, PartialEq)]
pub enum Kind {
    Folder,
    Game,
    Pkg(u64),
}

pub struct Entry {
    pub name: String,
    pub path: PathBuf,
    pub kind: Kind,
}

pub struct Browser {
    /// None: the list of places to start from.
    pub dir: Option<PathBuf>,
    pub entries: Vec<Entry>,
    pub sel: usize,
    pub scroll: f32,
    places: Vec<(String, PathBuf)>,
}

impl Browser {
    pub fn new(home: &Path, home_name: &str) -> Self {
        let mut places = vec![(home_name.to_string(), home.to_path_buf())];
        for d in ["Scaricati", "Downloads", "Games"] {
            if home.join(d).is_dir() {
                places.push((d.to_string(), home.join(d)));
            }
        }
        // Memory cards and USB disks. The same one can stand under several names: it is listed once.
        let same = |p: &Path| std::fs::metadata(p).map(|m| (m.dev(), m.ino())).ok();
        let mut seen = vec![];
        let user = home.file_name().unwrap_or_default();
        for root in [Path::new("/run/media").join(user), "/run/media".into(), "/media".into(), "/mnt".into()] {
            for e in std::fs::read_dir(&root).into_iter().flatten().flatten() {
                let p = e.path();
                let empty = std::fs::read_dir(&p).map_or(true, |mut d| d.next().is_none());
                if p.is_dir() && !empty && e.file_name() != user && !seen.contains(&same(&p)) {
                    seen.push(same(&p));
                    places.push((e.file_name().to_string_lossy().into_owned(), p));
                }
            }
        }
        let mut b = Self { dir: None, entries: vec![], sel: 0, scroll: 0.0, places };
        b.list();
        b
    }

    fn list(&mut self) {
        let mut v: Vec<Entry> = match &self.dir {
            None => self
                .places
                .iter()
                .map(|(n, p)| Entry { name: n.clone(), path: p.clone(), kind: Kind::Folder })
                .collect(),
            Some(d) => std::fs::read_dir(d).into_iter().flatten().flatten().filter_map(|e| Self::entry(&e.path())).collect(),
        };
        if self.dir.is_some() {
            v.sort_by_key(|e| (matches!(e.kind, Kind::Folder), e.name.to_lowercase()));
        }
        self.entries = v;
        self.sel = 0;
        self.scroll = 0.0;
    }

    fn entry(p: &Path) -> Option<Entry> {
        let name = p.file_name()?.to_string_lossy().into_owned();
        if name.starts_with('.') {
            return None;
        }
        let kind = if p.is_dir() {
            if p.join("eboot.bin").is_file() {
                Kind::Game
            } else {
                Kind::Folder
            }
        } else if p.extension().is_some_and(|e| e.eq_ignore_ascii_case("pkg")) {
            Kind::Pkg(p.metadata().ok()?.len())
        } else {
            return None;
        };
        Some(Entry { name, path: p.to_path_buf(), kind })
    }

    /// Opens the chosen folder, or returns the game that was picked.
    pub fn open(&mut self) -> Option<PathBuf> {
        let e = self.entries.get(self.sel)?;
        if e.kind != Kind::Folder {
            return Some(e.path.clone());
        }
        self.dir = Some(e.path.clone());
        self.list();
        None
    }

    /// False when there is nothing above.
    pub fn up(&mut self) -> bool {
        let Some(old) = self.dir.take() else { return false };
        if !self.places.iter().any(|(_, p)| *p == old) {
            self.dir = old.parent().map(Path::to_path_buf);
        }
        self.list();
        self.sel = self.entries.iter().position(|e| e.path == old).unwrap_or(0);
        true
    }
}
