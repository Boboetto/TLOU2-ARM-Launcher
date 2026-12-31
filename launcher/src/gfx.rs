// SPDX-License-Identifier: GPL-2.0-or-later
//! OpenGL ES 3 drawing: the living background, then one batch of quads for text, strokes and dust.
use glow::HasContext;
use std::collections::HashMap;
use std::path::Path;

pub type Color = [f32; 4];
/// Layout space: everything is placed on a 1920x1080 page, then scaled to the screen.
pub const W: f32 = 1920.0;
pub const H: f32 = 1080.0;
const ATLAS: i32 = 2048;
const FLOATS: usize = 12;

#[derive(Clone, Copy, PartialEq, Eq, Hash)]
pub enum Font {
    Title,
    Bold,
    Body,
}

#[derive(Clone, Copy)]
struct Glyph {
    uv: [f32; 4],
    size: [f32; 2],
    off: [f32; 2],
    advance: f32,
}

#[derive(Default, Clone, Copy)]
pub struct Scene {
    pub time: f32,
    pub mix: f32,
    pub reveal: f32,
    pub push: f32,
    pub dawn: f32,
    pub cam: [f32; 2],
    pub dim: f32,
    pub bars: f32,
    pub black: f32,
}

pub struct Gfx {
    gl: glow::Context,
    scene: glow::Program,
    film: glow::Program,
    ui: glow::Program,
    empty_vao: glow::VertexArray,
    vao: glow::VertexArray,
    vbo: glow::Buffer,
    atlas: glow::Texture,
    left: glow::Texture,
    right: glow::Texture,
    city: glow::Texture,
    title: glow::Texture,
    has_faces: bool,
    has_city: bool,
    pub has_title: bool,
    target: Option<(glow::Framebuffer, glow::Texture, i32, i32)>,
    fonts: [fontdue::Font; 6],
    glyphs: HashMap<(usize, char, u32), Glyph>,
    pen: (i32, i32, i32),
    verts: Vec<f32>,
    size: (i32, i32),
    scale: f32,
    origin: (f32, f32),
}

fn program(gl: &glow::Context, vert: &str, frag: &str) -> Result<glow::Program, String> {
    unsafe {
        let p = gl.create_program()?;
        for (kind, src) in [(glow::VERTEX_SHADER, vert), (glow::FRAGMENT_SHADER, frag)] {
            let s = gl.create_shader(kind)?;
            gl.shader_source(s, src);
            gl.compile_shader(s);
            if !gl.get_shader_compile_status(s) {
                return Err(gl.get_shader_info_log(s));
            }
            gl.attach_shader(p, s);
            gl.delete_shader(s);
        }
        gl.link_program(p);
        if !gl.get_program_link_status(p) {
            return Err(gl.get_program_info_log(p));
        }
        Ok(p)
    }
}

fn texture(gl: &glow::Context) -> Result<glow::Texture, String> {
    unsafe {
        let t = gl.create_texture()?;
        gl.bind_texture(glow::TEXTURE_2D, Some(t));
        for (k, v) in [
            (glow::TEXTURE_MIN_FILTER, glow::LINEAR),
            (glow::TEXTURE_MAG_FILTER, glow::LINEAR),
            (glow::TEXTURE_WRAP_S, glow::CLAMP_TO_EDGE),
            (glow::TEXTURE_WRAP_T, glow::CLAMP_TO_EDGE),
        ] {
            gl.tex_parameter_i32(glow::TEXTURE_2D, k, v as i32);
        }
        Ok(t)
    }
}

/// A JPEG or PNG as RGBA; none when it is missing, broken or too large.
fn decode(path: &Path) -> Option<(usize, usize, Vec<u8>)> {
    use zune_core::{colorspace::ColorSpace, options::DecoderOptions};
    let data = std::fs::read(path).ok()?;
    let (w, h, px) = if data.starts_with(b"\x89PNG") {
        let mut d = zune_png::PngDecoder::new_with_options(data, DecoderOptions::default().png_set_strip_to_8bit(true));
        let px = d.decode().ok()?.u8()?;
        let (w, h) = d.get_dimensions()?;
        (w, h, px)
    } else {
        let mut d = zune_jpeg::JpegDecoder::new_with_options(data, DecoderOptions::default().jpeg_set_out_colorspace(ColorSpace::RGBA));
        let px = d.decode().ok()?;
        let (w, h) = d.dimensions()?;
        (w, h, px)
    };
    (px.len() == w * h * 4 && w <= 4096 && h <= 4096).then_some((w, h, px))
}

