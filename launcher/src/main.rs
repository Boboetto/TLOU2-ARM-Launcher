// SPDX-License-Identifier: GPL-2.0-or-later
//! Launcher of TLOU2-ARM: choose your own copy, prepare it, play. Everything with a gamepad or a finger.
mod audio;
mod browse;
mod config;
mod game;
mod gfx;
mod job;
mod lang;
mod platform;

use audio::{Audio, Sound};
use browse::{Browser, Kind};
use config::{Paths, Settings, State};
use game::{Game, Problem, GIB};
use gfx::{Color, Font, Gfx, Scene, H, W};
use job::{End, Job};
use platform::{Dir, Input, Pads, Window};
use sdl3_sys::everything::*;
use std::path::{Path, PathBuf};
use std::time::{Duration, Instant};

const BONE: Color = [0.90, 0.88, 0.83, 1.0];
const ASH: Color = [0.62, 0.65, 0.66, 1.0];
/// Words on a bright button, and the dark glass of the panels.
const INK: Color = [0.055, 0.060, 0.068, 1.0];
const GLASS: Color = [0.030, 0.038, 0.047, 0.70];
const EMBER: Color = [0.89, 0.36, 0.20, 1.0];
/// Left margin of every screen.
const X: f32 = 130.0;
const ROWS: f32 = 8.0;
/// Lines of the settings.
const SETTINGS: usize = 7;

fn alpha(c: Color, a: f32) -> Color {
    [c[0], c[1], c[2], c[3] * a.clamp(0.0, 1.0)]
}

fn ease(x: f32) -> f32 {
    let x = x.clamp(0.0, 1.0);
    x * x * (3.0 - 2.0 * x)
}

fn follow(x: &mut f32, to: f32, rate: f32, dt: f32) {
    *x += (to - *x) * (1.0 - (-rate * dt).exp());
}

#[derive(Clone, Copy, PartialEq)]
enum Screen {
    Home,
    Browse,
    Check,
    Prepare,
    Ready,
    Settings,
    Launch,
}

#[derive(Clone, Copy, PartialEq)]
enum Act {
    Play,
    Steam(bool),
    Prepare,
    PrepareAnyway,
    Choose,
    Settings,
    Home,
    Quit,
    Stop,
    Close,
}

struct Dialog {
    title: String,
    text: String,
    options: Vec<(String, Act)>,
    sel: usize,
}

#[derive(Clone, Copy)]
enum Hit {
    Item(usize),
    Change(usize, Dir),
    Ok,
    Back,
}

struct App {
    paths: Paths,
    settings: Settings,
    state: State,
    screen: Screen,
    sel: usize,
    /// Seconds since the screen appeared, and since the choice moved.
    on_screen: f32,
    on_choice: f32,
    dialog: Option<Dialog>,
    browser: Option<Browser>,
    game: Option<Game>,
    places: Vec<PathBuf>,
    place: usize,
    job: Option<Job>,
    scene: Scene,
    shown_part: f32,
    dialog_fade: f32,
    drag: f32,
    hits: Vec<([f32; 4], Hit)>,
    pads: Pads,
    quit: bool,
    in_steam: bool,
}

fn bytes(n: u64) -> String {
    let g = n as f64 / GIB as f64;
    if g >= 10.0 {
        format!("{g:.0} GB")
    } else {
        format!("{g:.1} GB")
    }
}

