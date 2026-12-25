// SPDX-License-Identifier: GPL-2.0-or-later
//! Runs `tlou2-prepare` and `tlou2-play` and reads what they print; puts the power profile back afterwards.
use std::io::{BufRead, BufReader};
use std::os::unix::process::CommandExt;
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::mpsc::{channel, Receiver};
use std::time::{Duration, Instant};

#[derive(Debug, PartialEq)]
pub enum Line {
    Progress(f64, f64, String),
    Done,
    Error(String),
    Other,
}

pub fn parse(line: &str) -> Line {
    let line = line.trim();
    let (word, rest) = line.split_once(' ').unwrap_or((line, ""));
    match word {
        "PROGRESS" => {
            let mut p = rest.trim_start().splitn(3, ' ');
            let mut num = || p.next().and_then(|v| v.parse::<f64>().ok()).filter(|v| v.is_finite() && *v >= 0.0);
            match (num(), num()) {
                (Some(a), Some(b)) => Line::Progress(a, b, p.next().unwrap_or("").trim().to_string()),
                _ => Line::Other,
            }
        }
        "DONE" => Line::Done,
        "ERROR" => Line::Error(rest.trim().to_string()),
        _ => Line::Other,
    }
}

#[derive(Debug, PartialEq)]
pub enum End {
    Ok,
    Stopped,
    Failed(String),
}

pub struct Job {
    child: Child,
    rx: Receiver<Line>,
    log: PathBuf,
    error: Option<String>,
    done: bool,
    stop: Option<Instant>,
    started: Instant,
    pub part: f64,
    pub text: String,
    /// Where this phase began, to tell how long is left.
    mark: (Instant, f64, f64),
}

/// The scripts: a folder given by hand, next to the launcher, or in PATH.
fn find(name: &str) -> Option<PathBuf> {
    let given = std::env::var_os("TLOU2_ARM_BIN").map(PathBuf::from);
    let own = std::env::current_exe().ok().and_then(|p| p.parent().map(Path::to_path_buf));
    let path = std::env::var_os("PATH").unwrap_or_default();
    given.into_iter().chain(own).chain(std::env::split_paths(&path)).map(|d| d.join(name)).find(|p| p.is_file())
}

pub fn available(name: &str) -> bool {
    find(name).is_some()
}

/// For a script that answers at once: the words after DONE, or those after ERROR.
pub fn once(name: &str, arg: &str) -> Result<String, String> {
    let exe = find(name).ok_or_else(|| format!("{name}: ?"))?;
    let out = Command::new(&exe).arg(arg).stdin(Stdio::null()).output().map_err(|e| e.to_string())?;
    let text = String::from_utf8_lossy(&out.stdout);
    let last = text.lines().last().unwrap_or("").trim();
    match last.strip_prefix("DONE") {
        Some(rest) => Ok(rest.trim().to_string()),
        None => Err(last.strip_prefix("ERROR").unwrap_or(last).trim().to_string()),
    }
}

impl Job {
    pub fn start(name: &str, args: &[&Path], state: &Path) -> Result<Self, String> {
        let exe = find(name).ok_or_else(|| format!("{name}: ?"))?;
        std::fs::create_dir_all(state).map_err(|e| e.to_string())?;
        let log = state.join(format!("{name}.log"));
        let file = std::fs::File::create(&log).map_err(|e| e.to_string())?;
        let mut cmd = Command::new(&exe);
        cmd.args(args).stdin(Stdio::null()).stdout(Stdio::piped()).stderr(file).process_group(0);
        // SAFETY: prctl is async-signal-safe. If the launcher dies, the script gets SIGTERM and cleans up.
        unsafe {
            cmd.pre_exec(|| {
                libc::prctl(libc::PR_SET_PDEATHSIG, libc::SIGTERM);
                Ok(())
            });
        }
        let mut child = cmd.spawn().map_err(|e| format!("{}: {e}", exe.display()))?;
        let out = child.stdout.take().ok_or("stdout")?;
        let (tx, rx) = channel();
        std::thread::spawn(move || {
            for l in BufReader::new(out).split(b'\n').map_while(Result::ok) {
                if tx.send(parse(&String::from_utf8_lossy(&l))).is_err() {
                    break;
                }
            }
        });
        let now = Instant::now();
        Ok(Self {
            child,
            rx,
            log,
            error: None,
            done: false,
            stop: None,
            started: now,
            part: 0.0,
            text: String::new(),
            mark: (now, 0.0, 0.0),
        })
    }

