# AGENTS.md — AI Agent Operating Manual for VibeCut-Skills

You are operating inside **VibeCut-Skills**, a collection of self-contained, deterministic video-editing Agent Skills.

## Core Rules (Read First)

1. **Always route to a specific Skill**: Look up the user's requested visual effect in the table below, then read that skill's `skills/<skill-name>/SKILL.md` in full before taking any action.
2. **Never edit renderer source code for routine styling**: Every skill exposes all visual customization (images, audio, themes, background patterns, aspect ratio, motion intensity) through CLI arguments and `config.json`. Only touch `scripts/render.py` if the user explicitly asks to invent a brand-new visual effect not covered by parameters.
3. **Always run `--check-env` first**: Before rendering, run the skill's environment check command. If `pillow`, `numpy`, or `ffmpeg` is missing, install Python packages via `pip install pillow numpy` (or inform the user clearly if `ffmpeg` is missing).
4. **Never slap un-cut white-box images onto the video**: Follow the skill's matting workflow. Transparent PNGs work directly; solid white/uniform-color backgrounds are auto-removed by `--auto-cutout`; complex real-world backgrounds require cutout preprocessing before rendering.
5. **Always visually inspect `--qa-sheet` before delivering**: Every render script supports `--qa-sheet <path.png>`. Generate it and inspect the keyframes to verify framing, cutout edges, theme colors, and transitions before presenting the final MP4 to the user.

## Available Skills

| Skill Name | Path | Use When |
| :--- | :--- | :--- |
| `checkerboard-beat-sync` | `skills/checkerboard-beat-sync/SKILL.md` | User wants a high-energy 150 BPM meme/anime/portrait beat-sync edit with slanted black cinema bars, scrolling geometric background (checkerboard / stripes / dots), looming translucent ghost echo, vertical directional motion blur on beats, continuously spinning 4-point star, pixel glitch entry, and pixel heart dissolve outro. |

## Standard Execution Pattern

```bash
# 1. Preflight check
python skills/<skill-name>/scripts/render.py --check-env

# 2. Verify zero-asset pipeline if first run (optional)
python skills/<skill-name>/scripts/render.py --demo --out output/demo.mp4 --qa-sheet output/demo_qa.png

# 3. Render with user's assets & requested theme/ratio
python skills/<skill-name>/scripts/render.py \
  --pose-a <path_to_pose_a> \
  --pose-b <path_to_pose_b> \
  --audio <path_to_audio> \
  --theme <theme_preset> \
  --pattern <checkerboard|stripes|dots> \
  --ratio <1:1|9:16> \
  --out <output.mp4> \
  --qa-sheet <qa_sheet.png>
```

## Packaging & Portability Invariant

Each directory under `skills/<skill-name>/` MUST remain **100% self-contained**. Do not add imports or relative file references that escape a skill directory. A user must be able to zip any single `skills/<skill-name>/` folder and drop it into Doubao Work, Claude Code, Cursor, or Antigravity without breaking anything.