impl App {
    fn tr(&self, it: &'static str, en: &'static str) -> &'static str {
        lang::tr(&self.settings.language, it, en)
    }

    fn short(&self, p: &Path) -> String {
        p.strip_prefix(&self.paths.home).map_or(p.display().to_string(), |p| format!("~/{}", p.display()))
    }

    fn go(&mut self, s: Screen) {
        self.screen = s;
        self.sel = 0;
        self.on_screen = 0.0;
        self.on_choice = 0.0;
        self.dialog = None;
    }

    fn save(&mut self) {
        let a = self.settings.save(&self.paths.settings);
        let b = self.state.save(&self.paths.state);
        if let Err(e) = a.and(b) {
            self.tell(self.tr("Non riesco a salvare", "Cannot save"), &e.to_string());
        }
    }

    fn tell(&mut self, title: &str, text: &str) {
        let ok = (self.tr("Va bene", "OK").to_string(), Act::Close);
        self.ask(title, text, vec![ok]);
    }

    fn ask(&mut self, title: &str, text: &str, options: Vec<(String, Act)>) {
        self.dialog = Some(Dialog { title: title.into(), text: text.into(), options, sel: 0 });
        self.on_choice = 0.0;
    }

    fn items(&self) -> Vec<(String, Act)> {
        let t = |it, en, a| (self.tr(it, en).to_string(), a);
        match self.screen {
            Screen::Home => {
                let mut v = vec![if self.state.prepared {
                    t("Gioca", "Play", Act::Play)
                } else if self.state.source.is_some() {
                    t("Riprendi", "Resume", Act::Prepare)
                } else {
                    t("Inizia", "Begin", Act::Choose)
                }];
                v.push(t("Impostazioni", "Settings", Act::Settings));
                if self.state.source.is_some() {
                    v.push(t("Cambia copia del gioco", "Change game copy", Act::Choose));
                }
                v.push(t("Esci", "Quit", Act::Quit));
                v
            }
            Screen::Check => vec![t("Prepara il gioco", "Prepare the game", Act::Prepare), t("Scegli un'altra copia", "Choose another copy", Act::Choose)],
            Screen::Ready => vec![t("Gioca", "Play", Act::Play), t("Torna al menu", "Back to the menu", Act::Home)],
            _ => vec![],
        }
    }

    fn count(&self) -> usize {
        match self.screen {
            Screen::Browse => self.browser.as_ref().map_or(0, |b| b.entries.len()),
            Screen::Settings => SETTINGS,
            // With two disks the first row chooses where to install.
            Screen::Check => 2 + (self.places.len() > 1) as usize,
            _ => self.items().len(),
        }
    }

    fn choose(&mut self, path: &Path) -> Sound {
        match game::inspect(path) {
            Ok(g) => {
                self.places = g.destinations(&self.paths.home);
                // Prefer the first disk with enough room.
                self.place = self.places.iter().position(|p| game::free_space(p) >= g.space_needed()).unwrap_or(0);
                self.game = Some(g);
                self.go(Screen::Check);
                self.sel = self.count() - 2;
                Sound::Accept
            }
            Err(p) => {
                let title = self.tr("Questa copia non va bene", "This copy cannot be used");
                let text = match p {
                    Problem::NotPkg => self.tr("Il file non è un PKG di PS4, oppure è incompleto.", "The file is not a PS4 PKG, or it is incomplete.").into(),
                    Problem::NotGame => self.tr("Nella cartella mancano eboot.bin o sce_sys/param.sfo.", "The folder lacks eboot.bin or sce_sys/param.sfo.").into(),
                    Problem::Patch => self.tr("È un aggiornamento, non il gioco intero. Scegli il PKG del gioco.", "This is an update, not the whole game. Choose the PKG of the game.").into(),
                    Problem::OtherGame(id) => format!("{} {}. {} {}.", self.tr("È", "This is"), if id.is_empty() { "?" } else { &id }, self.tr("Servono", "Needed:"), game::SUPPORTED.join(self.tr(" o ", " or "))),
                    Problem::Unreadable(e) => format!("{} {e}", self.tr("Non riesco a leggerlo:", "Cannot read it:")),
                };
                self.tell(title, &text);
                Sound::Wrong
            }
        }
    }

    fn missing(&mut self, name: &str) -> bool {
        if job::available(name) {
            return false;
        }
        let title = self.tr("Manca un componente", "A component is missing");
        let text = format!("{name}: {}", self.tr("non trovato. Deve stare nella stessa cartella del launcher.", "not found. It must be in the same folder as the launcher."));
        self.tell(title, &text);
        true
    }

    fn act(&mut self, a: Act) -> Sound {
        match a {
            Act::Close => self.dialog = None,
            Act::Home => self.go(Screen::Home),
            Act::Quit => self.quit = true,
            Act::Settings => self.go(Screen::Settings),
            Act::Choose => {
                self.browser = Some(Browser::new(&self.paths.home, self.tr("Cartella personale", "Home folder")));
                self.go(Screen::Browse);
            }
            Act::Stop => {
                self.dialog = None;
                if let Some(j) = &mut self.job {
                    j.stop();
                }
                return Sound::Back;
            }
            Act::Prepare | Act::PrepareAnyway => return self.prepare(a == Act::PrepareAnyway),
            Act::Play => return self.play(),
            Act::Steam(yes) => {
                self.dialog = None;
                self.state.asked_steam = true;
                self.save();
                if yes {
                    return self.steam(true);
                }
            }
        }
        Sound::Accept
    }

    /// Asked at the first start only, and not when the game is there already.
    fn ask_steam(&mut self) {
        if self.state.asked_steam || self.in_steam || !job::available("tlou2-steam") {
            return;
        }
        let title = self.tr("Aggiungere il gioco a Steam?", "Add the game to Steam?");
        let text = self.tr("Così lo trovi anche in modalità gioco. Lo chiedo solo ora: poi si fa dalle impostazioni.", "Then you find it in game mode too. Asked only once: later it is in the settings.");
        let options = vec![(self.tr("Aggiungi", "Add").to_string(), Act::Steam(true)), (self.tr("Non ora", "Not now").to_string(), Act::Steam(false))];
        self.ask(title, text, options);
    }

    fn steam(&mut self, add: bool) -> Sound {
        if self.missing("tlou2-steam") {
            return Sound::Wrong;
        }
        match job::once("tlou2-steam", if add { "add" } else { "remove" }) {
            Ok(answer) => {
                self.in_steam = add;
                if add {
                    let later = self.tr("Lo trovi tra i giochi non Steam al prossimo avvio di Steam.", "It is among the non-Steam games the next time Steam starts.");
                    self.tell(self.tr("Aggiunto a Steam", "Added to Steam"), if answer == "later" { later } else { "" });
                }
                Sound::Accept
            }
            Err(e) => {
                self.tell("Steam", &lang::script(&self.settings.language, &e));
                Sound::Wrong
            }
        }
    }

    fn prepare(&mut self, anyway: bool) -> Sound {
        if self.missing("tlou2-prepare") {
            return Sound::Wrong;
        }
        if let Some(g) = self.game.clone().filter(|_| self.screen == Screen::Check) {
            let place = self.places[self.place].clone();
            let (free, need) = (game::free_space(&place), g.space_needed());
            if free < need && !anyway {
                let title = self.tr("Lo spazio non basta", "Not enough space");
                let text = format!("{} {}, {} {}.", self.tr("Servono", "Needed:"), bytes(need), self.tr("liberi:", "free:"), bytes(free));
                let options = vec![
                    (self.tr("Indietro", "Back").to_string(), Act::Close),
                    (self.tr("Prova lo stesso", "Try anyway").to_string(), Act::PrepareAnyway),
                ];
                self.ask(title, &text, options);
                return Sound::Wrong;
            }
            self.settings.game_dir = place.to_string_lossy().into_owned();
            self.state.source = Some(g.source);
            self.state.prepared = false;
        }
        let Some(source) = self.state.source.clone() else { return Sound::Wrong };
        if !source.exists() {
            let title = self.tr("Non trovo più la tua copia", "Your copy is not there any more");
            self.tell(title, &source.to_string_lossy());
            return Sound::Wrong;
        }
        self.save();
        if self.dialog.is_some() && !anyway {
            return Sound::Wrong;
        }
        match Job::start("tlou2-prepare", &[&source], &self.paths.state) {
            Ok(j) => {
                self.job = Some(j);
                self.shown_part = 0.0;
                self.go(Screen::Prepare);
                platform::keep_awake(true);
                Sound::Accept
            }
            Err(e) => {
                self.tell(self.tr("Non parte", "It does not start"), &e);
                Sound::Wrong
            }
        }
    }

    fn play(&mut self) -> Sound {
        if self.missing("tlou2-play") {
            return Sound::Wrong;
        }
        if !Path::new(&self.settings.game_dir).join("eboot.bin").is_file() {
            let title = self.tr("Non trovo il gioco", "The game is not there");
            let text = format!("{}\n{}", self.settings.game_dir, self.tr("Se è su una scheda di memoria, controlla che sia inserita.", "If it is on a memory card, check that it is inserted."));
            self.tell(title, &text);
            return Sound::Wrong;
        }
        self.save();
        job::power_on(&self.settings.power, &self.paths.state);
        match Job::start("tlou2-play", &[], &self.paths.state) {
            Ok(j) => {
                self.job = Some(j);
                self.go(Screen::Launch);
                self.pads.focus_lost = None;
                self.pads.rumble(0.5, 350);
                platform::keep_awake(true);
                Sound::Play
            }
            Err(e) => {
                job::power_back(&self.paths.state);
                self.tell(self.tr("Non parte", "It does not start"), &e);
                Sound::Wrong
            }
        }
    }

    fn change(&mut self, row: usize, d: Dir) -> Option<Sound> {
        let step = |i: usize, n: usize| if d == Dir::Left { (i + n - 1) % n } else { (i + 1) % n };
        if self.screen == Screen::Check {
            if row == 0 && self.places.len() > 1 {
                self.place = step(self.place, self.places.len());
                return Some(Sound::Move(2));
            }
            return None;
        }
        let s = &mut self.settings;
        let at = |i: Option<usize>| i.unwrap_or(0);
        match row {
            0 => s.language = config::LANGUAGES[step(at(config::LANGUAGES.iter().position(|l| l.0 == s.language)), config::LANGUAGES.len())].0.into(),
            1 => s.height = config::HEIGHTS[step(at(config::HEIGHTS.iter().position(|v| *v == s.height)), config::HEIGHTS.len())],
            2 => s.lights = config::LIGHTS[step(at(config::LIGHTS.iter().position(|v| *v == s.lights)), 2)].into(),
            3 => s.between = if s.between == "on" { "off" } else { "on" }.into(),
            4 => s.power = config::POWER[step(at(config::POWER.iter().position(|v| *v == s.power)), 3)].into(),
            5 => self.state.sound = !self.state.sound,
            _ => return Some(self.steam(!self.in_steam)),
        }
        self.save();
        Some(Sound::Move(row + 1))
    }

    fn back(&mut self) -> Option<Sound> {
        if self.dialog.take().is_some() {
            return Some(Sound::Back);
        }
        match self.screen {
            Screen::Home | Screen::Launch => return None,
            Screen::Browse => {
                if !self.browser.as_mut().is_some_and(Browser::up) {
                    self.go(Screen::Home);
                }
                self.sel = self.browser.as_ref().map_or(0, |b| b.sel).min(self.count().max(1) - 1);
                if self.screen == Screen::Home {
                    self.sel = 0;
                }
            }
            Screen::Check => {
                self.go(Screen::Browse);
                self.sel = self.browser.as_ref().map_or(0, |b| b.sel);
            }
            Screen::Prepare => {
                if self.job.as_ref().is_some_and(Job::stopping) {
                    return None;
                }
                let title = self.tr("Interrompere?", "Stop here?");
                let text = self.tr("Il lavoro già fatto resta. Potrai riprendere da qui.", "What is done stays. You can resume from here.");
                let options = vec![(self.tr("Continua", "Keep going").to_string(), Act::Close), (self.tr("Interrompi", "Stop").to_string(), Act::Stop)];
                self.ask(title, text, options);
            }
            Screen::Ready | Screen::Settings => self.go(Screen::Home),
        }
        Some(Sound::Back)
    }

    fn accept(&mut self) -> Option<Sound> {
        if let Some(d) = &self.dialog {
            let a = d.options[d.sel].1;
            return Some(self.act(a));
        }
        match self.screen {
            Screen::Settings => self.change(self.sel, Dir::Right),
            Screen::Browse => {
                let b = self.browser.as_mut()?;
                b.sel = self.sel;
                if b.entries.is_empty() {
                    return None;
                }
                match b.open() {
                    Some(p) => Some(self.choose(&p)),
                    None => {
                        self.sel = 0;
                        self.on_choice = 0.0;
                        self.on_screen = 0.3;
                        Some(Sound::Move(3))
                    }
                }
            }
            Screen::Check if self.places.len() > 1 && self.sel == 0 => self.change(0, Dir::Right),
            _ => {
                let extra = self.count().saturating_sub(self.items().len());
                let a = self.items().get(self.sel.checked_sub(extra)?)?.1;
                Some(self.act(a))
            }
        }
    }

    /// The chosen line has a value to change.
    fn on_dial(&self) -> bool {
        self.screen == Screen::Settings || (self.screen == Screen::Check && self.places.len() > 1 && self.sel == 0)
    }

    fn input(&mut self, i: Input, gfx: &Gfx) -> Option<Sound> {
        // The first picture can be skipped.
        if self.screen == Screen::Home && self.scene.reveal < 0.7 && i != Input::Quit {
            self.scene.reveal = 0.7;
            self.on_screen = 10.0;
            return None;
        }
        match i {
            Input::Quit => {
                self.quit = true;
                None
            }
            Input::Ok => self.accept(),
            Input::Back => self.back(),
            // A large button above, the others side by side below it.
            Input::Nav(d) if self.dialog.is_none() && matches!(self.screen, Screen::Home | Screen::Ready) => {
                let n = self.count();
                let next = match (d, self.sel) {
                    (Dir::Up, _) => 0,
                    (Dir::Down, 0) => 1,
                    (Dir::Right, s) if s > 0 => (s % (n - 1)) + 1,
                    (Dir::Left, s) if s > 0 => (s + n - 3) % (n - 1) + 1,
                    (_, s) => s,
                };
                if next == self.sel || next >= n {
                    return None;
                }
                self.sel = next;
                self.on_choice = 0.0;
                Some(Sound::Move(next))
            }
            Input::Nav(d @ (Dir::Left | Dir::Right)) if self.dialog.is_none() && self.on_dial() => self.change(self.sel, d),
            // A page of the list at once.
            Input::Nav(d @ (Dir::Left | Dir::Right)) if self.dialog.is_none() && self.screen == Screen::Browse => {
                let last = self.count().checked_sub(1)?;
                let next = if d == Dir::Left { self.sel.saturating_sub(ROWS as usize) } else { (self.sel + ROWS as usize).min(last) };
                if next == self.sel {
                    return None;
                }
                self.sel = next;
                self.on_choice = 0.0;
                Some(Sound::Move(next))
            }
            Input::Nav(d) => {
                let n = self.dialog.as_ref().map_or(self.count(), |x| x.options.len());
                if n < 2 {
                    return None;
                }
                let down = matches!(d, Dir::Down | Dir::Right);
                let long = self.screen == Screen::Browse && self.dialog.is_none();
                let sel = self.dialog.as_mut().map_or(&mut self.sel, |x| &mut x.sel);
                let next = match (down, long) {
                    (true, true) => (*sel + 1).min(n - 1),
                    (false, true) => sel.saturating_sub(1),
                    (true, false) => (*sel + 1) % n,
                    (false, false) => (*sel + n - 1) % n,
                };
                if next == *sel {
                    return None;
                }
                *sel = next;
                self.on_choice = 0.0;
                Some(Sound::Move(next))
            }
            Input::Drag(dy) => {
                self.drag += dy;
                let moved = gfx.to_page(0.0, self.drag).1 - gfx.to_page(0.0, 0.0).1;
                if self.screen != Screen::Browse || moved.abs() < 86.0 {
                    return None;
                }
                let d = if self.drag > 0.0 { Dir::Up } else { Dir::Down };
                self.drag = 0.0;
                self.input(Input::Nav(d), gfx)
            }
            Input::Tap(x, y) => {
                self.drag = 0.0;
                let (x, y) = gfx.to_page(x, y);
                let inside = |r: &[f32; 4]| x >= r[0] && x <= r[0] + r[2] && y >= r[1] && y <= r[1] + r[3];
                match self.hits.iter().rev().find(|h| inside(&h.0))?.1 {
                    Hit::Ok => self.accept(),
                    Hit::Back => self.back(),
                    Hit::Change(i, d) => {
                        self.sel = i;
                        self.on_choice = 0.0;
                        self.change(i, d)
                    }
                    Hit::Item(i) => {
                        *self.dialog.as_mut().map_or(&mut self.sel, |d| &mut d.sel) = i;
                        self.on_choice = 0.0;
                        self.accept()
                    }
                }
            }
        }
    }

    /// Follows the running script. True when it is time to give the screen to the game.
    fn watch(&mut self) -> (bool, Option<Sound>) {
        let Some(j) = &mut self.job else { return (false, None) };
        if let Some(end) = j.poll() {
            let playing = self.screen == Screen::Launch;
            self.job = None;
            platform::keep_awake(false);
            if playing {
                job::power_back(&self.paths.state);
                self.come_back();
            }
            return (false, self.finished(end, playing));
        }
        // Once the game has its window ours goes away, with all its memory.
        let covered = self.pads.focus_lost.is_some_and(|t| t.elapsed() > Duration::from_millis(1500));
        let quiet = j.text.is_empty() && j.age() > 45.0;
        (self.screen == Screen::Launch && j.age() > 3.5 && (covered || quiet), None)
    }

    fn come_back(&mut self) {
        self.go(Screen::Home);
        self.scene = Scene { time: self.scene.time, ..Default::default() };
    }

    fn finished(&mut self, end: End, playing: bool) -> Option<Sound> {
        match end {
            End::Ok if playing => None,
            End::Ok => {
                self.state.prepared = true;
                self.go(Screen::Ready);
                self.save();
                self.pads.rumble(0.4, 500);
                Some(Sound::Ready)
            }
            End::Stopped => {
                self.go(Screen::Home);
                None
            }
            End::Failed(e) => {
                self.go(Screen::Home);
                let title = if playing {
                    self.tr("Il gioco si è chiuso con un errore", "The game closed with an error")
                } else {
                    self.tr("La preparazione si è fermata", "The preparation stopped")
                };
                let name = if playing { "tlou2-play" } else { "tlou2-prepare" };
                let log = self.paths.state.join(format!("{name}.log"));
                let e = lang::script(&self.settings.language, &e);
                let text = format!("{e}\n{} {}", self.tr("Dettagli in", "Details in"), self.short(&log));
                self.tell(title, &text);
                Some(Sound::Wrong)
            }
        }
    }

    fn update(&mut self, dt: f32) {
        self.on_screen += dt;
        self.on_choice += dt;
        let launch = self.screen == Screen::Launch;
        let s = &mut self.scene;
        s.time += dt;
        s.reveal = (s.reveal + dt * 0.45).min(1.0);
        let city = !matches!(self.screen, Screen::Home | Screen::Launch);
        let to = city as u8 as f32;
        s.mix = if to > s.mix { (s.mix + dt * 1.6).min(to) } else { (s.mix - dt * 1.6).max(to) };
        follow(&mut s.cam[0], self.pads.look[0], 3.0, dt);
        follow(&mut s.cam[1], self.pads.look[1], 3.0, dt);
        let dawn = match self.screen {
            Screen::Ready => 1.0,
            Screen::Prepare => 0.12 + 0.70 * self.shown_part,
            Screen::Home | Screen::Launch => s.dawn,
            _ => 0.30,
        };
        follow(&mut s.dawn, dawn, 0.8, dt);
        let dlg = self.dialog.is_some() as u8 as f32;
        follow(&mut self.dialog_fade, dlg, 9.0, dt);
        s.dim = self.dialog_fade * 0.55;
        if launch {
            let t = self.on_screen;
            s.push = ease(t / 3.4);
            s.black = ease((t - 1.5) / 1.6);
        }
        let part = self.job.as_ref().map_or(self.shown_part, |j| j.part as f32);
        follow(&mut self.shown_part, part, 2.5, dt);
        if let Some(b) = &mut self.browser {
            let top = (self.sel as f32 - ROWS / 2.0 + 0.5).clamp(0.0, (b.entries.len() as f32 - ROWS).max(0.0));
            follow(&mut b.scroll, top, 12.0, dt);
        }
    }

    // --- drawing ---

    /// How visible the n-th line of a screen is: they come in one after the other.
    fn arrive(&self, n: usize) -> f32 {
        ease((self.on_screen - 0.12 - n as f32 * 0.06) / 0.45) * (1.0 - self.dialog_fade).powi(2)
    }

    fn dust(&self, g: &mut Gfx) {
        let s = &self.scene;
        let vis = (1.0 - s.mix) * s.reveal * (1.0 - s.black);
        if vis < 0.01 {
            return;
        }
        let rnd = |i: u32, k: u32| {
            let mut v = (i.wrapping_mul(747_796_405) ^ k.wrapping_mul(2_891_336_453)).wrapping_add(k * 97 + 11);
            v = ((v >> ((v >> 28) + 4)) ^ v).wrapping_mul(277_803_737);
            ((v >> 22) ^ v) as f32 / u32::MAX as f32
        };
        for i in 0..64u32 {
            let near = rnd(i, 1).powi(4);
            let t = s.time * (0.008 + 0.022 * rnd(i, 2) + near * 0.03) + rnd(i, 3) * 7.0;
            let x = (rnd(i, 4) + t * 0.6 + 0.02 * (t * 23.0).sin()).fract() * 2120.0 - 100.0;
            let y = (rnd(i, 5) - t * 0.45 + 0.03 * (t * 17.0 + 1.0).sin()).rem_euclid(1.0) * 1200.0 - 60.0;
            let x = x - s.cam[0] * (10.0 + near * 90.0) + (x - W * 0.5) * s.push * (0.8 + near * 3.0);
            let twinkle = 0.55 + 0.45 * (s.time * (0.5 + rnd(i, 6)) + i as f32).sin();
            let a = vis * twinkle * if near > 0.25 { 0.045 } else { 0.50 };
            // Embers on the side of the sunset, cold dust on the other.
            let cold = ease((x - W * 0.40) / (W * 0.20));
            let mix = |warm: f32, blue: f32| warm + (blue - warm) * cold;
            let c = [1.0 - 0.30 * cold, mix(0.62, 0.82), mix(0.26, 0.95), a];
            g.dust(x, y, 3.5 + rnd(i, 7) * 4.5 + near * 85.0, (near * 3.0).min(1.0), c);
        }
    }

    fn heading(&self, g: &mut Gfx, text: &str) {
        let a = self.arrive(0);
        g.plate([X, 104.0, 6.0, 62.0], 3.0, alpha(EMBER, a));
        g.text(Font::Title, 84.0, 2.0, X + 30.0, 165.0, alpha(BONE, a), &text.to_uppercase());
    }

    /// Dark glass behind the words.
    fn panel(&self, g: &mut Gfx, r: [f32; 4], a: f32) {
        g.plate(r, 18.0, alpha(GLASS, a));
        g.outline(r, 18.0, alpha(BONE, a * 0.12));
    }

    /// How far the choice has moved onto the new place.
    fn arrived(&self) -> f32 {
        1.0 - (1.0 - (self.on_choice / 0.22).clamp(0.0, 1.0)).powi(3)
    }

    /// Button in the box `r`. The first one of a screen is `main`: larger letters.
    fn button(&mut self, g: &mut Gfx, i: usize, on: bool, r: [f32; 4], size: f32, a: f32, text: &str) {
        let main = size > 50.0;
        let round = r[3] / 2.0;
        if on {
            let t = self.arrived();
            let beat = 0.85 + 0.15 * (self.scene.time * 2.2).sin();
            g.glow(r, 46.0, alpha(EMBER, a * t * 0.42 * beat));
            g.plate(r, round, alpha(BONE, a * (0.35 + 0.65 * t)));
        } else {
            g.plate(r, round, alpha(GLASS, a * 0.85));
            g.outline(r, round, alpha(BONE, a * if main { 0.55 } else { 0.26 }));
        }
        let font = if main { Font::Title } else { Font::Bold };
        let (text, track, base) = if main { (text.to_uppercase(), 4.0, 0.355) } else { (text.to_string(), 0.4, 0.335) };
        let c = if on { INK } else { BONE };
        g.centred(font, size, track, r[0] + r[2] / 2.0, r[1] + r[3] / 2.0 + size * base, alpha(c, a), &text);
        self.hits.push((r, Hit::Item(i)));
    }

    /// Buttons side by side from the left. Returns nothing: a screen has at most one such line.
    fn buttons(&mut self, g: &mut Gfx, items: &[String], first: usize, sel: usize, at: [f32; 2], a: f32) {
        let mut x = at[0];
        for (i, text) in items.iter().enumerate() {
            let w = g.width(Font::Bold, 38.0, 0.4, text).max(150.0) + 76.0;
            self.button(g, i + first, sel == i + first, [x, at[1], w, 72.0], 38.0, a, text);
            x += w + 24.0;
        }
    }

    fn hints(&mut self, g: &mut Gfx, change: bool, ok: Option<&str>, back: Option<&str>) {
        let names = self.pads.labels();
        let (y, a) = (1030.0, self.arrive(4) * 0.95);
        let mut x = X;
        if change {
            x = g.text(Font::Bold, 34.0, 6.0, x, y, alpha(BONE, a), "‹›") + 14.0;
            x = g.text(Font::Body, 28.0, 0.0, x, y, alpha(ASH, a), self.tr("Cambia", "Change")) + 48.0;
        }
        for (text, hit, name, key) in [
            (ok, Hit::Ok, names.map(|n| n.0), self.tr("Invio", "Enter")),
            (back, Hit::Back, names.map(|n| n.1), "Esc"),
        ] {
            let Some(text) = text else { continue };
            let start = x;
            if let Some(n) = name {
                g.ring(x + 18.0, y - 10.0, 18.0, 2.2, alpha(BONE, a));
                g.centred(Font::Bold, 25.0, 0.0, x + 18.0, y - 1.0, alpha(BONE, a), n);
                x += 48.0;
            } else {
                x = g.text(Font::Bold, 28.0, 0.0, x, y, alpha(BONE, a), key) + 12.0;
            }
            x = g.text(Font::Body, 28.0, 0.0, x, y, alpha(ASH, a), text) + 48.0;
            self.hits.push(([start - 20.0, y - 60.0, x - start, 100.0], hit));
        }
    }

    /// A line of facts in a panel that is `w` wide: label left, value and note right of it.
    #[allow(clippy::too_many_arguments)]
    fn row(&mut self, g: &mut Gfx, y: f32, w: f32, a: f32, label: &str, value: &str, note: &str, bad: bool) {
        g.text(Font::Body, 36.0, 0.0, X + 40.0, y, alpha(ASH, a), label);
        let value = g.fit(Font::Bold, 38.0, value, 760.0);
        let end = g.text(Font::Bold, 38.0, 0.0, X + 400.0, y, alpha(BONE, a), &value);
        g.text(Font::Body, 32.0, 0.0, end + 24.0, y, alpha(if bad { EMBER } else { ASH }, a), note);
        g.hairline(X + 40.0, y + 28.0, w - 80.0, false, alpha(BONE, a * 0.12));
    }

    /// A row whose value changes with left and right.
    #[allow(clippy::too_many_arguments)]
    fn dial(&mut self, g: &mut Gfx, i: usize, y: f32, w: f32, a: f32, label: &str, value: &str) {
        let on = self.sel == i && self.dialog.is_none();
        let r = [X + 16.0, y - 55.0, w - 32.0, 80.0];
        if on {
            let t = self.arrived();
            g.plate(r, 12.0, alpha(BONE, a * 0.13 * t));
            g.plate([r[0], r[1] + 16.0, 5.0, r[3] - 32.0], 2.5, alpha(EMBER, a * t));
        } else {
            g.hairline(X + 40.0, y + 25.0, w - 80.0, false, alpha(BONE, a * 0.10));
        }
        let right = X + w - 48.0;
        let value = g.fit(Font::Bold, 40.0, value, 620.0);
        let vw = g.width(Font::Bold, 40.0, 0.0, &value);
        g.text(Font::Body, 40.0, 0.0, X + 44.0, y, alpha(if on { BONE } else { ASH }, a), label);
        g.text(Font::Bold, 40.0, 0.0, right - 40.0 - vw, y, alpha(BONE, a * if on { 1.0 } else { 0.8 }), &value);
        if on {
            g.text(Font::Bold, 46.0, 0.0, right - 18.0, y + 1.0, alpha(EMBER, a), "›");
            g.text(Font::Bold, 46.0, 0.0, right - 74.0 - vw, y + 1.0, alpha(EMBER, a), "‹");
        }
        let middle = right - 40.0 - vw / 2.0;
        self.hits.push((r, Hit::Change(i, Dir::Right)));
        self.hits.push(([middle - vw / 2.0 - 90.0, r[1], vw / 2.0 + 90.0, r[3]], Hit::Change(i, Dir::Left)));
    }

    fn draw(&mut self, g: &mut Gfx) {
        self.hits.clear();
        self.dust(g);
        match self.screen {
            Screen::Home => self.draw_home(g),
            Screen::Browse => self.draw_browse(g),
            Screen::Check => self.draw_check(g),
            Screen::Prepare => self.draw_prepare(g),
            Screen::Ready => self.draw_ready(g),
            Screen::Settings => self.draw_settings(g),
            Screen::Launch => self.draw_launch(g),
        }
        self.draw_dialog(g);
    }

    /// The title in the middle, with its top at `y`.
    fn title(&self, g: &mut Gfx, y: f32, a: f32) {
        if g.has_title {
            g.title_art(W / 2.0, y, 560.0, alpha(BONE, a));
        } else {
            g.centred(Font::Title, 122.0, 4.0, W / 2.0, y + 100.0, alpha(BONE, a), "THE LAST OF US");
            g.centred(Font::Title, 66.0, 6.0, W / 2.0, y + 176.0, alpha(BONE, a), self.tr("PARTE II", "PART II"));
        }
    }

    fn draw_home(&mut self, g: &mut Gfx) {
        let seen = ease((self.scene.reveal - 0.40) / 0.3) * (1.0 - self.scene.mix) * (1.0 - self.dialog_fade).powi(2);
        self.title(g, 560.0, seen);
        let items = self.items();
        let sel = if self.dialog.is_none() { self.sel } else { usize::MAX };
        let a = self.arrive(2) * ease((self.scene.reveal - 0.55) / 0.15);
        let w = (g.width(Font::Title, 62.0, 4.0, &items[0].0.to_uppercase()) + 150.0).max(400.0);
        self.button(g, 0, sel == 0, [(W - w) / 2.0, 800.0, w, 92.0], 62.0, a, &items[0].0);
        // The rest in one line below, around the middle.
        let widths: Vec<f32> = items[1..].iter().map(|t| g.width(Font::Bold, 32.0, 0.4, &t.0).max(90.0) + 56.0).collect();
        let mut x = (W - widths.iter().sum::<f32>() - 18.0 * (widths.len() - 1) as f32) / 2.0;
        for (i, (text, _)) in items.iter().enumerate().skip(1) {
            let a = a * self.arrive(i + 2);
            self.button(g, i, sel == i, [x, 916.0, widths[i - 1], 56.0], 32.0, a, text);
            x += widths[i - 1] + 18.0;
        }
        let line = if self.state.prepared {
            let lights = if self.settings.lights == "light" { self.tr("Leggere", "Light") } else { self.tr("Piene", "Full") };
            let leave = self.tr("Per uscire dal gioco: View + Menu per 2 secondi", "To leave the game: hold View + Menu for 2 seconds");
            format!("{}p   ·   {}: {}   ·   {leave}", self.settings.height, self.tr("Luci e ombre", "Lights and shadows"), lights.to_lowercase())
        } else if self.state.source.is_some() {
            self.tr("La preparazione riprende da dove era rimasta", "The preparation resumes where it was").into()
        } else {
            self.tr("Scegli la tua copia: un PKG o la cartella del gioco", "Choose your own copy: a PKG or the game folder").into()
        };
        g.centred(Font::Body, 27.0, 0.3, W / 2.0, 1024.0, alpha(BONE, a * 0.72), &line);
        let version = concat!("TLOU2-ARM ", env!("CARGO_PKG_VERSION"));
        let vw = g.width(Font::Body, 22.0, 0.5, version);
        g.text(Font::Body, 22.0, 0.5, W - 48.0 - vw, 1050.0, alpha(BONE, a * 0.40), version);
    }

    fn draw_browse(&mut self, g: &mut Gfx) {
        self.heading(g, self.tr("La tua copia", "Your copy"));
        let Some(b) = self.browser.take() else { return };
        let path = b.dir.as_ref().map(|d| self.short(d));
        let path = path.unwrap_or_else(|| self.tr("Scegli un PKG o una cartella con eboot.bin", "Choose a PKG or a folder with eboot.bin").into());
        let path = g.fit(Font::Body, 32.0, &path, 1300.0);
        g.text(Font::Body, 32.0, 0.0, X + 30.0, 222.0, alpha(ASH, self.arrive(1)), &path);
        let (w, tall) = (W - 2.0 * X, ROWS * 86.0 + 32.0);
        self.panel(g, [X, 260.0, w, tall], self.arrive(1));
        if b.entries.is_empty() {
            let t = self.tr("Qui non ci sono cartelle né PKG", "No folders or PKG files here");
            g.text(Font::Bold, 42.0, 0.0, X + 44.0, 338.0, alpha(ASH, self.arrive(2)), t);
        }
        for (i, e) in b.entries.iter().enumerate() {
            let line = i as f32 - b.scroll;
            if !(-0.9..ROWS).contains(&line) {
                continue;
            }
            let edge = (line + 1.0).min(ROWS - line).clamp(0.0, 1.0);
            let a = self.arrive(2 + line.max(0.0) as usize) * edge;
            let top = 276.0 + line * 86.0;
            let r = [X + 16.0, top, w - 32.0, 80.0];
            let on = self.sel == i && self.dialog.is_none();
            if on {
                let t = self.arrived();
                g.plate(r, 12.0, alpha(BONE, a * 0.13 * t));
                g.plate([r[0], r[1] + 16.0, 5.0, r[3] - 32.0], 2.5, alpha(EMBER, a * t));
            }
            let name = g.fit(Font::Bold, 42.0, &e.name, 1200.0);
            g.text(Font::Bold, 42.0, 0.0, X + 44.0, top + 54.0, alpha(if on { BONE } else { ASH }, a), &name);
            let note = match e.kind {
                Kind::Folder => "›".into(),
                Kind::Game => self.tr("cartella del gioco", "game folder").into(),
                Kind::Pkg(n) => format!("PKG   {}", bytes(n)),
            };
            let nw = g.width(Font::Body, 32.0, 0.0, &note);
            let c = if e.kind == Kind::Folder { ASH } else { EMBER };
            g.text(Font::Body, 32.0, 0.0, X + w - 48.0 - nw, top + 52.0, alpha(c, a), &note);
            self.hits.push((r, Hit::Item(i)));
        }
        if b.entries.len() as f32 > ROWS {
            // Where in the list we are.
            let n = b.entries.len() as f32;
            let (track, a) = (tall - 48.0, self.arrive(3));
            g.plate([X + w - 14.0, 284.0, 4.0, track], 2.0, alpha(BONE, a * 0.10));
            g.plate([X + w - 14.0, 284.0 + track * b.scroll / n, 4.0, track * ROWS / n], 2.0, alpha(BONE, a * 0.55));
        }
        self.browser = Some(b);
        self.hints(g, false, Some(self.tr("Apri", "Open")), Some(self.tr("Indietro", "Back")));
    }

    fn draw_check(&mut self, g: &mut Gfx) {
        self.heading(g, self.tr("Prima di partire", "Before we start"));
        let Some(game) = self.game.clone() else { return };
        let place = self.places[self.place].clone();
        let (free, need) = (game::free_space(&place), game.space_needed());
        let (ram, swap) = game::memory();
        let w = W - 2.0 * X;
        self.panel(g, [X, 240.0, w, 510.0], self.arrive(1));
        let mut y = 318.0;
        let name = format!("The Last of Us Part II   {} {}", game.title_id, game.version);
        self.row(g, y, w, self.arrive(1), self.tr("Gioco", "Game"), name.trim(), "", false);
        y += 92.0;
        let kind = if game.is_pkg { format!("PKG, {}", bytes(game.size)) } else { self.tr("cartella già estratta", "folder, already extracted").into() };
        self.row(g, y, w, self.arrive(2), self.tr("Copia", "Copy"), &kind, "", false);
        y += 92.0;
        let low = ram + swap < 15 * GIB;
        let note = if low { self.tr("poca: possibili chiusure improvvise", "low: the game may close suddenly") } else { self.tr("basta", "enough") };
        let mem = format!("{} + {} swap", bytes(ram), bytes(swap));
        self.row(g, y, w, self.arrive(3), self.tr("Memoria", "Memory"), &mem, note, low);
        y += 92.0;
        let bad = free < need;
        let note = format!("{} {}", self.tr(if bad { "non bastano, servono" } else { "bastano, servono" }, if bad { "not enough, needed:" } else { "enough, needed:" }), bytes(need));
        self.row(g, y, w, self.arrive(4), self.tr("Spazio libero", "Free space"), &bytes(free), &note, bad);
        y += 98.0;
        let shown = self.short(&place);
        let extra = (self.places.len() > 1) as usize;
        if extra == 1 {
            self.dial(g, 0, y, w, self.arrive(5), self.tr("Installa in", "Install in"), &shown);
        } else {
            self.row(g, y, w, self.arrive(5), self.tr("Cartella", "Folder"), &shown, "", false);
        }
        let items: Vec<String> = self.items().into_iter().map(|t| t.0).collect();
        let sel = if self.dialog.is_none() { self.sel } else { usize::MAX };
        self.buttons(g, &items, extra, sel, [X, 800.0], self.arrive(6));
        self.hints(g, extra == 1 && self.sel == 0, None, Some(self.tr("Indietro", "Back")));
    }

    fn draw_prepare(&mut self, g: &mut Gfx) {
        let a = self.arrive(1);
        self.heading(g, self.tr("Preparazione", "Preparation"));
        let r = [X, 610.0, W - 2.0 * X, 320.0];
        self.panel(g, r, a);
        let part = self.shown_part;
        let num = format!("{}", (part * 100.0 + 0.05).floor() as i32);
        let nw = g.width(Font::Title, 150.0, 0.0, &num);
        let right = r[0] + r[2] - 48.0;
        g.text(Font::Title, 150.0, 0.0, right - 62.0 - nw, 776.0, alpha(BONE, a), &num);
        g.text(Font::Title, 74.0, 0.0, right - 48.0, 776.0, alpha(ASH, a), "%");
        let (text, left, stopping) = match &self.job {
            Some(j) => (j.text.clone(), j.left(), j.stopping()),
            None => (String::new(), None, false),
        };
        let text = lang::script(&self.settings.language, &text);
        let text = if stopping {
            self.tr("Mi fermo e salvo il punto raggiunto", "Stopping and saving where we are").to_string()
        } else if text.is_empty() {
            self.tr("Comincio", "Starting").to_string()
        } else {
            text
        };
        let text = g.fit(Font::Bold, 50.0, &text, 1180.0);
        g.text(Font::Bold, 50.0, 0.0, X + 48.0, 706.0, alpha(BONE, a), &text);
        let left = match left.filter(|_| !stopping) {
            Some(s) if s >= 5400 => format!("{} {} {}", self.tr("Circa", "About"), (s + 1800) / 3600, self.tr("ore", "hours")),
            Some(s) if s >= 90 => format!("{} {} {}", self.tr("Circa", "About"), (s + 30) / 60, self.tr("minuti", "minutes")),
            Some(_) => self.tr("Circa un minuto", "About a minute").into(),
            None => self.tr("Tieni la console in carica", "Keep the console plugged in").into(),
        };
        g.text(Font::Body, 34.0, 0.0, X + 48.0, 762.0, alpha(ASH, a), &left);
        self.bar(g, [X + 48.0, 838.0, r[2] - 96.0, 14.0], part, a);
        self.hints(g, false, None, Some(self.tr("Interrompi", "Stop")));
    }

    /// Progress; a light runs along it, so that one sees that the work goes on.
    fn bar(&self, g: &mut Gfx, r: [f32; 4], part: f32, a: f32) {
        g.plate(r, r[3] / 2.0, alpha(BONE, a * 0.14));
        let w = (r[2] * part.clamp(0.0, 1.0)).max(r[3]);
        let full = [r[0], r[1], w, r[3]];
        g.glow(full, 22.0, alpha(EMBER, a * 0.35));
        g.plate(full, r[3] / 2.0, alpha(EMBER, a));
        let run = (self.scene.time * 0.35).fract();
        let shine = (w * 0.3).min(220.0);
        g.hairline(r[0] + (w - shine) * run, r[1] + r[3] * 0.4, shine, true, alpha(BONE, a * 0.8 * (run * std::f32::consts::PI).sin()));
    }

    fn draw_ready(&mut self, g: &mut Gfx) {
        let a = self.arrive(1);
        let word = self.tr("PRONTO", "READY");
        // The sky behind is bright: the word stands on a shadow.
        g.glow([W / 2.0 - 330.0, 370.0, 660.0, 200.0], 330.0, alpha([0.02, 0.03, 0.04, 1.0], a * 0.85));
        g.centred(Font::Title, 250.0, 10.0, W / 2.0, 560.0, alpha(BONE, a), word);
        let lw = 520.0 * ease((self.on_screen - 0.3) / 0.9);
        g.hairline((W - lw) / 2.0, 620.0, lw, true, alpha(EMBER, a));
        let items = self.items();
        let sel = if self.dialog.is_none() { self.sel } else { usize::MAX };
        self.button(g, 0, sel == 0, [W / 2.0 - 210.0, 700.0, 420.0, 92.0], 62.0, self.arrive(5), &items[0].0);
        let w = g.width(Font::Bold, 34.0, 0.4, &items[1].0) + 70.0;
        self.button(g, 1, sel == 1, [(W - w) / 2.0, 826.0, w, 60.0], 34.0, self.arrive(7), &items[1].0);
    }

    fn draw_settings(&mut self, g: &mut Gfx) {
        self.heading(g, self.tr("Impostazioni", "Settings"));
        let s = self.settings.clone();
        let lang = config::LANGUAGES.iter().find(|l| l.0 == s.language).map_or(s.language.as_str(), |l| l.1);
        let power = match s.power.as_str() {
            "powersave" => self.tr("Risparmio", "Power saving"),
            "balanced" => self.tr("Bilanciato", "Balanced"),
            "performance" => self.tr("Prestazioni", "Performance"),
            o => o,
        };
        let lights = if s.lights == "light" { self.tr("Leggere", "Light") } else { self.tr("Piene", "Full") };
        let between = if s.between == "on" { self.tr("Accese", "Drawn") } else { self.tr("Spente", "None") };
        let sound = if self.state.sound { self.tr("Accesi", "On") } else { self.tr("Spenti", "Off") };
        let steam = if self.in_steam { self.tr("Aggiunto", "Added") } else { self.tr("Aggiungi", "Add") };
        let rows: [(&str, String, &str); SETTINGS] = [
            (self.tr("Lingua", "Language"), lang.to_string(), self.tr("La lingua del gioco e di questi menu.", "Language of the game and of these menus.")),
            (self.tr("Altezza della scena", "Scene height"), format!("{}p", s.height), self.tr("Quante righe disegna il gioco. Sotto 1080 l'immagine viene ingrandita e resa più nitida.", "How many lines the game draws. Below 1080 the picture is enlarged and sharpened.")),
            (self.tr("Luci e ombre", "Lights and shadows"), lights.to_string(), self.tr("Leggere: meno ombre e riflessi, e il gioco va un po' più veloce.", "Light: fewer shadows and reflections, and the game runs a little faster.")),
            (
                self.tr("Immagini intermedie", "Pictures in between"),
                between.to_string(),
                self.tr(
                    "Tra due immagini del gioco ne viene calcolata una in più: il movimento è più fluido, ma i comandi rispondono un po' dopo e ai bordi può vedersi qualche sbavatura.",
                    "One more picture is worked out between two of the game: motion is smoother, but the controls answer a little later and edges may smear.",
                ),
            ),
            (self.tr("Profilo energia", "Power profile"), power.to_string(), self.tr("Vale solo durante il gioco. Alla chiusura torna quello di prima.", "Only while playing. The previous one comes back afterwards.")),
            (self.tr("Suoni del launcher", "Launcher sounds"), sound.to_string(), self.tr("Le corde e la pioggia di questi menu.", "The strings and the rain of these menus.")),
            ("Steam", steam.to_string(), self.tr("Per trovarlo anche in modalità gioco.", "To find it in game mode too.")),
        ];
        let w = 1060.0;
        self.panel(g, [X, 240.0, w, 92.0 * SETTINGS as f32 + 36.0], self.arrive(1));
        for (i, (label, value, _)) in rows.iter().enumerate() {
            self.dial(g, i, 319.0 + i as f32 * 92.0, w, self.arrive(i + 1), label, value);
        }
        // What the chosen line does, beside the list.
        let row = &rows[self.sel.min(SETTINGS - 1)];
        let (x, pw) = (X + w + 30.0, W - 2.0 * X - w - 30.0);
        self.panel(g, [x, 240.0, pw, 92.0 * SETTINGS as f32 + 36.0], self.arrive(2));
        let a = self.arrive(3) * ease(self.on_choice / 0.25);
        g.text(Font::Title, 52.0, 1.0, x + 40.0, 326.0, alpha(BONE, a), &row.0.to_uppercase());
        g.hairline(x + 40.0, 352.0, 90.0, false, alpha(EMBER, a));
        for (i, l) in g.wrap(Font::Body, 34.0, row.2, pw - 80.0).iter().enumerate() {
            g.text(Font::Body, 34.0, 0.0, x + 40.0, 410.0 + i as f32 * 46.0, alpha(ASH, a), l);
        }
        self.hints(g, true, None, Some(self.tr("Indietro", "Back")));
    }

    fn draw_launch(&mut self, g: &mut Gfx) {
        self.title(g, 560.0 - 150.0 * ease(self.on_screen / 2.4), 1.0 - 0.25 * ease((self.on_screen - 2.0) / 1.2));
        let Some(j) = &self.job else { return };
        let (text, part) = (j.text.clone(), j.part as f32);
        let a = ease((self.on_screen - 3.2) / 0.8);
        let text = if text.is_empty() { self.tr("Avvio", "Starting").to_string() } else { lang::script(&self.settings.language, &text) };
        let pulse = 0.75 + 0.25 * (self.on_screen * 1.7).sin();
        g.centred(Font::Body, 32.0, 0.3, W / 2.0, 900.0, alpha(BONE, a * pulse * 0.8), &text);
        if part > 0.0 {
            self.bar(g, [W / 2.0 - 260.0, 934.0, 520.0, 6.0], part, a);
        }
    }

    fn draw_dialog(&mut self, g: &mut Gfx) {
        let Some(d) = self.dialog.take() else { return };
        let a = ease(self.dialog_fade);
        self.hits.clear();
        let w = 1080.0;
        let x = (W - w) / 2.0;
        let titles = g.wrap(Font::Title, 66.0, &d.title.to_uppercase(), w - 120.0);
        let lines = g.wrap(Font::Body, 36.0, &d.text, w - 120.0);
        let h = 70.0 + titles.len() as f32 * 70.0 + lines.len() as f32 * 48.0 + 30.0 + 72.0 + 56.0;
        let top = (H - h) / 2.0 + 16.0 * (1.0 - a);
        g.glow([x, top, w, h], 90.0, alpha([0.0, 0.0, 0.0, 0.8], a));
        g.plate([x, top, w, h], 22.0, alpha([0.045, 0.053, 0.062, 0.97], a));
        g.outline([x, top, w, h], 22.0, alpha(BONE, a * 0.16));
        let mut y = top + 56.0 + 52.0;
        for l in &titles {
            g.text(Font::Title, 66.0, 1.5, x + 60.0, y, alpha(BONE, a), l);
            y += 70.0;
        }
        y -= 12.0;
        for l in &lines {
            g.text(Font::Body, 36.0, 0.0, x + 60.0, y, alpha(ASH, a), l);
            y += 48.0;
        }
        let items: Vec<String> = d.options.iter().map(|o| o.0.clone()).collect();
        self.buttons(g, &items, 0, d.sel, [x + 60.0, top + h - 56.0 - 72.0], a);
        self.dialog = Some(d);
    }
}

