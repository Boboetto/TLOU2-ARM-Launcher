// SPDX-License-Identifier: GPL-2.0-or-later
//! Window, gamepads, touch and keyboard, through SDL3.
use sdl3_sys::everything::*;
use std::ffi::{CStr, CString};
use std::time::{Duration, Instant};

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Dir {
    Up,
    Down,
    Left,
    Right,
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Input {
    Nav(Dir),
    Ok,
    Back,
    /// Finger or mouse lifted without dragging, in screen pixels.
    Tap(f32, f32),
    /// Finger moved vertically, in screen pixels.
    Drag(f32),
    Quit,
}

pub fn error() -> String {
    // SAFETY: SDL_GetError always returns a valid string.
    unsafe { CStr::from_ptr(SDL_GetError()).to_string_lossy().into_owned() }
}

pub struct Window {
    win: *mut SDL_Window,
    ctx: SDL_GLContext,
}

impl Window {
    pub fn new() -> Result<(Self, glow::Context), String> {
        unsafe {
            SDL_GL_SetAttribute(SDL_GL_CONTEXT_PROFILE_MASK, SDL_GL_CONTEXT_PROFILE_ES.0 as i32);
            SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION, 3);
            SDL_GL_SetAttribute(SDL_GL_CONTEXT_MINOR_VERSION, 0);
            let windowed = std::env::var_os("TLOU2_LAUNCHER_WINDOW").is_some();
            let full = if windowed { SDL_WindowFlags(0) } else { SDL_WINDOW_FULLSCREEN };
            let flags = SDL_WINDOW_OPENGL | SDL_WINDOW_HIGH_PIXEL_DENSITY | full;
            let win = SDL_CreateWindow(c"TLOU2-ARM".as_ptr(), 1920, 1080, flags);
            if win.is_null() {
                return Err(error());
            }
            let ctx = SDL_GL_CreateContext(win);
            let me = Self { win, ctx };
            if ctx.is_null() {
                return Err(error());
            }
            SDL_GL_SetSwapInterval(1);
            if !windowed {
                SDL_HideCursor();
            }
            let gl = glow::Context::from_loader_function(|n| {
                let n = CString::new(n).unwrap_or_default();
                SDL_GL_GetProcAddress(n.as_ptr()).map_or(std::ptr::null(), |f| f as *const _)
            });
            Ok((me, gl))
        }
    }

    pub fn pixels(&self) -> (i32, i32) {
        let (mut w, mut h) = (0, 0);
        unsafe { SDL_GetWindowSizeInPixels(self.win, &mut w, &mut h) };
        (w, h)
    }

    fn density(&self) -> f32 {
        unsafe { SDL_GetWindowPixelDensity(self.win) }.max(0.1)
    }

    pub fn swap(&self) {
        unsafe { SDL_GL_SwapWindow(self.win) };
    }
}

impl Drop for Window {
    fn drop(&mut self) {
        unsafe {
            if !self.ctx.is_null() {
                SDL_GL_DestroyContext(self.ctx);
            }
            SDL_DestroyWindow(self.win);
        }
    }
}

pub fn keep_awake(on: bool) {
    unsafe {
        if on {
            SDL_DisableScreenSaver();
        } else {
            SDL_EnableScreenSaver();
        }
    }
}

#[derive(Default)]
pub struct Pads {
    pads: Vec<*mut SDL_Gamepad>,
    held: Option<(Dir, Instant, bool)>,
    stick: [f32; 2],
    dpad: Option<Dir>,
    key: Option<Dir>,
    pub look: [f32; 2],
    /// The last thing used was a gamepad: hints show its buttons.
    pub pad_used: bool,
    pub focus_lost: Option<Instant>,
    finger: Option<(f32, f32, bool)>,
}

const STICK: f32 = 0.55;

impl Pads {
    fn swapped(pad: *mut SDL_Gamepad) -> bool {
        // On some pads the button named A is on the right.
        unsafe { SDL_GetGamepadButtonLabel(pad, SDL_GAMEPAD_BUTTON_EAST) == SDL_GAMEPAD_BUTTON_LABEL_A }
    }

