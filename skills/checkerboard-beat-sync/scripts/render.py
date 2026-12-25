#!/usr/bin/env python3
"""
VibeCut-Skills :: checkerboard-beat-sync
Self-contained 150 BPM beat-sync motion-graphics renderer.
Dependencies: Python >= 3.9, Pillow, NumPy, FFmpeg (in PATH).
"""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CONFIG_PATH = os.path.join(SKILL_DIR, "config.json")
DEFAULT_SPEC_PATH = os.path.join(SKILL_DIR, "beats_spec.json")

# ---------- Built-in Theme Presets ----------
THEME_PRESETS = {
    "classic-red": {
        "primary_rgb": [168, 22, 24],
        "secondary_rgb": [5, 5, 5],
        "intro_rgb": [165, 8, 26],
        "glitch_rgb": [232, 16, 12],
        "star_fill_rgb": [178, 26, 28],
        "star_inner_rgb": [142, 16, 20],
        "star_stroke_rgb": [245, 240, 240],
        "ghost_tint": [0.94, 0.78, 0.76, 12.0, 0.0, 0.0],
    },
    "cyber-blue": {
        "primary_rgb": [18, 124, 245],
        "secondary_rgb": [6, 10, 20],
        "intro_rgb": [12, 118, 255],
        "glitch_rgb": [0, 175, 255],
        "star_fill_rgb": [24, 148, 255],
        "star_inner_rgb": [10, 74, 180],
        "star_stroke_rgb": [230, 248, 255],
        "ghost_tint": [0.76, 0.86, 0.98, 0.0, 4.0, 18.0],
    },
    "toxic-green": {
        "primary_rgb": [28, 208, 96],
        "secondary_rgb": [6, 11, 8],
        "intro_rgb": [18, 196, 86],
        "glitch_rgb": [36, 238, 108],
        "star_fill_rgb": [30, 218, 102],
        "star_inner_rgb": [14, 130, 58],
        "star_stroke_rgb": [235, 255, 242],
        "ghost_tint": [0.76, 0.96, 0.80, 0.0, 14.0, 4.0],
    },
    "gold-noir": {
        "primary_rgb": [212, 160, 24],
        "secondary_rgb": [8, 7, 6],
        "intro_rgb": [205, 148, 18],
        "glitch_rgb": [242, 188, 36],
        "star_fill_rgb": [224, 170, 28],
        "star_inner_rgb": [146, 104, 12],
        "star_stroke_rgb": [255, 248, 224],
        "ghost_tint": [0.96, 0.88, 0.72, 14.0, 8.0, 0.0],
    },
}

HEART_PIXELS = [
    [0, 1, 1, 0, 0, 1, 1, 0],
    [1, 1, 1, 1, 1, 1, 1, 1],
    [1, 1, 1, 1, 1, 1, 1, 1],
    [1, 1, 1, 1, 1, 1, 1, 1],
    [0, 1, 1, 1, 1, 1, 1, 0],
    [0, 0, 1, 1, 1, 1, 0, 0],
    [0, 0, 0, 1, 1, 0, 0, 0],
]

OUTRO_HEARTS = [
    (0.50, 0.45, 22, 1.00),
    (0.74, 0.72, 26, 1.00),
    (0.24, 0.56, 12, 0.90),
    (0.32, 0.64,  9, 0.85),
    (0.22, 0.30, 18, 0.55),
    (0.76, 0.28, 16, 0.50),
    (0.15, 0.78, 15, 0.45),
    (0.62, 0.22, 14, 0.40),
    (0.86, 0.52, 13, 0.35),
    (0.42, 0.76, 14, 0.35),
    (0.12, 0.45, 11, 0.30),
    (0.88, 0.84, 12, 0.25),
    (0.38, 0.20, 13, 0.25),
    (0.65, 0.54, 15, 0.45),
    (0.52, 0.86, 11, 0.20),
]


# ---------- Preflight Check (Runs Before Heavy Imports) ----------
def run_env_check() -> int:
    missing = []
    install_hints = []
    info = {
        "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "pillow": False,
        "numpy": False,
        "ffmpeg": False,
    }
    if sys.version_info < (3, 9):
        missing.append("python>=3.9")
        install_hints.append("Upgrade Python to 3.9 or newer.")

    try:
        import PIL  # noqa: F401
        info["pillow"] = True
    except ImportError:
        missing.append("pillow")

    try:
        import numpy  # noqa: F401
        info["numpy"] = True
    except ImportError:
        missing.append("numpy")

    if "pillow" in missing or "numpy" in missing:
        pkgs = " ".join(p for p in ["pillow", "numpy"] if p in missing)
        install_hints.append(f"pip install {pkgs}")

    ffmpeg_bin = shutil.which("ffmpeg")
    if ffmpeg_bin:
        info["ffmpeg"] = ffmpeg_bin
    else:
        missing.append("ffmpeg")
        install_hints.append("Install FFmpeg and add it to PATH (e.g. winget install Gyan.FFmpeg / brew install ffmpeg).")

    ok = len(missing) == 0
    payload = {"ok": ok, "env": info, "missing": missing, "install_hints": install_hints}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if ok else 1


# ---------- Main Rendering Engine ----------
def deep_merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        elif v is not None:
            out[k] = v
    return out