/// Steps for tests, e.g. `wait:3000,shot:/tmp/a.ppm,down,ok,quit`.
struct Script {
    steps: std::collections::VecDeque<String>,
    until: Instant,
    film: Option<std::fs::File>,
    odd: bool,
    rest: u32,
}

impl Script {
    fn new() -> Self {
        let s = std::env::var("TLOU2_LAUNCHER_SCRIPT").unwrap_or_default();
        Self { steps: s.split(',').filter(|s| !s.is_empty()).map(String::from).collect(), until: Instant::now(), film: None, odd: false, rest: 0 }
    }

    fn step(&mut self, gfx: &Gfx, pads: &mut Pads) -> Option<Input> {
        // In a film time goes by the pictures: reading them takes longer than a real picture may.
        self.rest = self.rest.saturating_sub(1);
        if Instant::now() < self.until || self.rest > 0 {
            return None;
        }
        let s = self.steps.pop_front()?;
        match s.split_once(':').unwrap_or((&s, "")) {
            ("wait", ms) if self.film.is_some() => self.rest = ms.parse::<u32>().unwrap_or(0) * 60 / 1000,
            ("wait", ms) => self.until = Instant::now() + Duration::from_millis(ms.parse().unwrap_or(0)),
            ("shot", path) => {
                if let Err(e) = gfx.screenshot(path) {
                    eprintln!("{path}: {e}");
                }
            }
            ("tap", at) => {
                let (x, y) = at.split_once('x')?;
                return Some(Input::Tap(x.parse().ok()?, y.parse().ok()?));
            }
            // Every second picture from here on goes into this file or pipe (see `Gfx::frame`).
            ("film", path) => match std::fs::OpenOptions::new().write(true).open(path) {
                Ok(f) => self.film = Some(f),
                Err(e) => eprintln!("{path}: {e}"),
            },
            // As if the window of the game had appeared.
            ("blur", _) => pads.focus_lost = Some(Instant::now()),
            ("up", _) => return Some(Input::Nav(Dir::Up)),
            ("down", _) => return Some(Input::Nav(Dir::Down)),
            ("left", _) => return Some(Input::Nav(Dir::Left)),
            ("right", _) => return Some(Input::Nav(Dir::Right)),
            ("ok", _) => return Some(Input::Ok),
            ("back", _) => return Some(Input::Back),
            ("quit", _) => return Some(Input::Quit),
            _ => eprintln!("unknown step: {s}"),
        }
        None
    }
}

