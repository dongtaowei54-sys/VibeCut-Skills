# VibeCut-Skills

> **AI Agent Skills for Viral Video Editing.**  
> 装进 AI 就能一键复刻爆款炫酷剪辑的开源技能库——支持一句话换素材、换配色、换背景纹理、切抖音竖屏，零剪辑软件手工打关键帧。

![VibeCut-Skills Checkerboard Beat-Sync Preview](docs/preview_checkerboard_beat_sync.png)

兼容任意支持 Skill / 本地执行的 AI 客户端：**豆包工作（Doubao Work）**、**Claude Code**、**Antigravity**、**Cursor**、**OpenClaw** 等。

---

## 为什么做 VibeCut-Skills？

- **不靠视频模型“抽卡”**：卡点、动态模糊、故障转场、斜切遮罩全部由确定性代码逐帧渲染，30fps 毫秒级锁拍，人物五官与画风 100% 不变形。
- **不锁死模板**：比起剪映固定模板，每个 Skill 都把配色、背景纹理、画幅、转速、模糊强度全部参数化——对 AI 说一句“换成赛博蓝黑、输出 9:16 竖屏”即可秒出新风格。
- **每个 Skill 100% 自包含**：任意进入 `skills/<skill-name>/`，单独拷走或打压缩包导入豆包工作即可独立运行，无跨目录代码依赖。
- **AI 拿到即会用**：仓库内置 `AGENTS.md` 总路由 + 每个 Skill 的标准 `SKILL.md` + `--check-env` 环境自检 + `--qa-sheet` 关键帧自动抽帧验收。

---

## 技能目录（Skills Catalog）

| # | Skill 名称 | 效果说明 | 支持定制项 | 路径 |
| :--- | :--- | :--- | :--- | :--- |
| 01 | **`checkerboard-beat-sync`** | 150 BPM 红黑棋盘格卡点复刻（前奏频闪 + 像素故障转场 + 6.55° 斜切黑边 + 纵向动态模糊重拍 + 半透明重影 + 连续旋转四芒星 + 像素爱心消散收尾） | 换双图（自动去纯色底）、换音频、4 套一键换肤主题、3 种背景纹理（棋盘格/斜条纹/波普波点）、`1:1` / `9:16` 画幅 | [`skills/checkerboard-beat-sync/`](skills/checkerboard-beat-sync/) |

*(持续更新更多爆款炫酷剪辑 Skill……)*

---

## 3 步快速上手

### 方式一：给 AI 客户端直接用（推荐：豆包工作 / Claude Code / Antigravity / Cursor）

1. 下载本仓库，或只下载 `skills/` 下你想要的单个技能文件夹（例如 `skills/checkerboard-beat-sync/`）。
2. 在 **豆包工作**「工作」模式下点击底部 **技能 / 本地电脑** 导入该文件夹（或在 Cursor / Claude Code / Antigravity 中直接打开该目录）。
3. 把你的素材（例如两张人物/宠物图 + 音频）丢给 AI，直接说：
   > “用 `checkerboard-beat-sync` 技能帮我做一条卡点视频，图 A 用 `a.png`，图 B 用 `b.png`，换成 `cyber-blue` 赛博蓝黑配色，输出 `9:16` 抖音竖屏。”

AI 会自动读取 `AGENTS.md` 与对应 `SKILL.md`，完成环境检查、自动去纯色底抠图、渲染成片和关键帧验收。

### 方式二：命令行直接跑通 Demo（零素材 10 秒体验）

需要本地已安装 `Python 3.9+` 与 `FFmpeg`，首次使用先安装两个轻量依赖：

```bash
pip install pillow numpy
```

然后直接跑 01 号技能的零素材演示模式（会自动生成示例图与 150 BPM 合成鼓点音轨）：

```bash
cd skills/checkerboard-beat-sync
python scripts/render.py --check-env
python scripts/render.py --demo --out demo_output.mp4 --qa-sheet demo_qa.png
```

---

## 环境依赖

全仓库坚持**零重型依赖原则**（不依赖几百 MB 的 PyTorch/OpenCV/rembg，普通电脑 CPU 即可稳定运行）：

- **Python**: `>= 3.9`
- **Python 包**: `pillow`, `numpy`
- **系统工具**: `ffmpeg`（需在系统 `PATH` 中）

---

## 版权与使用说明

- 本仓库代码与技能规范采用 [MIT License](LICENSE) 开源，可自由二次创作与修改。
- 公开仓库**不包含受版权保护的抖音原声音频或第三方肖像素材**；请自行准备合法授权的配乐与图片素材。内置 `--demo` 仅使用脚本现场生成的纯合成节拍音频与几何示例图形。