/// A picture on the GPU; a black pixel in its place when there is none.
fn picture(gl: &glow::Context, path: &Path) -> Result<(glow::Texture, bool), String> {
    let t = texture(gl)?;
    let img = decode(path);
    let ok = img.is_some();
    let (w, h, px) = img.unwrap_or((1, 1, vec![0, 0, 0, 255]));
    unsafe {
        gl.tex_image_2d(
            glow::TEXTURE_2D,
            0,
            glow::RGBA8 as i32,
            w as i32,
            h as i32,
            0,
            glow::RGBA,
            glow::UNSIGNED_BYTE,
            glow::PixelUnpackData::Slice(Some(&px)),
        );
        // Shown smaller than they are: without these the letters and the hair would shimmer.
        gl.generate_mipmap(glow::TEXTURE_2D);
        gl.tex_parameter_i32(glow::TEXTURE_2D, glow::TEXTURE_MIN_FILTER, glow::LINEAR_MIPMAP_LINEAR as i32);
    }
    Ok((t, ok))
}

impl Gfx {
    pub fn new(gl: glow::Context, art: &Path) -> Result<Self, String> {
        let full = include_str!("shaders/full.vert");
        let scene = program(&gl, full, include_str!("shaders/scene.frag"))?;
        let film = program(&gl, full, include_str!("shaders/film.frag"))?;
        let ui = program(&gl, include_str!("shaders/ui.vert"), include_str!("shaders/ui.frag"))?;
        let font = |b: &[u8]| {
            let s = fontdue::FontSettings { scale: 120.0, ..Default::default() };
            fontdue::Font::from_bytes(b, s).map_err(str::to_string)
        };
        let fonts = [
            font(include_bytes!("../assets/fonts/BebasNeue-Regular.ttf"))?,
            font(include_bytes!("../assets/fonts/BarlowCondensed-SemiBold.ttf"))?,
            font(include_bytes!("../assets/fonts/BarlowCondensed-Medium.ttf"))?,
            // The same three for letters that those lack: Russian.
            font(include_bytes!("../assets/fonts/Oswald.ttf"))?,
            font(include_bytes!("../assets/fonts/FiraSansCondensed-SemiBold.ttf"))?,
            font(include_bytes!("../assets/fonts/FiraSansCondensed-Medium.ttf"))?,
        ];
        let (left, has_left) = picture(&gl, &art.join("part1.jpg"))?;
        let (right, has_right) = picture(&gl, &art.join("part2.jpg"))?;
        let (city, has_city) = picture(&gl, &art.join("city.jpg"))?;
        let (title, has_title) = picture(&gl, &art.join("title.png"))?;
        unsafe {
            gl.pixel_store_i32(glow::UNPACK_ALIGNMENT, 1);
            let atlas = texture(&gl)?;
            let zero = vec![0u8; (ATLAS * ATLAS) as usize];
            gl.tex_image_2d(
                glow::TEXTURE_2D,
                0,
                glow::R8 as i32,
                ATLAS,
                ATLAS,
                0,
                glow::RED,
                glow::UNSIGNED_BYTE,
                glow::PixelUnpackData::Slice(Some(&zero)),
            );
            let empty_vao = gl.create_vertex_array()?;
            let vao = gl.create_vertex_array()?;
            let vbo = gl.create_buffer()?;
            gl.bind_vertex_array(Some(vao));
            gl.bind_buffer(glow::ARRAY_BUFFER, Some(vbo));
            for (i, n, at) in [(0, 2, 0), (1, 2, 2), (2, 4, 4), (3, 4, 8)] {
                gl.enable_vertex_attrib_array(i);
                gl.vertex_attrib_pointer_f32(i, n, glow::FLOAT, false, FLOATS as i32 * 4, at * 4);
            }
            Ok(Self {
                gl,
                scene,
                film,
                ui,
                empty_vao,
                vao,
                vbo,
                atlas,
                left,
                right,
                city,
                title,
                has_faces: has_left && has_right,
                has_city,
                has_title,
                target: None,
                fonts,
                glyphs: HashMap::new(),
                pen: (1, 1, 0),
                verts: Vec::new(),
                size: (1920, 1080),
                scale: 1.0,
                origin: (0.0, 0.0),
            })
        }
    }