/// The game has the screen: no window, no sound, no pads, almost no work until it ends.
fn wait_for_game(app: &mut App) -> Option<Sound> {
    app.pads.close_all();
    loop {
        if app.pads.poll(None).contains(&Input::Quit) {
            app.quit = true;
            if let Some(j) = &mut app.job {
                j.stop();
            }
        }
        let (_, sound) = app.watch();
        if app.job.is_none() {
            return sound;
        }
        std::thread::sleep(Duration::from_millis(250));
    }
}

/// Shows the window until the user leaves (false) or the game takes over (true).
fn show(app: &mut App, script: &mut Script, first: Option<Sound>) -> Result<bool, String> {
    let (window, gl) = Window::new()?;
    let mut gfx = Gfx::new(gl, &app.paths.art)?;
    let mut audio = Audio::new(app.state.sound);
    app.pads.open_all();
    first.into_iter().for_each(|s| audio.play(s));
    // The official pictures are not ours to give away: each console fetches them for itself, once.
    let mut art = (!gfx.has_art() && job::available("tlou2-art")).then(|| std::thread::spawn(|| job::once("tlou2-art", "fetch").and_then(|_| job::once("tlou2-steam", "pictures"))));
    let mut last = Instant::now();
    loop {
        let now = Instant::now();
        let dt = if script.film.is_some() { 1.0 / 60.0 } else { (now - last).as_secs_f32().min(0.1) };
        last = now;
        let (w, h) = window.pixels();
        gfx.resize(w, h);
        if art.as_ref().is_some_and(|t| t.is_finished()) {
            art = None;
            gfx.reload(&app.paths.art)?;
        }
        let mut inputs = app.pads.poll(Some(&window));
        inputs.extend(script.step(&gfx, &mut app.pads));
        for i in inputs {
            if let Some(s) = app.input(i, &gfx) {
                audio.enabled = app.state.sound;
                if matches!(s, Sound::Accept) {
                    app.pads.rumble(0.18, 60);
                }
                audio.play(s);
            }
        }
        if app.quit {
            // Closing during the preparation stops it cleanly: it can be resumed.
            let Some(j) = &mut app.job else { return Ok(false) };
            j.stop();
        }
        let (hand_over, sound) = app.watch();
        sound.into_iter().for_each(|s| audio.play(s));
        if hand_over {
            return Ok(true);
        }
        app.update(dt);
        let s = app.scene;
        audio.enabled = app.state.sound;
        audio.weather(s.mix, 0.55 * s.reveal * (1.0 - s.black), dt);
        gfx.background(&s)?;
        app.draw(&mut gfx);
        gfx.flush();
        script.odd = !script.odd;
        if script.odd && script.film.as_mut().is_some_and(|f| std::io::Write::write_all(f, &gfx.frame()).is_err()) {
            script.film = None;
        }
        window.swap();
        // The preparation needs the processor more than the rain does.
        let fps = if app.screen == Screen::Prepare { 30 } else { 60 };
        let frame = Duration::from_micros(1_000_000 / fps - 500);
        if let Some(rest) = frame.checked_sub(now.elapsed()) {
            std::thread::sleep(rest);
        }
    }
}

