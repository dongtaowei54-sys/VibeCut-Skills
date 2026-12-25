---
name: checkerboard-beat-sync
description: Generate a viral 150 BPM meme / anime / portrait beat-sync video featuring an intro gradient strobe, pixel-glitch transition, slanted black cinema bars, scrolling geometric background (checkerboard / stripes / dots), looming translucent ghost echo, directional vertical motion blur on beats, continuously spinning 4-point star, A/B mirrored hard cuts, and pixel-heart dissolve outro. Supports 1:1 and 9:16 Douyin vertical formats, 4 color themes, auto solid-background cutout, and zero-asset --demo mode. Use whenever the user asks to recreate the viral checkerboard cat beat-sync edit, replace the subject with their own character/photos, customize background colors/patterns, or generate a 150 BPM meme beat-sync video.
---

# Checkerboard Beat-Sync Video Skill (`checkerboard-beat-sync`)

100% self-contained, deterministic 30fps motion-graphics engine. Do **not** improvise a watered-down slideshow or edit `scripts/render.py` for standard styling changes — drive everything through CLI flags or `config.json`.

## Mandatory 4-Step Execution Workflow

### Step 0: Environment Preflight (Always Run First)
Run inside this skill's directory:

```bash
python scripts/render.py --check-env
```

- Exit code `0`: environment is ready (`Python >= 3.9`, `Pillow`, `NumPy`, `FFmpeg`).
- Exit code `1`: read the JSON output's `missing` and `install_hints` fields. Install Python deps automatically with `pip install pillow numpy` if needed; if `ffmpeg` is missing, inform the user how to install it and stop until available.

### Step 1: Validate & Prepare User Inputs
Collect up to 3 inputs from the user:
1. **Pose A image (`--pose-a`)**: Shown on the **RIGHT** side during A sections (`3.00s–5.97s`, `9.47s–12.07s`). High-energy/expressive close-up works best.
2. **Pose B image (`--pose-b`)**: Shown on the **LEFT** side during B sections (`6.00s–9.43s`, `12.10s–15.27s`). If the user only provides **one** image, pass the same path to `--pose-b` (the engine will automatically mirror it horizontally if `--mirror-b` is set, or reuse it cleanly).
3. **Audio (`--audio`)**: Any `.wav`, `.mp3`, `.m4a`, or `.mp4` audio track (150 BPM matches the default beat grid best). If the user has no audio yet or wants a quick preview, omit `--audio` or pass `--demo` to synthesize a built-in 150 BPM electronic drum track automatically.

**Background Cutout Policy (CRITICAL — Never Output White Boxes)**:
- **Transparent PNG (`RGBA`)**: Used directly with zero loss.
- **Solid white / uniform-color background (`.jpg` / `.png` from Seedream, Midjourney, etc.)**: Enabled by default (`--auto-cutout` is `true` in `config.json`). The script uses **border-connected flood-fill** with soft edge feathering, so white clothing enclosed by dark outlines stays intact while the outer backdrop is cleanly removed.
- **Complex real-world photo background**: Inform the user that border flood-fill only handles solid backgrounds, and either remove the background first (if a cutout tool is available) or ask the user for a clean cutout/solid-backdrop photo.

### Step 2: Map User Preferences to Parameters (Do Not Edit Source Code)
Translate natural-language requests directly into CLI flags or a custom JSON copy of `config.json`:

| User Request | CLI Flag / `config.json` Key | Allowed Values |
| :--- | :--- | :--- |
| 经典红黑原版 | `--theme classic-red` | Default (`#A81618` / `#050505`) |
| 赛博蓝黑 / 电光蓝 | `--theme cyber-blue` | `#0E7CFF` / `#060A14` |
| 荧光绿黑 / 毒液绿 | `--theme toxic-green` | `#1ED760` / `#060B07` |
| 黑金质感 | `--theme gold-noir` | `#D4A017` / `#080706` |
| 自定义配色 | Edit `theme.primary_rgb`, `theme.secondary_rgb`, `theme.star_fill_rgb` in `config.json` | `[R, G, B]` 0–255 |
| 背景换纹理 | `--pattern` | `checkerboard` (棋盘格), `stripes` (斜条纹), `dots` (波普波点) |
| 画幅切换 | `--ratio` | `1:1` (`1080x1080`), `9:16` (`1080x1920` 抖音竖屏) |
| 单图自动镜像 | `--mirror-b` | Flag (flips Pose B horizontally) |
| 对比分屏版 | `--compare-with <orig.mp4>` | Generates a side-by-side comparison MP4 alongside the main render |
| 零素材跑通测试 | `--demo` | Synthesizes demo artwork + 150 BPM beat track |

### Step 3: Render + Mandatory Visual QA
Always pass `--qa-sheet` so you can visually inspect the rendered keyframes before delivering:

```bash
python scripts/render.py \
  --pose-a path/to/pose_a.png \
  --pose-b path/to/pose_b.png \
  --audio path/to/bgm.mp3 \
  --theme classic-red \
  --pattern checkerboard \
  --ratio 1:1 \
  --out output/beat_sync.mp4 \
  --qa-sheet output/beat_sync_qa.png
```

After rendering finishes:
1. Open `output/beat_sync_qa.png` (2×4 grid showing: intro surge, glitch transition, A beat-hit vertical blur, A crisp pose, B cut-hit blur, B crisp pose, outro background erosion, pixel-heart dissolve).
2. Verify:
   - No un-removed white/gray rectangular box around the subject;
   - Subject's head and main gesture sit cleanly inside the slanted black bars (if slightly too high/low, adjust `layout.pose_a_y_offset` or `layout.pose_b_y_offset` in `config.json` and re-render);
   - 4-point star rotates continuously (CW in A, CCW in B) and never obscures the subject's face;
   - Theme colors and background pattern match the user's request.
3. Deliver the final MP4 path and summarize what parameters were used so the user knows they can ask to tweak colors, pattern, ratio, or framing anytime.