    /// The pictures arrived after the start.
    pub fn reload(&mut self, art: &Path) -> Result<(), String> {
        let (left, has_left) = picture(&self.gl, &art.join("part1.jpg"))?;
        let (right, has_right) = picture(&self.gl, &art.join("part2.jpg"))?;
        let (city, has_city) = picture(&self.gl, &art.join("city.jpg"))?;
        let (title, has_title) = picture(&self.gl, &art.join("title.png"))?;
        for (old, new) in [(&mut self.left, left), (&mut self.right, right), (&mut self.city, city), (&mut self.title, title)] {
            unsafe { self.gl.delete_texture(std::mem::replace(old, new)) };
        }
        (self.has_faces, self.has_city, self.has_title) = (has_left && has_right, has_city, has_title);
        Ok(())
    }

    pub fn has_art(&self) -> bool {
        self.has_faces && self.has_city && self.has_title
    }

    pub fn resize(&mut self, w: i32, h: i32) {
        let (w, h) = (w.max(1), h.max(1));
        if self.size == (w, h) && self.target.is_some() {
            return;
        }
        let scale = (w as f32 / W).min(h as f32 / H);
        if scale != self.scale {
            self.glyphs.clear();
            self.pen = (1, 1, 0);
        }
        self.size = (w, h);
        self.scale = scale;
        self.origin = ((w as f32 - W * scale) / 2.0, (h as f32 - H * scale) / 2.0);
    }

    /// From screen pixels to the page.
    pub fn to_page(&self, x: f32, y: f32) -> (f32, f32) {
        ((x - self.origin.0) / self.scale, (y - self.origin.1) / self.scale)
    }

    fn target(&mut self) -> Result<(glow::Framebuffer, glow::Texture, i32, i32), String> {
        let (w, h) = self.size;
        if let Some(t) = self.target {
            if (t.2, t.3) == (w, h) {
                return Ok(t);
            }
            unsafe {
                self.gl.delete_framebuffer(t.0);
                self.gl.delete_texture(t.1);
            }
        }
        let gl = &self.gl;
        let tex = texture(gl)?;
        unsafe {
            gl.tex_image_2d(
                glow::TEXTURE_2D,
                0,
                glow::RGB10_A2 as i32,
                w,
                h,
                0,
                glow::RGBA,
                glow::UNSIGNED_INT_2_10_10_10_REV,
                glow::PixelUnpackData::Slice(None),
            );
            let fb = gl.create_framebuffer()?;
            gl.bind_framebuffer(glow::FRAMEBUFFER, Some(fb));
            gl.framebuffer_texture_2d(glow::FRAMEBUFFER, glow::COLOR_ATTACHMENT0, glow::TEXTURE_2D, Some(tex), 0);
            self.target = Some((fb, tex, w, h));
            Ok((fb, tex, w, h))
        }
    }

    fn set(&self, p: glow::Program, name: &str, v: &[f32]) {
        unsafe {
            let l = self.gl.get_uniform_location(p, name);
            match v {
                [a] => self.gl.uniform_1_f32(l.as_ref(), *a),
                [a, b] => self.gl.uniform_2_f32(l.as_ref(), *a, *b),
                _ => {}
            }
        }
    }

    fn bind(&self, p: glow::Program, unit: u32, name: &str, t: glow::Texture) {
        unsafe {
            self.gl.active_texture(glow::TEXTURE0 + unit);
            self.gl.bind_texture(glow::TEXTURE_2D, Some(t));
            let l = self.gl.get_uniform_location(p, name);
            self.gl.uniform_1_i32(l.as_ref(), unit as i32);
        }
    }