def synthesize_demo_bgm(wav_path: str, spec: dict):
    """Synthesize a crisp 150 BPM electronic beat track synced exactly to beats_spec.json."""
    import numpy as np

    sr = 44100
    dur = spec["total_frames"] / float(spec["fps"])
    n_samples = int(round(dur * sr))
    fps = float(spec["fps"])
    buf = np.zeros(n_samples, dtype=np.float32)

    def add_kick(t_sec: float, amp: float = 0.85, pitch_hi: float = 155.0, pitch_lo: float = 46.0):
        idx = int(round(t_sec * sr))
        length = int(0.18 * sr)
        if idx >= n_samples:
            return
        end = min(n_samples, idx + length)
        t = np.arange(end - idx, dtype=np.float32) / sr
        freq = pitch_lo + (pitch_hi - pitch_lo) * np.exp(-t * 36.0)
        phase = 2.0 * np.pi * np.cumsum(freq) / sr
        env = np.exp(-t * 16.0)
        buf[idx:end] += amp * np.sin(phase) * env

    def add_snare(t_sec: float, amp: float = 0.35):
        idx = int(round(t_sec * sr))
        length = int(0.11 * sr)
        if idx >= n_samples:
            return
        end = min(n_samples, idx + length)
        t = np.arange(end - idx, dtype=np.float32) / sr
        rng = np.random.default_rng(int(t_sec * 1000) + 7)
        noise = rng.standard_normal(end - idx).astype(np.float32)
        env = np.exp(-t * 28.0)
        tone = np.sin(2.0 * np.pi * 210.0 * t) * np.exp(-t * 24.0)
        buf[idx:end] += amp * (0.65 * noise * env + 0.35 * tone)

    def add_sub_pulse(t_sec: float, freq_hz: float, dur_s: float = 0.14, amp: float = 0.25):
        idx = int(round(t_sec * sr))
        length = int(dur_s * sr)
        if idx >= n_samples:
            return
        end = min(n_samples, idx + length)
        t = np.arange(end - idx, dtype=np.float32) / sr
        env = np.minimum(1.0, t / 0.008) * np.exp(-t * 10.0)
        sig = np.tanh(1.8 * np.sin(2.0 * np.pi * freq_hz * t))
        buf[idx:end] += amp * sig * env

    # Intro strobe pulses
    for f in [5, 16, 27, 31, 37, 44, 55, 61, 68, 75]:
        add_sub_pulse(f / fps, 72.0 if f != 44 else 96.0, dur_s=0.18 if f != 44 else 0.28, amp=0.35)
    # Glitch riser f=82..89
    for k, f in enumerate(range(82, 90)):
        add_sub_pulse(f / fps, 140.0 + k * 55.0, dur_s=0.06, amp=0.22)
    # Main 32 beat hits
    section_starts = {s["start"] for s in spec["sections"]}
    bass_notes = [55.0, 55.0, 65.4, 73.4, 55.0, 55.0, 82.4, 73.4]
    for i, f in enumerate(spec["beat_hits"]):
        t_s = f / fps
        heavy = f in section_starts
        add_kick(t_s, amp=0.95 if heavy else 0.78)
        if i % 2 == 1 or heavy:
            add_snare(t_s, amp=0.40 if heavy else 0.24)
        add_sub_pulse(t_s, bass_notes[i % len(bass_notes)], dur_s=0.34, amp=0.30)

    # Soft limit & write 16-bit stereo WAV
    buf = np.tanh(buf * 0.95) * 0.88
    pcm = (np.clip(buf, -1.0, 1.0) * 32767.0).astype(np.int16)
    stereo = np.stack([pcm, pcm], axis=1)
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(stereo.tobytes())


def generate_demo_pose(pose_type: str):
    """Generate crisp vector pop-art demo character PNGs (RGBA) when --demo is used."""
    import numpy as np
    from PIL import Image, ImageDraw

    W, H = 900, 1200
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Stylized techwear shoulders & collar
    d.polygon([(80, 1200), (170, 740), (730, 740), (820, 1200)], fill=(238, 242, 248, 255), outline=(28, 28, 36, 255), width=12)
    d.polygon([(310, 740), (450, 1200), (590, 740)], fill=(24, 26, 34, 255))
    # High collar
    d.polygon([(230, 620), (310, 780), (590, 780), (670, 620)], fill=(242, 246, 252, 255), outline=(28, 28, 36, 255), width=10)
    # Head
    d.ellipse([235, 190, 665, 650], fill=(255, 224, 198, 255), outline=(36, 26, 22, 255), width=11)
    # Spiky golden anime hair
    hair_pts = [
        (170, 390), (200, 210), (140, 180), (285, 130), (340, 40),
        (455, 115), (560, 45), (610, 135), (755, 190), (695, 260),
        (735, 400), (655, 345), (610, 265), (510, 330), (450, 245),
        (370, 340), (295, 265), (245, 345),
    ]
    d.polygon(hair_pts, fill=(242, 196, 94, 255), outline=(58, 38, 22, 255), width=10)

    # Heterochromia eyes (left amber, right glowing cyan +)
    d.ellipse([305, 395, 395, 470], fill=(255, 255, 255, 255), outline=(30, 24, 22, 255), width=7)
    d.ellipse([325, 408, 382, 464], fill=(158, 92, 24, 255))
    d.ellipse([342, 424, 368, 450], fill=(38, 22, 10, 255))

    d.ellipse([505, 395, 595, 470], fill=(255, 255, 255, 255), outline=(30, 24, 22, 255), width=7)
    d.ellipse([518, 406, 578, 466], fill=(36, 196, 255, 255))
    d.line([(548, 418), (548, 454)], fill=(255, 255, 255, 255), width=9)
    d.line([(530, 436), (566, 436)], fill=(255, 255, 255, 255), width=9)

    if pose_type == "A":
        # Smirk + bold pointing hand foreground
        d.arc([385, 515, 520, 585], start=10, end=165, fill=(40, 26, 24, 255), width=9)
        d.rounded_rectangle([395, 670, 560, 960], radius=65, fill=(255, 218, 190, 255), outline=(38, 26, 22, 255), width=12)
        d.rounded_rectangle([435, 480, 520, 740], radius=42, fill=(255, 222, 194, 255), outline=(38, 26, 22, 255), width=11)
    else:
        # Cool smirk + hand on chin
        d.line([(400, 548), (505, 535)], fill=(40, 26, 24, 255), width=9)
        d.rounded_rectangle([350, 610, 515, 810], radius=55, fill=(255, 218, 190, 255), outline=(38, 26, 22, 255), width=11)
        d.rounded_rectangle([360, 540, 425, 665], radius=30, fill=(255, 222, 194, 255), outline=(38, 26, 22, 255), width=10)

    return np.array(im, dtype=np.uint8)