    fn read(&mut self) {
        while let Ok(l) = self.rx.try_recv() {
            match l {
                Line::Progress(a, total, text) => {
                    self.part = if total > 0.0 { (a / total).min(1.0) } else { 0.0 };
                    // "part 3 of 550" and "part 4 of 550" are the same phase.
                    let phase = |t: &str| t.chars().filter(|c| !c.is_ascii_digit()).collect::<String>();
                    if total != self.mark.2 || phase(&text) != phase(&self.text) {
                        self.mark = (Instant::now(), self.part, total);
                    }
                    self.text = text;
                }
                Line::Done => self.done = true,
                Line::Error(e) => self.error = Some(e),
                Line::Other => {}
            }
        }
    }

    pub fn poll(&mut self) -> Option<End> {
        self.read();
        if self.stop.is_some_and(|t| t.elapsed() > Duration::from_secs(20)) {
            self.signal(libc::SIGKILL);
        }
        let status = self.child.try_wait().ok()??;
        // The last lines may still be on their way from the reader.
        std::thread::sleep(Duration::from_millis(30));
        self.read();
        if let Some(e) = self.error.take() {
            return Some(End::Failed(e));
        }
        if self.done || (status.success() && self.stop.is_none()) {
            return Some(End::Ok);
        }
        if self.stop.is_some() {
            return Some(End::Stopped);
        }
        let log = std::fs::read(&self.log).unwrap_or_default();
        let log = String::from_utf8_lossy(&log);
        let last = log.lines().rev().find(|l| !l.trim().is_empty()).unwrap_or("").trim().to_string();
        Some(End::Failed(if last.is_empty() { status.to_string() } else { last }))
    }

    fn signal(&self, sig: i32) {
        unsafe { libc::kill(-(self.child.id() as i32), sig) };
    }

    pub fn stop(&mut self) {
        if self.stop.is_none() {
            self.stop = Some(Instant::now());
            self.signal(libc::SIGTERM);
        }
    }

    pub fn stopping(&self) -> bool {
        self.stop.is_some()
    }

    pub fn age(&self) -> f32 {
        self.started.elapsed().as_secs_f32()
    }

    /// Seconds left in this phase, once there is enough to tell.
    pub fn left(&self) -> Option<u64> {
        let (at, from, _) = self.mark;
        let (secs, done) = (at.elapsed().as_secs_f64(), self.part - from);
        (secs > 8.0 && done > 0.01).then(|| (secs / done * (1.0 - self.part)) as u64)
    }
}

fn profile(args: &[&str]) -> Option<String> {
    let out = Command::new("powerprofilesctl").args(args).stdin(Stdio::null()).stderr(Stdio::null()).output().ok()?;
    out.status.success().then(|| String::from_utf8_lossy(&out.stdout).trim().to_string())
}

/// Changes the power profile for one game. The old one is on disk first, so even after a crash it comes back.
pub fn power_on(want: &str, state: &Path) {
    let name = if want == "powersave" { "power-saver" } else { want };
    let Some(old) = profile(&["get"]) else { return };
    if old == name || std::fs::create_dir_all(state).is_err() {
        return;
    }
    if std::fs::write(state.join("power-before"), &old).is_ok() {
        profile(&["set", name]);
    }
}

/// Also called when the launcher starts.
pub fn power_back(state: &Path) {
    let f = state.join("power-before");
    if let Ok(old) = std::fs::read_to_string(&f) {
        if profile(&["set", old.trim()]).is_some() {
            let _ = std::fs::remove_file(&f);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn lines() {
        assert_eq!(parse("PROGRESS 3 10 Estraggo i file"), Line::Progress(3.0, 10.0, "Estraggo i file".into()));
        assert_eq!(parse("PROGRESS 3 10"), Line::Progress(3.0, 10.0, String::new()));
        assert_eq!(parse("PROGRESS x 10 a"), Line::Other);
        assert_eq!(parse("DONE\r"), Line::Done);
        assert_eq!(parse("ERROR spazio finito"), Line::Error("spazio finito".into()));
        assert_eq!(parse("PROGRESSO 1 2"), Line::Other);
        assert_eq!(parse(""), Line::Other);
    }
}