    pub fn background(&mut self, s: &Scene) -> Result<(), String> {
        let (fb, tex, tw, th) = self.target()?;
        let (w, h) = self.size;
        unsafe {
            self.gl.disable(glow::BLEND);
            self.gl.bind_vertex_array(Some(self.empty_vao));
            self.gl.bind_framebuffer(glow::FRAMEBUFFER, Some(fb));
            self.gl.viewport(0, 0, tw, th);
            let p = self.scene;
            self.gl.use_program(Some(p));
            self.bind(p, 0, "uLeft", self.left);
            self.bind(p, 1, "uRight", self.right);
            self.bind(p, 2, "uCity", self.city);
            self.set(p, "uHas", &[self.has_faces as u8 as f32, self.has_city as u8 as f32]);
            self.set(p, "uT", &[s.time]);
            self.set(p, "uAspect", &[w as f32 / h as f32]);
            self.set(p, "uMix", &[s.mix]);
            self.set(p, "uReveal", &[s.reveal]);
            self.set(p, "uPush", &[s.push]);
            self.set(p, "uDawn", &[s.dawn]);
            self.set(p, "uCam", &s.cam);
            self.gl.draw_arrays(glow::TRIANGLES, 0, 3);

            self.gl.bind_framebuffer(glow::FRAMEBUFFER, None);
            self.gl.viewport(0, 0, w, h);
            let p = self.film;
            self.gl.use_program(Some(p));
            self.bind(p, 0, "uScene", tex);
            self.set(p, "uRes", &[w as f32, h as f32]);
            self.set(p, "uT", &[s.time]);
            self.set(p, "uDim", &[s.dim]);
            self.set(p, "uBars", &[s.bars]);
            self.set(p, "uBlack", &[s.black]);
            self.gl.draw_arrays(glow::TRIANGLES, 0, 3);
        }
        Ok(())
    }

    fn quad(&mut self, r: [f32; 4], uv: [f32; 4], c: Color, par: [f32; 4]) {
        // Everything invisible is dropped here, so callers can fade freely.
        if c[3] <= 0.002 {
            return;
        }
        for (x, y) in [(0, 0), (1, 0), (0, 1), (1, 0), (1, 1), (0, 1)] {
            let (fx, fy) = (x as f32, y as f32);
            self.verts.extend_from_slice(&[r[0] + r[2] * fx, r[1] + r[3] * fy]);
            self.verts.extend_from_slice(&[uv[0] + (uv[2] - uv[0]) * fx, uv[1] + (uv[3] - uv[1]) * fy]);
            self.verts.extend_from_slice(&c);
            self.verts.extend_from_slice(&par);
        }
    }

    fn page(&self, x: f32, y: f32, w: f32, h: f32) -> [f32; 4] {
        [self.origin.0 + x * self.scale, self.origin.1 + y * self.scale, w * self.scale, h * self.scale]
    }

    const UNIT: [f32; 4] = [0.0, 0.0, 1.0, 1.0];

    /// Thin line; `soft` fades both ends.
    pub fn hairline(&mut self, x: f32, y: f32, w: f32, soft: bool, c: Color) {
        let mut r = self.page(x, y, w, 1.0);
        r[1] = r[1].round();
        r[3] = self.scale.round().max(1.0);
        self.quad(r, Self::UNIT, c, [if soft { 8.0 } else { 0.0 }, 0.0, 0.0, 0.0]);
    }

    /// A box in pixels around its own middle, larger than itself by `more` on each side.
    fn boxed(&mut self, r: [f32; 4], more: f32, mode: f32, last: f32, c: Color) {
        let mut p = self.page(r[0], r[1], r[2], r[3]);
        // On whole pixels the edges stay sharp.
        let (x1, y1) = ((p[0] + p[2]).round(), (p[1] + p[3]).round());
        (p[0], p[1]) = (p[0].round(), p[1].round());
        (p[2], p[3]) = (x1 - p[0], y1 - p[1]);
        let (hw, hh) = (p[2] / 2.0, p[3] / 2.0);
        let q = [p[0] - more, p[1] - more, p[2] + 2.0 * more, p[3] + 2.0 * more];
        self.quad(q, [-hw - more, -hh - more, hw + more, hh + more], c, [mode, hw, hh, last]);
    }

    /// Filled plate with round corners: x, y, width, height.
    pub fn plate(&mut self, r: [f32; 4], radius: f32, c: Color) {
        self.boxed(r, 1.0, 2.0, (radius * self.scale).min(r[2].min(r[3]) * self.scale / 2.0), c);
    }

    pub fn outline(&mut self, r: [f32; 4], radius: f32, c: Color) {
        self.boxed(r, 1.0, 3.0, (radius * self.scale).min(r[2].min(r[3]) * self.scale / 2.0), c);
    }

