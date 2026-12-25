// SPDX-License-Identifier: GPL-2.0-or-later
//! Recognises the user's own copy: reads only the small headers of a PKG or of a game folder.
use std::fs::File;
use std::io::{Read, Seek, SeekFrom};
use std::os::unix::ffi::OsStrExt;
use std::path::{Path, PathBuf};

pub const SUPPORTED: [&str; 2] = ["CUSA10249", "CUSA07820"];
pub const GIB: u64 = 1 << 30;
/// Room for the recompiled code, its objects and the caches.
const WORK_SPACE: u64 = 4 * GIB;

#[derive(Clone, Debug, PartialEq)]
pub enum Problem {
    NotPkg,
    NotGame,
    OtherGame(String),
    Patch,
    Unreadable(String),
}

#[derive(Clone, Debug)]
pub struct Game {
    pub source: PathBuf,
    pub is_pkg: bool,
    pub title_id: String,
    pub version: String,
    pub size: u64,
}

fn sfo(data: &[u8], key: &str) -> Option<String> {
    let u16_at = |o: usize| Some(u16::from_le_bytes(data.get(o..o + 2)?.try_into().ok()?) as usize);
    let u32_at = |o: usize| Some(u32::from_le_bytes(data.get(o..o + 4)?.try_into().ok()?) as usize);
    if data.get(..4)? != b"\0PSF" {
        return None;
    }
    let (keys, values, count) = (u32_at(8)?, u32_at(12)?, u32_at(16)?);
    for i in 0..count.min(256) {
        let e = 20 + i * 16;
        let name = data.get(keys.checked_add(u16_at(e)?)?..)?;
        let name = &name[..name.iter().position(|b| *b == 0)?];
        if name == key.as_bytes() {
            let at = values.checked_add(u32_at(e + 12)?)?;
            let v = data.get(at..at.checked_add(u32_at(e + 4)?)?)?;
            let v = v.split(|b| *b == 0).next()?;
            return Some(String::from_utf8_lossy(v).into_owned());
        }
    }
    None
}

fn accept(source: &Path, is_pkg: bool, id: String, version: String, size: u64) -> Result<Game, Problem> {
    if !SUPPORTED.contains(&id.as_str()) {
        return Err(Problem::OtherGame(id));
    }
    Ok(Game { source: source.to_path_buf(), is_pkg, title_id: id, version, size })
}

fn from_pkg(path: &Path) -> Result<Game, Problem> {
    let io = |e: std::io::Error| Problem::Unreadable(e.to_string());
    let mut f = File::open(path).map_err(io)?;
    let size = f.metadata().map_err(io)?.len();
    let mut h = [0u8; 0x80];
    f.read_exact(&mut h).map_err(|_| Problem::NotPkg)?;
    if h[..4] != *b"\x7fCNT" {
        return Err(Problem::NotPkg);
    }
    let be = |b: &[u8], o: usize| u32::from_be_bytes([b[o], b[o + 1], b[o + 2], b[o + 3]]);
    // Content id: "EP9000-CUSA10249_00-..."
    let content = String::from_utf8_lossy(&h[0x40..0x64]).into_owned();
    let mut id = content.get(7..16).unwrap_or("").to_string();
    let mut version = String::new();
    // Entry 0x1000 is param.sfo: it tells a patch from the whole game.
    let mut table = vec![0u8; be(&h, 0x10).min(4096) as usize * 32];
    let read = f.seek(SeekFrom::Start(be(&h, 0x18) as u64)).and_then(|_| f.read_exact(&mut table));
    if read.is_ok() {
        if let Some(e) = table.chunks(32).find(|e| be(e, 0) == 0x1000) {
            let mut data = vec![0u8; be(e, 20).min(1 << 20) as usize];
            if f.seek(SeekFrom::Start(be(e, 16) as u64)).and_then(|_| f.read_exact(&mut data)).is_ok() {
                if sfo(&data, "CATEGORY").is_some_and(|c| c.starts_with("gp")) {
                    return Err(Problem::Patch);
                }
                id = sfo(&data, "TITLE_ID").unwrap_or(id);
                version = sfo(&data, "APP_VER").unwrap_or_default();
            }
        }
    }
    accept(path, true, id, version, size)
}

fn from_dir(path: &Path) -> Result<Game, Problem> {
    if !path.join("eboot.bin").is_file() {
        return Err(Problem::NotGame);
    }
    let data = std::fs::read(path.join("sce_sys/param.sfo")).map_err(|_| Problem::NotGame)?;
    let id = sfo(&data, "TITLE_ID").ok_or(Problem::NotGame)?;
    accept(path, false, id, sfo(&data, "APP_VER").unwrap_or_default(), 0)
}

pub fn inspect(path: &Path) -> Result<Game, Problem> {
    if path.is_dir() {
        from_dir(path)
    } else {
        from_pkg(path)
    }
}

impl Game {
    pub fn space_needed(&self) -> u64 {
        self.size + WORK_SPACE
    }

    /// Where a PKG can be installed: the home and the disk the PKG is on, if they differ.
    pub fn destinations(&self, home: &Path) -> Vec<PathBuf> {
        if !self.is_pkg {
            return vec![self.source.clone()];
        }
        let mut out = vec![home.join("Games").join(&self.title_id)];
        if let Some(dir) = self.source.parent() {
            if device(dir) != device(home) && writable(dir) {
                out.push(dir.join(&self.title_id));
            }
        }
        out
    }
}