fn run() -> Result<(), String> {
    // SAFETY: called once, from the main thread, before any other SDL call.
    unsafe {
        SDL_SetHint(SDL_HINT_QUIT_ON_LAST_WINDOW_CLOSE, c"0".as_ptr());
        SDL_SetHint(SDL_HINT_VIDEO_WAYLAND_SCALE_TO_DISPLAY, c"0".as_ptr());
        SDL_SetAppMetadata(c"TLOU2-ARM".as_ptr(), concat!(env!("CARGO_PKG_VERSION"), "\0").as_ptr().cast(), c"tlou2-arm-launcher".as_ptr());
        if !SDL_Init(SDL_INIT_VIDEO | SDL_INIT_GAMEPAD) {
            return Err(platform::error());
        }
        // Without sound the launcher works all the same.
        SDL_InitSubSystem(SDL_INIT_AUDIO);
        SDL_EnableScreenSaver();
    }
    let paths = Paths::new();
    job::power_back(&paths.state);
    let mut app = App {
        settings: Settings::load(&paths.settings),
        state: State::load(&paths.state),
        paths,
        screen: Screen::Home,
        sel: 0,
        on_screen: 0.0,
        on_choice: 0.0,
        dialog: None,
        browser: None,
        game: None,
        places: vec![],
        place: 0,
        job: None,
        scene: Scene::default(),
        shown_part: 0.0,
        dialog_fade: 0.0,
        drag: 0.0,
        hits: vec![],
        pads: Pads::default(),
        quit: false,
        in_steam: false,
    };
    app.in_steam = game::in_steam(&app.paths.home);
    app.ask_steam();
    let mut script = Script::new();
    let mut sound = None;
    while show(&mut app, &mut script, sound.take())? {
        sound = wait_for_game(&mut app);
        if app.quit {
            break;
        }
    }
    app.pads.close_all();
    unsafe { SDL_Quit() };
    Ok(())
}

fn main() {
    if let Err(e) = run() {
        eprintln!("tlou2-arm-launcher: {e}");
        std::process::exit(1);
    }
}