    /// Soft light (or shadow) around a plate.
    pub fn glow(&mut self, r: [f32; 4], reach: f32, c: Color) {
        let reach = reach * self.scale;
        self.boxed(r, reach, 6.0, reach, c);
    }

    pub fn dust(&mut self, x: f32, y: f32, size: f32, blur: f32, c: Color) {
        let r = self.page(x - size / 2.0, y - size / 2.0, size, size);
        self.quad(r, Self::UNIT, c, [4.0, blur, 0.0, 1.0]);
    }

    pub fn ring(&mut self, x: f32, y: f32, radius: f32, thick: f32, c: Color) {
        let r = self.page(x - radius, y - radius, radius * 2.0, radius * 2.0);
        self.quad(r, Self::UNIT, c, [5.0, thick / radius, radius * self.scale, 0.0]);
    }

    /// The official title around `x`, without the word "Remastered". Returns its height.
    pub fn title_art(&mut self, x: f32, y: f32, w: f32, c: Color) -> f32 {
        // Picture of 1280x720: first line at rows 120..397, "PART II" at 11..426 x 416..598.
        let k = w / 1280.0;
        let small = k * 0.62;
        let r = self.page(x - w / 2.0, y, w, 277.0 * k);
        self.quad(r, [0.0, 120.0 / 720.0, 1.0, 397.0 / 720.0], c, [7.0, 0.0, 0.0, 0.0]);
        let top = 277.0 * k + 22.0;
        let r = self.page(x - 415.0 * small / 2.0, y + top, 415.0 * small, 182.0 * small);
        self.quad(r, [11.0 / 1280.0, 416.0 / 720.0, 426.0 / 1280.0, 598.0 / 720.0], c, [7.0, 0.0, 0.0, 0.0]);
        top + 182.0 * small
    }

    /// The font for the whole text: one missing letter is enough to take the second one.
    fn face_for(&self, font: Font, s: &str) -> usize {
        let lacks = |c: char| !c.is_whitespace() && self.fonts[font as usize].lookup_glyph_index(c) == 0;
        font as usize + if s.chars().any(lacks) { 3 } else { 0 }
    }

    fn glyph(&mut self, font: usize, ch: char, px: f32) -> Glyph {
        let key = (font, ch, (px * 4.0) as u32);
        if let Some(g) = self.glyphs.get(&key) {
            return *g;
        }
        let (m, bits) = self.fonts[font].rasterize(ch, px);
        let (w, h) = (m.width as i32, m.height as i32);
        if self.pen.0 + w + 1 > ATLAS {
            self.pen = (1, self.pen.1 + self.pen.2 + 1, 0);
        }
        if self.pen.1 + h + 1 > ATLAS {
            // Full: start again. Letters already queued this frame may flicker once.
            self.glyphs.clear();
            self.pen = (1, 1, 0);
        }
        let (x, y, row) = self.pen;
        if w > 0 && h > 0 {
            unsafe {
                self.gl.active_texture(glow::TEXTURE0);
                self.gl.bind_texture(glow::TEXTURE_2D, Some(self.atlas));
                self.gl.tex_sub_image_2d(
                    glow::TEXTURE_2D,
                    0,
                    x,
                    y,
                    w,
                    h,
                    glow::RED,
                    glow::UNSIGNED_BYTE,
                    glow::PixelUnpackData::Slice(Some(&bits)),
                );
            }
        }
        self.pen = (x + w + 1, y, row.max(h));
        let s = ATLAS as f32;
        let g = Glyph {
            uv: [x as f32 / s, y as f32 / s, (x + w) as f32 / s, (y + h) as f32 / s],
            size: [w as f32, h as f32],
            off: [m.xmin as f32, -(m.ymin as f32) - h as f32],
            advance: m.advance_width,
        };
        self.glyphs.insert(key, g);
        g
    }

    pub fn width(&mut self, font: Font, size: f32, track: f32, s: &str) -> f32 {
        let px = size * self.scale;
        let font = self.face_for(font, s);
        let w: f32 = s.chars().map(|c| self.fonts[font].metrics(c, px).advance_width / self.scale + track).sum();
        (w - track).max(0.0)
    }

