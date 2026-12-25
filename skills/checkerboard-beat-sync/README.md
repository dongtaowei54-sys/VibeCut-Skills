# `checkerboard-beat-sync` — 150 BPM 爆款棋盘格卡点剪辑 Skill

> 1:1 逐帧复刻抖音爆火的红黑棋盘格卡点动效，支持一键换图、自动去纯色底、4 套换肤主题、3 种背景纹理与 `1:1` / `9:16` 抖音竖屏输出。

![checkerboard-beat-sync preview](../../docs/preview_checkerboard_beat_sync.png)

## 包含的 5 层完整动效
1. **前奏蓄力（0.00s–2.70s）**：黑底 + 底部渐变随节拍高频闪烁，含 `f44–f51` 能量上涌。
2. **像素故障转场（2.73s–2.97s）**：像素块侵蚀爆发 + RGB 故障条 + 全屏棋盘格闪现。
3. **斜切遮罩 + 动态背景（3.00s–15.27s）**：左高右低 `6.55°` 宽银幕斜切黑边，支持**棋盘格 / 斜条纹 / 波普波点**匀速平移与踩拍呼吸微缩。
4. **主体 + 暖色重影 + 连续旋转四芒星**：踩死 150 BPM 全 32 个重拍，触发**真实 1D 纵向动态模糊**与弹性回弹；A/B 段镜像硬切；对侧细白边四芒星持续匀速旋转（A 段顺时针，B 段逆时针）。
5. **像素爱心消散收尾（15.20s–15.63s）**：背景先向纯黑侵蚀，随后主体隐去，棋盘格纹理像素爱心消散收尾。

---

## 快速使用

### 1. 环境检查（首次运行）
```bash
pip install pillow numpy
python scripts/render.py --check-env
```

### 2. 零素材 10 秒跑通 Demo
```bash
python scripts/render.py --demo --out output/demo.mp4 --qa-sheet output/demo_qa.png
```

### 3. 用自己的图片与音频渲染
```bash
# 经典红黑 1:1 原版复刻
python scripts/render.py \
  --pose-a assets/pose_a.png \
  --pose-b assets/pose_b.png \
  --audio assets/bgm.mp3 \
  --theme classic-red \
  --ratio 1:1 \
  --out output/classic_red.mp4 \
  --qa-sheet output/classic_red_qa.png

# 一键换肤：赛博蓝黑 + 斜条纹 + 9:16 抖音竖屏
python scripts/render.py \
  --pose-a assets/pose_a.png \
  --pose-b assets/pose_b.png \
  --audio assets/bgm.mp3 \
  --theme cyber-blue \
  --pattern stripes \
  --ratio 9:16 \
  --out output/cyber_9x16.mp4 \
  --qa-sheet output/cyber_9x16_qa.png
```

---

## 可调参数速查（命令行或 `config.json`）

- `--theme`：`classic-red`（红黑） | `cyber-blue`（赛博蓝黑） | `toxic-green`（荧光绿黑） | `gold-noir`（黑金）
- `--pattern`：`checkerboard`（棋盘格） | `stripes`（斜条纹） | `dots`（波普波点）
- `--ratio`：`1:1`（1080×1080） | `9:16`（1080×1920 抖音竖屏）
- `--auto-cutout` / `--no-auto-cutout`：默认开启，遇到纯白/纯色底图自动洪泛去底抠图（不会误抠白衣服内部）
- `--mirror-b`：只有 1 张图时可左右镜像复用为 B 段姿势
- `--config <custom.json>`：传入自定义配置文件（支持微调人物缩放、上下偏移、自定义 RGB、重影透明度、四芒星转速、动态模糊强度）
- `--qa-sheet <qa.png>`：自动输出 8 宫格关键帧验收图