def auto_cutout_solid_bg(im_rgba, tolerance: int = 36):
    """
    Remove uniform solid backdrop (e.g. white JPG from Seedream) using fast C-level
    border flood-fill, preserving interior white clothing enclosed by outlines.
    Checks top corners (ignoring bottom edge where chest-up portraits naturally touch).
    """
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    arr = np.array(im_rgba, dtype=np.uint8)
    # If image already has meaningful transparency (>5% transparent pixels), keep it as-is
    if (arr[:, :, 3] < 20).mean() > 0.05:
        return im_rgba

    w, h = im_rgba.size
    p = max(4, min(16, w // 20, h // 20))
    tl = arr[:p, :p, :3].astype(np.float32)
    tr = arr[:p, w - p:, :3].astype(np.float32)
    tl_med = np.median(tl.reshape(-1, 3), axis=0)
    tr_med = np.median(tr.reshape(-1, 3), axis=0)
    corner_diff = float(np.abs(tl_med - tr_med).max())
    corner_std = max(float(tl.std()), float(tr.std()))

    if corner_diff > 28.0 or corner_std > 22.0:
        print(
            f"[warn] Top corners look non-uniform (diff={corner_diff:.1f}, std={corner_std:.1f}); "
            "skipping auto solid-bg cutout. Provide a transparent PNG or solid-background photo for best results.",
            file=sys.stderr,
        )
        return im_rgba

    bg_color = (tl_med + tr_med) * 0.5
    sentinel = (1, 254, 2)
    rgb = im_rgba.convert("RGB").copy()

    # Collect candidate border seeds along top, left, right, and bottom that match bg_color
    raw_seeds = [
        (0, 0), (w - 1, 0), (w // 4, 0), (w // 2, 0), (3 * w // 4, 0),
        (0, h // 4), (w - 1, h // 4), (0, h // 2), (w - 1, h // 2),
        (0, 3 * h // 4), (w - 1, 3 * h // 4), (0, h - 1), (w - 1, h - 1),
    ]
    for sx, sy in raw_seeds:
        px = arr[sy, sx, :3].astype(np.float32)
        if float(np.abs(px - bg_color).max()) <= tolerance:
            try:
                ImageDraw.floodfill(rgb, (sx, sy), sentinel, thresh=tolerance)
            except Exception:
                pass

    rgb_arr = np.array(rgb, dtype=np.uint8)
    is_bg = (rgb_arr[:, :, 0] == sentinel[0]) & (rgb_arr[:, :, 1] == sentinel[1]) & (rgb_arr[:, :, 2] == sentinel[2])

    alpha = np.where(is_bg, 0, 255).astype(np.uint8)
    # Soften alpha edges by ~1px to eliminate jagged fringes
    alpha_im = Image.fromarray(alpha, mode="L").filter(ImageFilter.GaussianBlur(radius=1.0))
    alpha_clean = np.clip((np.array(alpha_im, dtype=np.float32) - 24.0) * (255.0 / 210.0), 0, 255).astype(np.uint8)

    arr[:, :, 3] = alpha_clean
    return Image.fromarray(arr, mode="RGBA")


def load_character_rgba(path: str, target_h: int, auto_cutout: bool, tolerance: int, mirror_x: bool = False):
    import numpy as np
    from PIL import Image

    im = Image.open(path).convert("RGBA")
    if auto_cutout:
        im = auto_cutout_solid_bg(im, tolerance=tolerance)
    if mirror_x:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

    # Trim empty transparent margins so scaling/positioning stays predictable across arbitrary photos
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)

    w, h = im.size
    target_w = max(1, int(round(w * (target_h / float(h)))))
    im = im.resize((target_w, target_h), Image.Resampling.LANCZOS)
    return np.array(im, dtype=np.uint8)


def vertical_motion_blur_rgba(arr, kernel_len: int):
    import numpy as np

    k = int(round(kernel_len))
    if k <= 1:
        return arr
    if k % 2 == 0:
        k += 1
    r = k // 2

    f = arr.astype(np.float32)
    alpha = f[:, :, 3:4] / 255.0
    pre = np.concatenate([f[:, :, :3] * alpha, f[:, :, 3:4]], axis=2)

    padded = np.pad(pre, ((r + 1, r), (0, 0), (0, 0)), mode="constant", constant_values=0.0)
    csum = np.cumsum(padded, axis=0)
    blurred_pre = (csum[k:] - csum[:-k]) / float(k)

    out_a = np.clip(blurred_pre[:, :, 3:4], 0.0, 255.0)
    safe_a = np.where(out_a > 1e-3, out_a / 255.0, 1.0)
    out_rgb = np.where(out_a > 1e-3, blurred_pre[:, :, :3] / safe_a, 0.0)
    return np.concatenate([np.clip(out_rgb, 0, 255), out_a], axis=2).astype(np.uint8)


def alpha_composite_np(dst_rgb, src_rgba, x0: int, y0: int, opacity: float = 1.0):
    import numpy as np

    H, W, _ = dst_rgb.shape
    sh, sw, _ = src_rgba.shape
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x0 + sw), min(H, y0 + sh)
    if dx0 >= dx1 or dy0 >= dy1:
        return
    sx0, sy0 = dx0 - x0, dy0 - y0
    src_crop = src_rgba[sy0:sy0 + (dy1 - dy0), sx0:sx0 + (dx1 - dx0)]
    a = (src_crop[:, :, 3:4].astype(np.float32) / 255.0) * opacity
    dst_crop = dst_rgb[dy0:dy1, dx0:dx1].astype(np.float32)
    dst_rgb[dy0:dy1, dx0:dx1] = (src_crop[:, :, :3].astype(np.float32) * a + dst_crop * (1.0 - a)).astype(np.uint8)


def make_ghost_variant(char_rgba, tint_params):
    import numpy as np

    mr, mg, mb, ar, ag, ab = tint_params
    arr = char_rgba.astype(np.float32)
    arr[:, :, 0] = np.clip(arr[:, :, 0] * mr + ar, 0, 255)
    arr[:, :, 1] = np.clip(arr[:, :, 1] * mg + ag, 0, 255)
    arr[:, :, 2] = np.clip(arr[:, :, 2] * mb + ab, 0, 255)
    return arr.astype(np.uint8)


def make_slanted_mask(W: int, H: int, strip_cfg: dict):
    import numpy as np

    xs = (np.arange(W, dtype=np.float32) / W)[None, :]
    ys = np.arange(H, dtype=np.float32)[:, None]
    y_top = (strip_cfg["y_top_left_ratio"] + strip_cfg["slope"] * xs) * H
    y_bot = (strip_cfg["y_bot_left_ratio"] + strip_cfg["slope"] * xs) * H
    top_aa = np.clip((ys - y_top) / 1.5 + 0.5, 0.0, 1.0)
    bot_aa = np.clip((y_bot - ys) / 1.5 + 0.5, 0.0, 1.0)
    return (top_aa * bot_aa)[:, :, None]


def render_bg_pattern(W: int, H: int, pattern: str, tile_px: float, scroll_x: float, zoom: float, primary_rgb, secondary_rgb):
    import numpy as np

    cx, cy = W * 0.5, H * 0.5
    xs = (np.arange(W, dtype=np.float32) - cx) / zoom + cx - scroll_x
    ys = (np.arange(H, dtype=np.float32) - cy) / zoom + cy

    if pattern == "stripes":
        # Bold diagonal graphic stripes
        band = np.floor((xs[None, :] + ys[:, None] * 0.65) / (tile_px * 0.85)).astype(np.int32)
        mask = (band & 1) == 0
    elif pattern == "dots":
        # Pop-art halftone polka dots on dark backdrop
        gx = ((xs[None, :] % tile_px) / tile_px) - 0.5
        gy = ((ys[:, None] % tile_px) / tile_px) - 0.5
        mask = (gx * gx + gy * gy) < 0.14
    else:
        # Classic checkerboard
        ix = np.floor(xs / tile_px).astype(np.int32)[None, :]
        iy = np.floor(ys / tile_px).astype(np.int32)[:, None]
        mask = ((ix + iy) & 1) == 0

    c1 = np.array(primary_rgb, dtype=np.uint8)
    c2 = np.array(secondary_rgb, dtype=np.uint8)
    return np.where(mask[:, :, None], c1, c2)


def make_4point_star_rgba(diameter: int, angle_deg: float, scale: float, theme: dict):
    import numpy as np
    from PIL import Image, ImageDraw

    ss = 2
    box = int(diameter * 1.45)
    canvas = box * ss
    im = Image.new("RGBA", (canvas, canvas), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)

    cx = canvas / 2.0
    cy = canvas / 2.0
    r_outer = (diameter * 0.48 * scale) * ss
    r_inner = (diameter * 0.088 * scale) * ss

    pts_raw = [
        (0.0, -r_outer), (r_inner, -r_inner),
        (r_outer, 0.0), (r_inner, r_inner),
        (0.0, r_outer), (-r_inner, r_inner),
        (-r_outer, 0.0), (-r_inner, -r_inner),
    ]
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    pts = [(cx + x * ca - y * sa, cy + x * sa + y * ca) for (x, y) in pts_raw]

    fill_c = tuple(theme["star_fill_rgb"]) + (255,)
    inner_c = tuple(theme["star_inner_rgb"]) + (220,)
    stroke_c = tuple(theme["star_stroke_rgb"]) + (255,)

    draw.polygon(pts, fill=fill_c)
    pts_inner = [(cx + (x - cx) * 0.55, cy + (y - cy) * 0.55) for (x, y) in pts]
    draw.polygon(pts_inner, fill=inner_c)

    stroke_w = max(2, int(round(2.4 * ss * (diameter / 360.0))))
    draw.line(pts + [pts[0]], fill=stroke_c, width=stroke_w, joint="curve")

    return np.array(im.resize((box, box), Image.Resampling.LANCZOS), dtype=np.uint8)


def render_intro_frame(f: int, W: int, H: int, spec: dict, theme: dict):
    import numpy as np

    curve = spec["intro_frames"]["bottom_red_curve"]
    val = curve[f]
    if val < 1.0:
        return np.zeros((H, W, 3), dtype=np.uint8)

    ys = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    ir, ig, ib = theme["intro_rgb"]
    if f in spec["intro_frames"]["surge_frames"]:
        surge_t = {44: 0.55, 45: 0.85, 46: 1.0, 47: 1.0, 48: 1.0, 49: 1.0, 50: 0.82, 51: 0.45}[f]
        grad = np.clip((ys - (0.04 + 0.20 * (1.0 - surge_t))) / (0.42 + 0.20 * (1.0 - surge_t)), 0.0, 1.0) ** 1.15
        mult = val / 151.0
    else:
        grad = np.clip((ys - 0.34) / 0.66, 0.0, 1.0) ** 1.75
        mult = (val / 110.0) * 0.90

    col = np.stack([
        np.clip(grad * ir * mult, 0, 255),
        np.clip(grad * ig * mult, 0, 255),
        np.clip(grad * ib * mult, 0, 255),
    ], axis=2)
    return np.broadcast_to(col, (H, W, 3)).astype(np.uint8).copy()


def render_glitch_frame(f: int, W: int, H: int, pattern: str, tile_px: float, theme: dict):
    import numpy as np

    rng = np.random.default_rng(1000 + f * 37)
    grid_x = 20
    cell = W // grid_x
    grid_y = max(20, H // cell)
    img = np.zeros((H, W, 3), dtype=np.uint8)
    gr, gg, gb = theme["glitch_rgb"]
    sec_c = tuple(theme["secondary_rgb"])

    if f == 82:
        for y in range(grid_y):
            for x in range(grid_x):
                if (x > grid_x * 0.65 and y > grid_y * 0.65) or rng.random() < 0.04:
                    s = float(rng.uniform(0.65, 1.0))
                    img[y*cell:(y+1)*cell, x*cell:(x+1)*cell] = (int(gr*s), int(gg*s), int(gb*s))
    elif f == 83:
        for y in range(grid_y):
            for x in range(grid_x):
                p = 0.22 + 0.55 * (y / grid_y) + 0.15 * (x / grid_x)
                if rng.random() < p:
                    s = float(rng.uniform(0.75, 1.0))
                    img[y*cell:(y+1)*cell, x*cell:(x+1)*cell] = (int(gr*s), int(gg*s), int(gb*s))
    elif 84 <= f <= 88:
        img[:, :] = (gr, gg, gb)
        notch = [
            (0, 5), (0, 6), (0, 7), (0, 8), (0, 9), (0, 10), (0, 11),
            (1, 5), (1, 6), (1, 7), (1, 8), (1, 9), (1, 10),
            (2, 7), (2, 8), (2, 9), (3, 8), (3, 9),
            (0, 14), (0, 15), (1, 15),
        ]
        for (by, bx) in notch:
            img[by*cell:(by+1)*cell, bx*cell:(bx+1)*cell] = sec_c
        rng_fixed = np.random.default_rng(8400)
        for _ in range(30):
            gy = int(rng_fixed.integers(1, grid_y - 1))
            gx = int(rng_fixed.integers(0, grid_x - 2))
            w_blk = int(rng_fixed.integers(1, 3))
            h_sub = max(4, cell // 3)
            shift = int((f - 84) % 2) * (cell // 6)
            y_pos = gy * cell + shift
            cols = [sec_c, (215, 180, 36), (38, 160, 175), (gr // 2, gg // 2, gb // 2)]
            img[y_pos:min(H, y_pos + h_sub), gx*cell:min(W, (gx+w_blk)*cell)] = cols[int(rng_fixed.integers(0, len(cols)))]
    else:
        img = render_bg_pattern(W, H, pattern, tile_px, scroll_x=0.0, zoom=1.0,
                                primary_rgb=theme["primary_rgb"], secondary_rgb=theme["secondary_rgb"])
        for _ in range(18):
            gy = int(rng.integers(1, grid_y - 1))
            gx = int(rng.integers(1, grid_x - 2))
            h_sub = max(4, cell // 3)
            col = [(240, 240, 240), (30, 210, 120), (220, 190, 30)][int(rng.integers(0, 3))]
            img[gy*cell:min(H, gy*cell+h_sub), gx*cell:min(W, (gx+2)*cell)] = col
    return img


def make_pixel_hearts_mask(W: int, H: int, progress: float):
    import numpy as np

    hp = np.array(HEART_PIXELS, dtype=np.uint8)
    mask = np.zeros((H, W), dtype=bool)
    scale_ref = W / 1080.0
    for idx, (cxr, cyr, base_bit, persist) in enumerate(OUTRO_HEARTS):
        if progress > persist + 0.15:
            continue
        fade_s = 1.0 if progress < persist * 0.7 else max(0.35, 1.0 - (progress - persist * 0.7) * 1.1)
        bit = max(4, int(round(base_bit * scale_ref * fade_s)))
        ph, pw = hp.shape[0] * bit, hp.shape[1] * bit
        drift_t = min(progress, 0.72)
        cx = int(round(cxr * W + math.sin(idx * 2.1) * 18 * drift_t))
        cy = int(round(cyr * H + math.cos(idx * 1.7) * 14 * drift_t))
        y0, x0 = cy - ph // 2, cx - pw // 2
        heart_big = np.repeat(np.repeat(hp, bit, axis=0), bit, axis=1).astype(bool)
        dy0, dx0 = max(0, y0), max(0, x0)
        dy1, dx1 = min(H, y0 + ph), min(W, x0 + pw)
        if dy0 < dy1 and dx0 < dx1:
            mask[dy0:dy1, dx0:dx1] |= heart_big[dy0 - y0:dy0 - y0 + (dy1 - dy0), dx0 - x0:dx0 - x0 + (dx1 - dx0)]
    return mask


def save_qa_sheet(captured: dict, qa_path: str, W: int, H: int):
    from PIL import Image, ImageDraw

    qa_order = [
        (47, "f47 Intro Surge"),
        (85, "f85 Glitch"),
        (99, "f99 Beat Hit A"),
        (105, "f105 Crisp A"),
        (180, "f180 Cut Hit B"),
        (186, "f186 Crisp B"),
        (457, "f457 BG Erode"),
        (461, "f461 Pixel Hearts"),
    ]
    thumb_w = 320
    thumb_h = int(round(thumb_w * (H / float(W))))
    sheet = Image.new("RGB", (thumb_w * 4, thumb_h * 2), (12, 12, 12))
    draw = ImageDraw.Draw(sheet)

    for idx, (fno, label) in enumerate(qa_order):
        if fno not in captured:
            continue
        im = Image.fromarray(captured[fno], mode="RGB").resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        gx, gy = (idx % 4) * thumb_w, (idx // 4) * thumb_h
        sheet.paste(im, (gx, gy))
        draw.rectangle([gx + 4, gy + 4, gx + 148, gy + 24], fill=(0, 0, 0))
        draw.text((gx + 8, gy + 7), label, fill=(240, 240, 240))

    os.makedirs(os.path.dirname(os.path.abspath(qa_path)), exist_ok=True)
    sheet.save(qa_path)
    print(f"[qa] Saved 8-frame QA sheet -> {qa_path}", flush=True)


def render_video(args):
    import numpy as np

    with open(DEFAULT_CONFIG_PATH, "r", encoding="utf-8") as cf:
        cfg = json.load(cf)
    if args.config:
        with open(args.config, "r", encoding="utf-8") as ucf:
            cfg = deep_merge(cfg, json.load(ucf))
    with open(DEFAULT_SPEC_PATH, "r", encoding="utf-8") as sf:
        spec = json.load(sf)

    # Apply CLI overrides onto config
    if args.pose_a:
        cfg["inputs"]["pose_a"] = args.pose_a
    if args.pose_b:
        cfg["inputs"]["pose_b"] = args.pose_b
    if args.audio:
        cfg["inputs"]["audio"] = args.audio
    if args.auto_cutout is not None:
        cfg["inputs"]["auto_cutout"] = args.auto_cutout
    if args.mirror_b:
        cfg["inputs"]["mirror_b"] = True
    if args.theme:
        cfg["style"]["theme"] = args.theme
    if args.pattern:
        cfg["style"]["pattern"] = args.pattern
    if args.ratio:
        cfg["output"]["ratio"] = args.ratio

    ratio = cfg["output"]["ratio"]
    if ratio == "9:16":
        W, H = 1080, 1920
        strip_cfg = spec["slanted_strip_9x16"]
    elif ratio == "1:1":
        W, H = 1080, 1080
        strip_cfg = spec["slanted_strip_1x1"]
    else:
        raise ValueError(f"Unsupported ratio '{ratio}'. Use '1:1' or '9:16'.")

    theme_name = cfg["style"]["theme"]
    if theme_name not in THEME_PRESETS:
        raise ValueError(f"Unknown theme '{theme_name}'. Choose from: {list(THEME_PRESETS.keys())}")
    theme = dict(THEME_PRESETS[theme_name])
    if cfg["style"].get("custom_colors"):
        theme.update(cfg["style"]["custom_colors"])

    pattern = cfg["style"]["pattern"]
    if pattern not in ("checkerboard", "stripes", "dots"):
        raise ValueError(f"Unknown pattern '{pattern}'. Choose from: checkerboard, stripes, dots.")

    fps = spec["fps"]
    total_frames = spec["total_frames"]
    strip_h = (strip_cfg["y_bot_left_ratio"] - strip_cfg["y_top_left_ratio"]) * H
    tile_px = W / spec["checkerboard"]["tiles_across"]
    scroll_speed = spec["checkerboard"]["scroll_x_per_frame_ratio"] * W

    # Prepare character assets & audio
    temp_dir = tempfile.mkdtemp(prefix="vibecut_")
    try:
        audio_path = cfg["inputs"]["audio"]
        if args.demo or not audio_path:
            audio_path = os.path.join(temp_dir, "demo_bgm_150bpm.wav")
            print("[audio] Synthesizing built-in 150 BPM demo beat track...", flush=True)
            synthesize_demo_bgm(audio_path, spec)
        elif not os.path.isfile(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        fg_base_h = int(round(strip_h * (1.26 if ratio == "1:1" else 0.92)))
        h_a = int(round(fg_base_h * cfg["layout"]["pose_a_scale"]))
        h_b = int(round(fg_base_h * cfg["layout"]["pose_b_scale"]))
        g_mult = float(cfg["layout"]["ghost_scale"])

        if args.demo and not cfg["inputs"]["pose_a"]:
            from PIL import Image
            raw_a = Image.fromarray(generate_demo_pose("A"), mode="RGBA")
            raw_b = Image.fromarray(generate_demo_pose("B"), mode="RGBA")
            p_a = os.path.join(temp_dir, "demo_a.png")
            p_b = os.path.join(temp_dir, "demo_b.png")
            raw_a.save(p_a)
            raw_b.save(p_b)
            cfg["inputs"]["pose_a"] = p_a
            cfg["inputs"]["pose_b"] = p_b

        pose_a_path = cfg["inputs"]["pose_a"]
        pose_b_path = cfg["inputs"]["pose_b"] or pose_a_path
        if not pose_a_path or not os.path.isfile(pose_a_path):
            raise FileNotFoundError("Missing --pose-a image (or run with --demo).")
        if not os.path.isfile(pose_b_path):
            raise FileNotFoundError(f"Pose B image not found: {pose_b_path}")

        auto_cut = bool(cfg["inputs"]["auto_cutout"])
        tol = int(cfg["inputs"]["cutout_tolerance"])
        mirror_b = bool(cfg["inputs"]["mirror_b"])

        print(f"[assets] Loading Pose A & B (auto_cutout={auto_cut}, ratio={ratio}, theme={theme_name}, pattern={pattern})...", flush=True)
        char_A_fg = load_character_rgba(pose_a_path, h_a, auto_cut, tol, mirror_x=False)
        char_B_fg = load_character_rgba(pose_b_path, h_b, auto_cut, tol, mirror_x=mirror_b)
        char_A_gh = make_ghost_variant(load_character_rgba(pose_a_path, int(round(h_a * g_mult)), auto_cut, tol, mirror_x=False), theme["ghost_tint"])
        char_B_gh = make_ghost_variant(load_character_rgba(pose_b_path, int(round(h_b * g_mult)), auto_cut, tol, mirror_x=mirror_b), theme["ghost_tint"])

        blur_mult = float(cfg["motion"]["blur_strength"]) * (H / 1080.0 if ratio == "1:1" else 1.25)

        def build_blur_cache(img_rgba):
            return {
                0: img_rgba,
                1: vertical_motion_blur_rgba(img_rgba, max(1, int(round(11 * blur_mult)))),
                2: vertical_motion_blur_rgba(img_rgba, max(1, int(round(27 * blur_mult)))),
                3: vertical_motion_blur_rgba(img_rgba, max(1, int(round(57 * blur_mult)))),
                4: vertical_motion_blur_rgba(img_rgba, max(1, int(round(85 * blur_mult)))),
            }

        cache_A_fg = build_blur_cache(char_A_fg)
        cache_B_fg = build_blur_cache(char_B_fg)
        cache_A_gh = build_blur_cache(char_A_gh)
        cache_B_gh = build_blur_cache(char_B_gh)

        slanted_mask = make_slanted_mask(W, H, strip_cfg)
        out_path = os.path.abspath(args.out)
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        ffmpeg_log = os.path.join(temp_dir, "ffmpeg.log")

        cmd = [
            "ffmpeg", "-y", "-loglevel", "warning",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
            "-i", "-",
            "-i", audio_path,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-crf", str(cfg["output"]["crf"]),
            "-preset", str(cfg["output"]["preset"]), "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart",
            out_path,
        ]
        log_fp = open(ffmpeg_log, "wb")
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=log_fp)

        section_starts = {s["start"] for s in spec["sections"]}
        beat_hits = spec["beat_hits"]
        outro_cfg = spec["outro"]
        ghost_op = float(cfg["layout"]["ghost_opacity"])
        star_spd_a = float(cfg["motion"]["star_speed_a_deg"])
        star_spd_b = float(cfg["motion"]["star_speed_b_deg"])
        qa_targets = {47, 85, 99, 105, 180, 186, 457, 461}
        qa_captured = {}

        def get_sec(fno):
            for s in spec["sections"]:
                if s["start"] <= fno <= s["end"]:
                    return s
            return None

        def get_beat(fno):
            last_h = None
            for h in beat_hits:
                if h <= fno:
                    last_h = h
                else:
                    break
            if last_h is None:
                return 99, False
            return fno - last_h, (last_h in section_starts)

        print(f"[render] Rendering {total_frames} frames ({W}x{H} @ {fps}fps)...", flush=True)
        for f in range(total_frames):
            if f <= spec["intro_frames"]["end"] and cfg["motion"]["enable_intro"]:
                frame = render_intro_frame(f, W, H, spec, theme)

            elif f <= spec["glitch_transition"]["end"] and cfg["motion"]["enable_glitch"]:
                frame = render_glitch_frame(f, W, H, pattern, tile_px, theme)

            elif f >= outro_cfg["char_exit_frame"] and cfg["motion"]["enable_outro"]:
                scroll_x = (f - 90) * scroll_speed
                bg = render_bg_pattern(W, H, pattern, tile_px, scroll_x, 1.0, theme["primary_rgb"], theme["secondary_rgb"])
                prog = (f - outro_cfg["char_exit_frame"]) / max(1.0, float(outro_cfg["end"] - outro_cfg["char_exit_frame"]))
                hmask = make_pixel_hearts_mask(W, H, 0.25 + 0.75 * prog)
                frame = np.where(hmask[:, :, None], bg, 0).astype(np.uint8)

            else:
                sec = get_sec(f) or spec["sections"][0]
                pose = sec["pose"]
                dt, is_entry = get_beat(f)

                if dt == 0:
                    blur_lvl = 4 if is_entry else 3
                    dy_px = int(round((0.080 if is_entry else 0.044) * strip_h))
                    bg_zoom = 1.032 if is_entry else 1.018
                elif dt == 1:
                    blur_lvl = 3 if is_entry else 2
                    dy_px = int(round((0.036 if is_entry else 0.018) * strip_h))
                    bg_zoom = 1.014 if is_entry else 1.008
                elif dt == 2:
                    blur_lvl = 2 if is_entry else 1
                    dy_px = int(round(-0.008 * strip_h))
                    bg_zoom = 1.003
                else:
                    blur_lvl = 0
                    dy_px = int(round(math.sin((dt - 2) * 0.55) * 3.5))
                    bg_zoom = 1.0

                scroll_x = (f - 90) * scroll_speed
                frame = render_bg_pattern(W, H, pattern, tile_px, scroll_x, bg_zoom, theme["primary_rgb"], theme["secondary_rgb"])

                if cfg["motion"]["enable_outro"] and f >= outro_cfg["bg_erode_start"]:
                    erode_p = (f - outro_cfg["bg_erode_start"] + 1) / 4.0
                    hmask = make_pixel_hearts_mask(W, H, erode_p * 0.35)
                    frame = np.where(hmask[:, :, None], frame, (frame * max(0.0, 0.55 - erode_p * 0.7)).astype(np.uint8))

                # Anchor cleanly relative to tilted strip so both 1:1 and 9:16 look art-directed
                y_top_a = (strip_cfg["y_top_left_ratio"] + strip_cfg["slope"] * 0.64) * H
                y_top_b = (strip_cfg["y_top_left_ratio"] + strip_cfg["slope"] * 0.35) * H
                y_mid_l = (strip_cfg["y_top_left_ratio"] + strip_cfg["slope"] * 0.22) * H + strip_h * 0.44
                y_mid_r = (strip_cfg["y_top_left_ratio"] + strip_cfg["slope"] * 0.78) * H + strip_h * 0.44

                if pose == "A":
                    gh, fg = cache_A_gh[blur_lvl], cache_A_fg[blur_lvl]
                    gh_cx = int(round(W * 0.51))
                    gh_y0 = int(round(y_top_a - strip_h * 0.16 + dy_px * 0.75))
                    fg_cx = int(round(W * 0.64))
                    fg_y0 = int(round(y_top_a + strip_h * (0.015 if ratio == "1:1" else 0.08) + cfg["layout"]["pose_a_y_offset"] * H + dy_px))
                    star_cx, star_cy = int(round(W * 0.22)), int(round(y_mid_l))
                    star_angle = ((f - sec["start"]) * star_spd_a) % 360.0
                else:
                    gh, fg = cache_B_gh[blur_lvl], cache_B_fg[blur_lvl]
                    gh_cx = int(round(W * 0.49))
                    gh_y0 = int(round(y_top_b - strip_h * 0.16 + dy_px * 0.75))
                    fg_cx = int(round(W * 0.35))
                    fg_y0 = int(round(y_top_b + strip_h * (0.015 if ratio == "1:1" else 0.08) + cfg["layout"]["pose_b_y_offset"] * H + dy_px))
                    star_cx, star_cy = int(round(W * 0.78)), int(round(y_mid_r))
                    star_angle = ((f - sec["start"]) * star_spd_b) % 360.0

                alpha_composite_np(frame, gh, gh_cx - gh.shape[1] // 2, gh_y0, opacity=ghost_op)
                alpha_composite_np(frame, fg, fg_cx - fg.shape[1] // 2, fg_y0, opacity=1.0)

                star_diam = int(round(W * 0.36))
                entry_s = min(1.0, (f - 89) / 3.0) if f < 93 else 1.0
                if not (cfg["motion"]["enable_outro"] and f >= outro_cfg["bg_erode_start"] + 2):
                    star_rgba = make_4point_star_rgba(star_diam, star_angle, scale=entry_s, theme=theme)
                    alpha_composite_np(frame, star_rgba, star_cx - star_rgba.shape[1] // 2, star_cy - star_rgba.shape[0] // 2, opacity=1.0)

                frame = (frame.astype(np.float32) * slanted_mask).astype(np.uint8)

            if args.qa_sheet and f in qa_targets:
                qa_captured[f] = frame.copy()

            proc.stdin.write(frame.tobytes())
            if f in (117, 234, 351, total_frames - 1):
                pct = int(round((f + 1) * 100.0 / total_frames))
                print(f"[render] {pct}% ({f + 1}/{total_frames})", flush=True)

        proc.stdin.close()
        ret = proc.wait()
        log_fp.close()
        if ret != 0:
            with open(ffmpeg_log, "r", encoding="utf-8", errors="replace") as lf:
                raise RuntimeError(f"FFmpeg failed (code {ret}):\n{lf.read()[-1200:]}")

        print(f"[done] Output video -> {out_path}", flush=True)

        if args.qa_sheet:
            save_qa_sheet(qa_captured, args.qa_sheet, W, H)

        if args.compare_with:
            if not os.path.isfile(args.compare_with):
                raise FileNotFoundError(f"Compare video not found: {args.compare_with}")
            cmp_out = os.path.splitext(out_path)[0] + "_compare.mp4"
            cmp_cmd = [
                "ffmpeg", "-y", "-loglevel", "warning",
                "-i", args.compare_with, "-i", out_path,
                "-filter_complex", "[0:v]scale=616:616:force_original_aspect_ratio=decrease,pad=616:616:(ow-iw)/2:(oh-ih)/2[l];[1:v]scale=616:616:force_original_aspect_ratio=decrease,pad=616:616:(ow-iw)/2:(oh-ih)/2[r];[l][r]hstack=inputs=2[v]",
                "-map", "[v]", "-map", "1:a:0",
                "-c:v", "libx264", "-crf", "17", "-preset", "fast", "-pix_fmt", "yuv420p",
                "-c:a", "copy", "-movflags", "+faststart",
                cmp_out,
            ]
            res = subprocess.run(cmp_cmd, capture_output=True, text=True)
            if res.returncode != 0:
                raise RuntimeError(f"Compare build failed: {res.stderr[-800:]}")
            print(f"[done] Side-by-side comparison -> {cmp_out}", flush=True)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def parse_args():
    p = argparse.ArgumentParser(description="VibeCut-Skills :: checkerboard-beat-sync 150 BPM renderer")
    p.add_argument("--check-env", action="store_true", help="Verify Python, Pillow, NumPy, and FFmpeg availability")
    p.add_argument("--demo", action="store_true", help="Run zero-asset demo (synthesizes demo poses + 150 BPM audio)")
    p.add_argument("--config", type=str, default=None, help="Path to custom config JSON")
    p.add_argument("--pose-a", type=str, default=None, help="Pose A image path (shown on RIGHT)")
    p.add_argument("--pose-b", type=str, default=None, help="Pose B image path (shown on LEFT)")
    p.add_argument("--audio", type=str, default=None, help="Audio file path (.wav/.mp3/.m4a/.mp4)")
    p.add_argument("--theme", type=str, choices=list(THEME_PRESETS.keys()), default=None, help="Color theme preset")
    p.add_argument("--pattern", type=str, choices=["checkerboard", "stripes", "dots"], default=None, help="Background texture pattern")
    p.add_argument("--ratio", type=str, choices=["1:1", "9:16"], default=None, help="Output aspect ratio")
    p.add_argument("--auto-cutout", dest="auto_cutout", action="store_true", default=None, help="Enable auto solid-background cutout")
    p.add_argument("--no-auto-cutout", dest="auto_cutout", action="store_false", help="Disable auto solid-background cutout")
    p.add_argument("--mirror-b", action="store_true", help="Horizontally flip Pose B (handy when reusing 1 image)")
    p.add_argument("--out", type=str, default=os.path.join(SKILL_DIR, "output", "beat_sync.mp4"), help="Output MP4 path")
    p.add_argument("--qa-sheet", type=str, default=None, help="Optional path to save an 8-frame QA inspection PNG")
    p.add_argument("--compare-with", type=str, default=None, help="Optional reference video for side-by-side comparison MP4")
    return p.parse_args()


if __name__ == "__main__":
    cli = parse_args()
    if cli.check_env:
        sys.exit(run_env_check())
    render_video(cli)