    /// Names of the buttons for "yes" and "back"; None for a keyboard.
    pub fn labels(&self) -> Option<(&'static str, &'static str)> {
        let pad = *self.pads.last()?;
        let cross = unsafe { SDL_GetGamepadButtonLabel(pad, SDL_GAMEPAD_BUTTON_SOUTH) == SDL_GAMEPAD_BUTTON_LABEL_CROSS };
        self.pad_used.then_some(if cross { ("×", "○") } else { ("A", "B") })
    }

    pub fn rumble(&self, strength: f32, ms: u32) {
        if let Some(p) = self.pads.last().filter(|_| self.pad_used) {
            let s = (strength * 65535.0) as u16;
            unsafe { SDL_RumbleGamepad(*p, s, s / 2, ms) };
        }
    }

    pub fn open_all(&mut self) {
        unsafe {
            let mut n = 0;
            let ids = SDL_GetGamepads(&mut n);
            for i in 0..n.max(0) as usize {
                self.open(*ids.add(i));
            }
            SDL_free(ids.cast());
        }
    }

    fn open(&mut self, id: SDL_JoystickID) {
        unsafe {
            if self.pads.iter().any(|p| SDL_GetGamepadID(*p) == id) {
                return;
            }
            let p = SDL_OpenGamepad(id);
            if !p.is_null() {
                self.pads.push(p);
                self.pad_used = true;
            }
        }
    }

    /// While the game runs the pads belong to it.
    pub fn close_all(&mut self) {
        for p in self.pads.drain(..) {
            unsafe { SDL_CloseGamepad(p) };
        }
        *self = Self::default();
    }

    fn wanted(&self) -> Option<Dir> {
        let [x, y] = self.stick;
        let stick = if x.abs().max(y.abs()) < STICK {
            None
        } else if y.abs() >= x.abs() {
            Some(if y < 0.0 { Dir::Up } else { Dir::Down })
        } else {
            Some(if x < 0.0 { Dir::Left } else { Dir::Right })
        };
        self.dpad.or(self.key).or(stick)
    }