fn device(p: &Path) -> Option<u64> {
    use std::os::unix::fs::MetadataExt;
    std::fs::metadata(p).ok().map(|m| m.dev())
}

fn writable(p: &Path) -> bool {
    std::ffi::CString::new(p.as_os_str().as_bytes()).is_ok_and(|c| unsafe { libc::access(c.as_ptr(), libc::W_OK) == 0 })
}

/// Free bytes on the disk that holds `p`, which may not exist yet.
pub fn free_space(p: &Path) -> u64 {
    let Some(p) = p.ancestors().find(|a| a.exists()) else { return 0 };
    let Ok(c) = std::ffi::CString::new(p.as_os_str().as_bytes()) else { return 0 };
    // SAFETY: statvfs fills the zeroed struct, which is plain data.
    unsafe {
        let mut s: libc::statvfs = std::mem::zeroed();
        if libc::statvfs(c.as_ptr(), &mut s) != 0 {
            return 0;
        }
        s.f_bavail * s.f_frsize
    }
}

/// Memory and swap, in bytes.
pub fn memory() -> (u64, u64) {
    let text = std::fs::read_to_string("/proc/meminfo").unwrap_or_default();
    let get = |k: &str| {
        let line = text.lines().find(|l| l.starts_with(k))?;
        line.split_whitespace().nth(1)?.parse::<u64>().ok().map(|v| v * 1024)
    };
    (get("MemTotal:").unwrap_or(0), get("SwapTotal:").unwrap_or(0))
}

/// Whether Steam's list of other games has this launcher.
pub fn in_steam(home: &Path) -> bool {
    std::fs::read_dir(home.join(".local/share/Steam/userdata")).into_iter().flatten().flatten().any(|user| {
        let list = std::fs::read(user.path().join("config/shortcuts.vdf")).unwrap_or_default();
        list.windows(ID.len()).any(|w| w == ID)
    })
}
const ID: &[u8] = b"io.github.Boboetto.TLOU2ARM";

#[cfg(test)]
mod tests {
    use super::*;

    fn make_sfo(id: &str, category: &str) -> Vec<u8> {
        let items = [("APP_VER", "01.00"), ("CATEGORY", category), ("TITLE_ID", id)];
        let (mut keys, mut vals, mut idx) = (vec![], vec![], vec![]);
        for (k, v) in items {
            idx.extend((keys.len() as u16).to_le_bytes());
            idx.extend(0x204u16.to_le_bytes());
            idx.extend((v.len() as u32 + 1).to_le_bytes());
            idx.extend((v.len() as u32 + 1).to_le_bytes());
            idx.extend((vals.len() as u32).to_le_bytes());
            keys.extend(k.bytes().chain([0]));
            vals.extend(v.bytes().chain([0]));
        }
        let k = 20 + idx.len() as u32;
        let mut out = b"\0PSF\x01\x01\0\0".to_vec();
        out.extend(k.to_le_bytes());
        out.extend((k + keys.len() as u32).to_le_bytes());
        out.extend(3u32.to_le_bytes());
        out.extend(idx.into_iter().chain(keys).chain(vals));
        out
    }

    fn make_pkg(id: &str, category: &str) -> Vec<u8> {
        let s = make_sfo(id, category);
        let mut p = vec![0u8; 0x100];
        p[..4].copy_from_slice(b"\x7fCNT");
        p[0x10..0x14].copy_from_slice(&1u32.to_be_bytes());
        p[0x18..0x1c].copy_from_slice(&0x80u32.to_be_bytes());
        p[0x40..0x64].copy_from_slice(format!("EP9000-{id}_00-0000000000000000").as_bytes());
        p[0x80..0x84].copy_from_slice(&0x1000u32.to_be_bytes());
        p[0x90..0x94].copy_from_slice(&0x100u32.to_be_bytes());
        p[0x94..0x98].copy_from_slice(&(s.len() as u32).to_be_bytes());
        p.extend(s);
        p
    }

    fn check(name: &str, data: &[u8]) -> Result<Game, Problem> {
        let p = std::env::temp_dir().join(format!("tlou2-test-{}-{name}", std::process::id()));
        std::fs::write(&p, data).unwrap();
        let r = inspect(&p);
        std::fs::remove_file(&p).unwrap();
        r
    }

    #[test]
    fn pkg() {
        let g = check("ok", &make_pkg("CUSA10249", "gd")).unwrap();
        assert_eq!((g.title_id.as_str(), g.version.as_str(), g.is_pkg), ("CUSA10249", "01.00", true));
        assert_eq!(check("patch", &make_pkg("CUSA10249", "gp")).unwrap_err(), Problem::Patch);
        assert_eq!(check("other", &make_pkg("CUSA00001", "gd")).unwrap_err(), Problem::OtherGame("CUSA00001".into()));
        assert_eq!(check("junk", &[7; 300]).unwrap_err(), Problem::NotPkg);
        assert_eq!(check("short", b"\x7fCNT").unwrap_err(), Problem::NotPkg);
    }

    #[test]
    fn damaged_files_do_not_crash() {
        let good = make_pkg("CUSA10249", "gd");
        for i in 0..good.len() {
            let mut bad = good.clone();
            bad[i] = 0xff;
            let _ = sfo(&bad[0x100..], "TITLE_ID");
        }
        for n in 0..good.len() - 0x100 {
            let _ = sfo(&good[0x100..0x100 + n], "TITLE_ID");
        }
    }
}