    /// `y` is the baseline. Returns the end of the line.
    #[allow(clippy::too_many_arguments)]
    pub fn text(&mut self, font: Font, size: f32, track: f32, x: f32, y: f32, c: Color, s: &str) -> f32 {
        let px = size * self.scale;
        let mut pen = self.origin.0 + x * self.scale;
        let base = (self.origin.1 + y * self.scale).round();
        let font = self.face_for(font, s);
        for ch in s.chars() {
            let g = self.glyph(font, ch, px);
            if g.size[0] > 0.0 {
                let r = [(pen + g.off[0]).round(), base + g.off[1], g.size[0], g.size[1]];
                self.quad(r, g.uv, c, [1.0, 0.0, 0.0, 0.0]);
            }
            pen += g.advance + track * self.scale;
        }
        (pen - self.origin.0) / self.scale - track
    }

    /// The same around `x`.
    #[allow(clippy::too_many_arguments)]
    pub fn centred(&mut self, font: Font, size: f32, track: f32, x: f32, y: f32, c: Color, s: &str) {
        let w = self.width(font, size, track, s);
        self.text(font, size, track, x - w / 2.0, y, c, s);
    }

    /// Cuts the text with dots so that it fits.
    pub fn fit(&mut self, font: Font, size: f32, s: &str, max: f32) -> String {
        if self.width(font, size, 0.0, s) <= max {
            return s.to_string();
        }
        let mut t: String = s.to_string();
        while t.pop().is_some() {
            let cut = format!("{}…", t.trim_end());
            if self.width(font, size, 0.0, &cut) <= max {
                return cut;
            }
        }
        String::new()
    }

    pub fn wrap(&mut self, font: Font, size: f32, s: &str, max: f32) -> Vec<String> {
        let mut out = vec![];
        for par in s.lines() {
            let mut line = String::new();
            for word in par.split_whitespace() {
                let next = if line.is_empty() { word.to_string() } else { format!("{line} {word}") };
                if !line.is_empty() && self.width(font, size, 0.0, &next) > max {
                    out.push(std::mem::replace(&mut line, word.to_string()));
                } else {
                    line = next;
                }
            }
            let fitted = self.fit(font, size, &line, max);
            out.push(fitted);
        }
        out
    }

    pub fn flush(&mut self) {
        if self.verts.is_empty() {
            return;
        }
        unsafe {
            let bytes = std::slice::from_raw_parts(self.verts.as_ptr() as *const u8, self.verts.len() * 4);
            self.gl.enable(glow::BLEND);
            self.gl.blend_func(glow::ONE, glow::ONE_MINUS_SRC_ALPHA);
            let p = self.ui;
            self.gl.use_program(Some(p));
            self.set(p, "uRes", &[self.size.0 as f32, self.size.1 as f32]);
            self.set(p, "uScale", &[self.scale]);
            self.bind(p, 0, "uAtlas", self.atlas);
            self.bind(p, 1, "uTitle", self.title);
            self.gl.bind_vertex_array(Some(self.vao));
            self.gl.bind_buffer(glow::ARRAY_BUFFER, Some(self.vbo));
            self.gl.buffer_data_u8_slice(glow::ARRAY_BUFFER, bytes, glow::STREAM_DRAW);
            self.gl.draw_arrays(glow::TRIANGLES, 0, (self.verts.len() / FLOATS) as i32);
        }
        self.verts.clear();
    }

    /// The picture as it is, RGBA from the bottom up.
    pub fn frame(&self) -> Vec<u8> {
        let mut px = vec![0u8; self.size.0 as usize * self.size.1 as usize * 4];
        unsafe {
            let to = glow::PixelPackData::Slice(Some(&mut px));
            self.gl.read_pixels(0, 0, self.size.0 as i32, self.size.1 as i32, glow::RGBA, glow::UNSIGNED_BYTE, to);
        }
        px
    }

    /// Picture of the screen, for tests.
    pub fn screenshot(&self, path: &str) -> std::io::Result<()> {
        let (w, h) = (self.size.0 as usize, self.size.1 as usize);
        let px = self.frame();
        let mut out = format!("P6\n{w} {h}\n255\n").into_bytes();
        for row in px.chunks(w * 4).rev() {
            out.extend(row.chunks(4).flat_map(|p| [p[0], p[1], p[2]]));
        }
        std::fs::write(path, out)
    }
}