    pub fn poll(&mut self, win: Option<&Window>) -> Vec<Input> {
        let mut out = vec![];
        let density = win.map_or(1.0, Window::density);
        // SAFETY: each union field is read only for the event type it belongs to.
        unsafe {
            let mut e: SDL_Event = std::mem::zeroed();
            while SDL_PollEvent(&mut e) {
                match SDL_EventType(e.r#type) {
                    SDL_EVENT_QUIT | SDL_EVENT_WINDOW_CLOSE_REQUESTED => out.push(Input::Quit),
                    SDL_EVENT_WINDOW_FOCUS_LOST => self.focus_lost = Some(Instant::now()),
                    SDL_EVENT_WINDOW_FOCUS_GAINED => self.focus_lost = None,
                    SDL_EVENT_GAMEPAD_ADDED if win.is_some() => self.open(e.gdevice.which),
                    SDL_EVENT_GAMEPAD_REMOVED => {
                        let id = e.gdevice.which;
                        if let Some(i) = self.pads.iter().position(|p| SDL_GetGamepadID(*p) == id) {
                            SDL_CloseGamepad(self.pads.remove(i));
                            self.dpad = None;
                            self.stick = [0.0; 2];
                        }
                    }
                    t @ (SDL_EVENT_GAMEPAD_BUTTON_DOWN | SDL_EVENT_GAMEPAD_BUTTON_UP) => {
                        let down = t == SDL_EVENT_GAMEPAD_BUTTON_DOWN;
                        self.pad_used = true;
                        let b = SDL_GamepadButton(e.gbutton.button as _);
                        let dir = match b {
                            SDL_GAMEPAD_BUTTON_DPAD_UP => Some(Dir::Up),
                            SDL_GAMEPAD_BUTTON_DPAD_DOWN => Some(Dir::Down),
                            SDL_GAMEPAD_BUTTON_DPAD_LEFT => Some(Dir::Left),
                            SDL_GAMEPAD_BUTTON_DPAD_RIGHT => Some(Dir::Right),
                            _ => None,
                        };
                        if let Some(d) = dir {
                            if down {
                                self.dpad = Some(d);
                            } else if self.dpad == Some(d) {
                                self.dpad = None;
                            }
                        } else if down {
                            let swapped = Self::swapped(SDL_GetGamepadFromID(e.gbutton.which));
                            match b {
                                SDL_GAMEPAD_BUTTON_START => out.push(Input::Ok),
                                SDL_GAMEPAD_BUTTON_SOUTH => out.push(if swapped { Input::Back } else { Input::Ok }),
                                SDL_GAMEPAD_BUTTON_EAST => out.push(if swapped { Input::Ok } else { Input::Back }),
                                _ => {}
                            }
                        }
                    }
                    SDL_EVENT_GAMEPAD_AXIS_MOTION => {
                        let v = e.gaxis.value as f32 / 32767.0;
                        let dead = if v.abs() < 0.15 { 0.0 } else { v };
                        match SDL_GamepadAxis(e.gaxis.axis as _) {
                            SDL_GAMEPAD_AXIS_LEFTX => self.stick[0] = v,
                            SDL_GAMEPAD_AXIS_LEFTY => self.stick[1] = v,
                            SDL_GAMEPAD_AXIS_RIGHTX => self.look[0] = dead,
                            SDL_GAMEPAD_AXIS_RIGHTY => self.look[1] = dead,
                            _ => {}
                        }
                    }
                    t @ (SDL_EVENT_KEY_DOWN | SDL_EVENT_KEY_UP) => {
                        let down = t == SDL_EVENT_KEY_DOWN;
                        if e.key.repeat {
                            continue;
                        }
                        self.pad_used = false;
                        let dir = match e.key.scancode {
                            SDL_SCANCODE_UP => Some(Dir::Up),
                            SDL_SCANCODE_DOWN => Some(Dir::Down),
                            SDL_SCANCODE_LEFT => Some(Dir::Left),
                            SDL_SCANCODE_RIGHT => Some(Dir::Right),
                            _ => None,
                        };
                        match (dir, down) {
                            (Some(d), true) => self.key = Some(d),
                            (Some(d), false) if self.key == Some(d) => self.key = None,
                            (None, true) => match e.key.scancode {
                                SDL_SCANCODE_RETURN | SDL_SCANCODE_KP_ENTER | SDL_SCANCODE_SPACE => out.push(Input::Ok),
                                SDL_SCANCODE_ESCAPE | SDL_SCANCODE_BACKSPACE => out.push(Input::Back),
                                _ => {}
                            },
                            _ => {}
                        }
                    }
                    // Touch arrives here too: SDL turns the first finger into a mouse.
                    SDL_EVENT_MOUSE_BUTTON_DOWN => self.finger = Some((e.button.x, e.button.y, false)),
                    SDL_EVENT_MOUSE_MOTION => {
                        if let Some((x, y, dragging)) = self.finger {
                            let dy = e.motion.y - y;
                            if dragging || dy.abs() > 14.0 {
                                self.finger = Some((x, e.motion.y, true));
                                out.push(Input::Drag(dy * density));
                            }
                        }
                    }
                    SDL_EVENT_MOUSE_BUTTON_UP => {
                        if let Some((x, y, false)) = self.finger.take() {
                            out.push(Input::Tap(x * density, y * density));
                        }
                    }
                    SDL_EVENT_MOUSE_WHEEL => {
                        out.push(Input::Nav(if e.wheel.y > 0.0 { Dir::Up } else { Dir::Down }));
                    }
                    _ => {}
                }
            }
        }
        // Holding a direction repeats it.
        let now = Instant::now();
        match (self.wanted(), self.held) {
            (None, _) => self.held = None,
            (Some(d), Some((h, at, again))) if d == h => {
                if now - at > Duration::from_millis(if again { 85 } else { 380 }) {
                    self.held = Some((d, now, true));
                    out.push(Input::Nav(d));
                }
            }
            (Some(d), _) => {
                self.held = Some((d, now, false));
                out.push(Input::Nav(d));
            }
        }
        out
    }
}
