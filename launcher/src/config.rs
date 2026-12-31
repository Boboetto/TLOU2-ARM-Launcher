// SPDX-License-Identifier: GPL-2.0-or-later
//! `settings.json` is shared with the scripts that run the game; `launcher.json` is only ours.
use serde_json::{json, Map, Value};
use std::path::{Path, PathBuf};

pub struct Paths {
    pub home: PathBuf,
    pub settings: PathBuf,
    pub state: PathBuf,
    pub art: PathBuf,
}

impl Paths {
    pub fn new() -> Self {
        let home = PathBuf::from(std::env::var_os("HOME").unwrap_or_else(|| "/".into()));
        let xdg = |var: &str, def: &str| {
            let set = std::env::var_os(var).map(PathBuf::from).filter(|p| p.is_absolute());
            set.unwrap_or_else(|| home.join(def)).join("tlou2-arm")
        };
        Self {
            // The scripts look in these exact places: no XDG variables here.
            settings: home.join(".config/tlou2-arm/settings.json"),
            art: home.join(".local/share/tlou2-arm/art"),
            state: xdg("XDG_STATE_HOME", ".local/state"),
            home,
        }
    }
}

fn load(p: &Path) -> Map<String, Value> {
    match std::fs::read(p).ok().and_then(|b| serde_json::from_slice(&b).ok()) {
        Some(Value::Object(m)) => m,
        _ => Map::new(),
    }
}

/// Written aside and renamed: a power cut never leaves half a file.
pub fn save(p: &Path, v: &Value) -> std::io::Result<()> {
    if let Some(d) = p.parent() {
        std::fs::create_dir_all(d)?;
    }
    let tmp = p.with_extension("json.tmp");
    std::fs::write(&tmp, format!("{v:#}\n"))?;
    std::fs::rename(&tmp, p)
}

#[derive(Clone)]
pub struct Settings {
    pub language: String,
    pub height: i64,
    pub lights: String,
    /// "on" draws a picture between every two of the game.
    pub between: String,
    pub fps: i64,
    pub power: String,
    pub game_dir: String,
    /// Keys we do not know are kept: the other side may add some.
    all: Map<String, Value>,
}

impl Settings {
    pub fn load(p: &Path) -> Self {
        let all = load(p);
        let text = |k: &str, d: &str| all.get(k).and_then(Value::as_str).unwrap_or(d).to_string();
        let num = |k: &str, ok: &[i64], d: i64| all.get(k).and_then(Value::as_i64).filter(|v| ok.contains(v)).unwrap_or(d);
        let system = std::env::var("LANG").unwrap_or_default();
        let lang = LANGUAGES.iter().find(|l| system.starts_with(l.0)).map_or("en", |l| l.0);
        Self {
            language: text("language", lang),
            height: num("height", &HEIGHTS, 720),
            lights: text("lights", "full"),
            between: text("between", "off"),
            fps: num("fps", &FPS, 30),
            power: text("power", "balanced"),
            game_dir: text("game_dir", ""),
            all,
        }
    }

    pub fn save(&mut self, p: &Path) -> std::io::Result<()> {
        let new = json!({"language": self.language, "height": self.height, "lights": self.lights, "between": self.between, "fps": self.fps,
            "power": self.power, "game_dir": self.game_dir});
        if let Value::Object(m) = new {
            self.all.extend(m);
        }
        save(p, &Value::Object(self.all.clone()))
    }
}

pub const HEIGHTS: [i64; 5] = [480, 540, 720, 900, 1080];
/// "light" leaves out the dearest shadows and reflections.
pub const LIGHTS: [&str; 2] = ["full", "light"];
pub const FPS: [i64; 2] = [30, 60];
pub const POWER: [&str; 3] = ["powersave", "balanced", "performance"];
pub const LANGUAGES: [(&str, &str); 8] = [
    ("it", "Italiano"),
    ("en", "English"),
    ("fr", "Français"),
    ("de", "Deutsch"),
    ("es", "Español"),
    ("pt", "Português"),
    ("pl", "Polski"),
    ("ru", "Русский"),
];

pub struct State {
    pub source: Option<PathBuf>,
    pub prepared: bool,
    pub sound: bool,
    /// The question about Steam comes once.
    pub asked_steam: bool,
}

impl State {
    pub fn load(p: &Path) -> Self {
        let m = load(&p.join("launcher.json"));
        Self {
            source: m.get("source").and_then(Value::as_str).map(PathBuf::from),
            prepared: m.get("prepared").and_then(Value::as_bool).unwrap_or(false),
            sound: m.get("sound").and_then(Value::as_bool).unwrap_or(true),
            asked_steam: m.get("asked_steam").and_then(Value::as_bool).unwrap_or(false),
        }
    }

    pub fn save(&self, p: &Path) -> std::io::Result<()> {
        let source = self.source.as_ref().map(|s| s.to_string_lossy());
        save(&p.join("launcher.json"), &json!({"source": source, "prepared": self.prepared, "sound": self.sound, "asked_steam": self.asked_steam}))
    }
}
