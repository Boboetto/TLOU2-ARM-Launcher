// SPDX-License-Identifier: GPL-2.0-or-later
//! Sounds made here, no files: plucked strings (Karplus-Strong), rain and wind.
use sdl3_sys::everything::*;

const RATE: usize = 48000;
const VOICES: usize = 6;

#[derive(Clone, Copy)]
pub enum Sound {
    Move(usize),
    Accept,
    Back,
    Play,
    Ready,
    Wrong,
}

pub struct Audio {
    device: SDL_AudioDeviceID,
    voices: Vec<*mut SDL_AudioStream>,
    next: usize,
    ambient: [(*mut SDL_AudioStream, Vec<f32>, f32); 2],
    pub enabled: bool,
}

struct Rng(u32);
impl Rng {
    fn next(&mut self) -> f32 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 17;
        self.0 ^= self.0 << 5;
        self.0 as f32 / u32::MAX as f32 * 2.0 - 1.0
    }
}

/// One steel string: a burst of noise that goes round a delay line and loses its highs.
fn pluck(out: &mut [f32], at: f32, freq: f32, gain: f32, soft: f32, decay: f32) {
    let period = RATE as f32 / freq;
    let n = period as usize;
    let frac = period - n as f32;
    let mut rng = Rng(0x9e37_79b9 ^ freq.to_bits());
    let mut line: Vec<f32> = (0..n + 1).map(|_| rng.next()).collect();
    for _ in 0..(1.0 + soft * 6.0) as usize {
        for i in 1..line.len() {
            line[i] = line[i] * 0.5 + line[i - 1] * 0.5;
        }
    }
    let mean = line.iter().sum::<f32>() / line.len() as f32;
    line.iter_mut().for_each(|v| *v -= mean);
    let peak = line.iter().fold(0.01f32, |m, v| m.max(v.abs()));
    // The finger is at one fifth of the string.
    let pick = n / 5;
    let src = line.clone();
    for i in 0..line.len() {
        line[i] = (src[i] - 0.7 * src[(i + pick) % src.len()]) / peak;
    }
    let (len, mut p, mut last) = (line.len(), 0, 0.0);
    let start = (at * RATE as f32) as usize;
    for o in out.iter_mut().skip(start) {
        let (a, b) = (line[p], line[(p + 1) % len]);
        let v = a + (b - a) * (1.0 - frac);
        let low = v * 0.62 + last * 0.38;
        last = v;
        line[p] = low * decay;
        *o += a * gain;
        p = (p + 1) % len;
    }
}

/// A room: a few echoes that feed back.
fn room(buf: &mut [f32], wet: f32) {
    let dry = buf.to_vec();
    let mut sum = vec![0.0f32; buf.len()];
    for (d, fb) in [(1687usize, 0.78f32), (2053, 0.75), (2539, 0.72), (3001, 0.70)] {
        let mut line = vec![0.0f32; d];
        let mut low = 0.0;
        for i in 0..dry.len() {
            let v = line[i % d];
            low = v * 0.55 + low * 0.45;
            line[i % d] = dry[i] + low * fb;
            sum[i] += v * 0.25;
        }
    }
    let n = buf.len();
    for i in 0..n {
        let fade = ((n - i) as f32 / (RATE as f32 * 0.4)).min(1.0);
        buf[i] = (dry[i] + sum[i] * wet).clamp(-1.0, 1.0) * fade;
    }
}

fn render(s: Sound) -> Vec<f32> {
    let secs = |s: f32| vec![0.0f32; (s * RATE as f32) as usize];
    // Open strings tuned to D minor.
    const NOTES: [f32; 7] = [146.8, 174.6, 220.0, 261.6, 293.7, 349.2, 440.0];
    let mut b;
    match s {
        Sound::Move(i) => {
            b = secs(1.6);
            pluck(&mut b, 0.0, NOTES[i % NOTES.len()], 0.10, 0.8, 0.992);
        }
        Sound::Accept => {
            b = secs(3.0);
            for (i, f) in [73.4, 110.0, 146.8, 220.0].iter().enumerate() {
                pluck(&mut b, i as f32 * 0.028, *f, 0.13, 0.5, 0.996);
            }
        }
        Sound::Back => {
            b = secs(1.2);
            pluck(&mut b, 0.0, 110.0, 0.14, 1.0, 0.975);
        }
        Sound::Wrong => {
            b = secs(1.5);
            pluck(&mut b, 0.0, 73.4, 0.16, 1.0, 0.98);
            pluck(&mut b, 0.02, 77.8, 0.16, 1.0, 0.98);
        }
        Sound::Ready => {
            b = secs(5.0);
            for (i, f) in [73.4, 110.0, 146.8, 185.0, 220.0, 293.7].iter().enumerate() {
                pluck(&mut b, i as f32 * 0.11, *f, 0.13, 0.4, 0.997);
            }
        }
        Sound::Play => {
            b = secs(5.5);
            for (i, f) in [73.4, 110.0, 146.8, 174.6, 220.0].iter().enumerate() {
                pluck(&mut b, i as f32 * 0.05, *f, 0.15, 0.4, 0.998);
            }
            // Under the strings, something large that moves away.
            for (i, v) in b.iter_mut().enumerate() {
                let t = i as f32 / RATE as f32;
                let env = (t * 9.0).min(1.0) * (-t * 1.1).exp();
                *v += (std::f32::consts::TAU * (36.7 * t + 9.0 * (1.0 - (-t * 5.0).exp()) / 5.0)).sin() * env * 0.34;
            }
        }
    }
    room(&mut b, 0.55);
    b
}

/// Ten seconds of filtered noise whose end joins its beginning. 0: wind, 1: rain.
fn weather(kind: usize) -> Vec<f32> {
    let (n, x) = (RATE * 10, RATE);
    let mut rng = Rng(77 + kind as u32);
    let (mut a, mut b, mut c) = (0.0f32, 0.0f32, 0.0f32);
    let v: Vec<f32> = (0..n + x)
        .map(|i| {
            let w = rng.next();
            let t = (i % n) as f32 / n as f32 * std::f32::consts::TAU;
            if kind == 0 {
                let k = 0.010 + 0.006 * (t * 2.0).sin();
                a += (w - a) * k;
                b += (a - b) * k;
                b * (1.0 + 0.45 * (t * 3.0 + 1.0).sin()) * 1.6
            } else {
                a += (w - a) * 0.30;
                b += (a - b) * 0.025;
                c += (w - c) * 0.004;
                (a - b) * 0.085 + c * 0.8
            }
        })
        .collect();
    (0..n)
        .map(|i| {
            if i >= x {
                return v[i];
            }
            let k = i as f32 / x as f32;
            v[i] * k.sqrt() + v[n + i] * (1.0 - k).sqrt()
        })
        .collect()
}

impl Audio {
    pub fn new(enabled: bool) -> Self {
        let spec = SDL_AudioSpec { format: SDL_AUDIO_F32, channels: 1, freq: RATE as i32 };
        // SAFETY: plain SDL calls; null streams are skipped everywhere below.
        unsafe {
            let device = SDL_OpenAudioDevice(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, std::ptr::null());
            let stream = || {
                let s = SDL_CreateAudioStream(&spec, std::ptr::null());
                if !s.is_null() {
                    SDL_BindAudioStream(device, s);
                }
                s
            };
            let voices = (0..VOICES).map(|_| stream()).collect();
            let ambient = [(stream(), weather(0), 0.0), (stream(), weather(1), 0.0)];
            Self { device, voices, next: 0, ambient, enabled }
        }
    }

    fn put(stream: *mut SDL_AudioStream, data: &[f32]) {
        unsafe { SDL_PutAudioStreamData(stream, data.as_ptr().cast(), (data.len() * 4) as i32) };
    }

    pub fn play(&mut self, s: Sound) {
        if !self.enabled || self.device.0 == 0 {
            return;
        }
        let v = self.voices[self.next];
        self.next = (self.next + 1) % VOICES;
        if v.is_null() {
            return;
        }
        unsafe { SDL_ClearAudioStream(v) };
        Self::put(v, &render(s));
        unsafe { SDL_FlushAudioStream(v) };
    }

    /// Call once per frame: `rain` 0 wind only, 1 rain; `level` 0 silence.
    pub fn weather(&mut self, rain: f32, level: f32, dt: f32) {
        if self.device.0 == 0 {
            return;
        }
        let level = if self.enabled { level } else { 0.0 };
        for (i, (s, data, gain)) in self.ambient.iter_mut().enumerate() {
            let want = level * if i == 0 { 1.0 - rain * 0.6 } else { rain * 0.8 };
            *gain += (want - *gain) * (1.0 - (-dt * 1.5).exp());
            if s.is_null() {
                continue;
            }
            unsafe {
                SDL_SetAudioStreamGain(*s, *gain);
                if *gain > 0.001 && SDL_GetAudioStreamQueued(*s) < (RATE * 4) as i32 {
                    Self::put(*s, data);
                }
            }
        }
    }
}

impl Drop for Audio {
    fn drop(&mut self) {
        unsafe {
            for s in self.voices.iter().copied().chain(self.ambient.iter().map(|a| a.0)) {
                SDL_DestroyAudioStream(s);
            }
            if self.device.0 != 0 {
                SDL_CloseAudioDevice(self.device);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn levels() {
        for s in [Sound::Move(0), Sound::Move(6), Sound::Accept, Sound::Back, Sound::Play, Sound::Ready, Sound::Wrong] {
            let b = render(s);
            let peak = b.iter().fold(0.0f32, |m, v| m.max(v.abs()));
            assert!(b.iter().all(|v| v.is_finite()) && (0.03..0.98).contains(&peak), "peak {peak}");
            assert!(b.last().is_some_and(|v| v.abs() < 0.001));
        }
        for k in 0..2 {
            let w = weather(k);
            let rms = (w.iter().map(|v| v * v).sum::<f32>() / w.len() as f32).sqrt();
            assert!((0.003..0.12).contains(&rms), "weather {k}: {rms}");
        }
    }
}
