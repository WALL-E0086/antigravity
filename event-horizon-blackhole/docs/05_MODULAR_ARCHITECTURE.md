# 05 · 模块化架构与三子项目拆解契约

> **维护者**：项目 Leader｜**审计状态**：`[APPROVED — 科学顾问与黑洞美学总监双签校准]`  
> **设计原则**：一个主项目统一宪法与坐标系，下辖 **3 个物理/职责完全解耦的子项目**；零构建依赖（原生 ES Modules + 原生 WebGL2），在 `http://127.0.0.1:8765/modular/` 下既可单独打开每个子项目独立调优，也可一键进入主装配版联调。

---

## 1. 目录结构（主项目 + 3 子项目）

```text
AIagentsurface-the blackhole/
├── docs/                                # ★ 唯一真相源（SSOT 知识库，双签锁定）
│   ├── 00_INDEX_AND_GOVERNANCE.md
│   ├── 01_ASTROPHYSICS_SPEC.md
│   ├── 02_BLACKHOLE_AESTHETIC_SPEC.md
│   ├── 03_CHARACTER_AESTHETIC_SPEC.md
│   ├── 04_FAILURE_LESSONS_RSI.md
│   └── 05_MODULAR_ARCHITECTURE.md
└── stage1_blackhole_sandbox/
    ├── index.html                       # [只读归档] V8.9 标准基线 A
    ├── index_v9_flow.html               # [只读归档] V9 B 版
    ├── index_v10_inkriver.html          # [只读归档] V10 水墨长河
    ├── index_v11_synthesis.html         # [只读归档] V11 融合版
    ├── index_v12_bhpf1.html             # [只读归档] V12-1~V12-4 实验线
    ├── compare.html                     # [只读归档] V1-V11 进化对比页（阶段 1 封版后补入模块化终版）
    └── modular/                         # ★ 全新模块化主工程（原生 ES Modules，零 npm 构建）
        ├── index.html                   # 主项目门户与总装配台（一键进 A / B / C 实验室 + 契约总览）
        ├── shared/
        │   ├── contract.js              # 唯一常量与状态契约（M=1、a=0.985、r_cam=64M、三区半径、3档底色、200px）
        │   ├── gl_utils.js              # 零依赖 WebGL2 工具（highp 强制、FPS 监控、相机控制、3档底色与 200px 切换）
        │   └── glsl_common.js           # 共享 GLSL 安全库（sq/安全pow/精确ISCO/整数谐波3D噪声/celestialOpal/pearlOpal）
        ├── subA_kerr_horizon/           # ★ 子项目 A：真 3D 克尔事件视界与时空透镜核（K1-Mino）
        │   ├── kerr_metric.glsl.js      # K1-Mino 二阶 Boyer-Lindquist 速度-Verlet + ZAMO 初始化 + 解析过极点
        │   └── lab.html                 # 独立实验室（自旋 a 0..0.998 滑块、棋盘/星场/3档底色/200px、纯测度规）
        ├── subB_volumetric_disk/        # ★ 子项目 B：真 3D 体积吸积盘材质与流场
        │   ├── disk_volume.glsl.js      # 3D 体积辐射传输 + 银白大笔触烈焰撕裂 + 暗纹星云（零2D贴纸、零金、零绿）
        │   └── lab.html                 # 独立实验室（复用 subA 克尔核，专调 3D 体积厚度/明暗金字塔/0°体量）
        └── subC_outer_dataviz/          # ★ 子项目 C：外围信息艺术可视化与交互层
            ├── outer_viz.glsl.js        # Zone B 3D 冰晶星尘(Token合一)、Zone C 12刻珍珠冰虹、喷流与隐没归渊
            └── lab.html                 # 独立实验室（专调 >=90% 留白比例、进度/Token 交互与 200px 耐看度）
```

---

## 2. 跨子项目统一接口契约（双签锁死，严禁私改）

所有子项目共用 `modular/shared/contract.js` 与 `modular/shared/glsl_common.js`：

1. **单位制与相机参数**：
   - 质量自然单位 **$M = 1$**（$r_s = 2M$，$b_{\text{crit}}(0) = 3\sqrt{3}M \approx 5.19615M$）。
   - **默认自旋 `a = 0.985`**（实时滑块 `0.000 .. 0.998`）；精确 $r_+(a) = 1 + \sqrt{1-a^2}$ 与 Bardeen–Press–Teukolsky 精确 $r_{\text{ISCO}}(a)$。
   - **相机距离 `r_cam = 64.0 M`**，**逃逸半径 `r_esc = 84.0 M`**，俯仰角 `uElev` 严格钳位 `[-85°, +85°]`。
   - `uCenter` 始终对齐坐标原点（外圈 12 刻与吸积盘外缘同心），让克尔 D 形阴影自然微偏右侧（真实物理）。
   - `MAX_STEPS = 96`，片元着色器强制 `precision highp float;`。
2. **手性与流向约定**：
   - 右手系 `(e1, e2, n)`：前景物质**自左向右**顺行流动 → **左侧为顺行逼近亮侧 & D 形压平侧**，右侧为退去暗侧。
   - K1-Mino 沿反向 Mino 时间积分，ZAMO 初始化保证左屏 $L_z > 0$。
3. **黄金负空间三区径向尺度（画布可视半径 `R_max ≈ 28M`）**：
   - **Zone A（黑洞 + 3D 体积吸积盘）**：阴影可视直径占整窗 `~18%–22%`；银白主焰 `[r_ISCO, 7.5M]`；暗纹星云 `[7.5M, 13.5M]`，**`14.5M` 前彻底衰减归零**。
   - **Zone B（纯净透明呼吸护城河）**：**`[14.5M, 23.5M]`**（占总半径 `~32%`，`>= 90%` 净空；3D 冰晶星尘与 Token 载体合一，待机 `16–32` 颗，无常驻雾气）。
   - **Zone C（外圈 12 刻珍珠冰虹）**：中心 `r ≈ 24.8M`，向内不侵入 `23.5M`，向外在 `27.5M` 前羽化归零。
4. **验收测试标配（每个 `lab.html` 必须内置）**：
   - 3 档底色一键切换（深空黑 `#04060B` / 中性桌面灰 `#2A2E38` / 浅色磨砂 `#DCE2EC`）；
   - **`200×200 CSS px` 桌宠真实缩略预览框**一键开关；
   - 一键快速跳角按钮（`+14°` / `+23°` / `+40°` / `0°` / `-15°` / `+70°`）与实时 FPS/报错 HUD。

---

## 3. 推进顺序与“新对话一键启动指令”

推荐按 **A → B → C → 主装配联调** 的顺序，**每个子项目开一个干净的新对话**，省 Token、响应快、零上下文污染：

### 启动【子项目 A：真 3D 克尔事件视界与时空透镜核（K1-Mino）】的新对话开场白
> 请先阅读 `docs/00_INDEX_AND_GOVERNANCE.md`、`docs/01_ASTROPHYSICS_SPEC.md`、`docs/04_FAILURE_LESSONS_RSI.md` 和 `docs/05_MODULAR_ARCHITECTURE.md`。  
> 本次只推进 **子项目 A（`stage1_blackhole_sandbox/modular/subA_kerr_horizon/`）**：严格按已批准的 **K1-Mino（Mino 时间二阶 Boyer–Lindquist 速度-Verlet + ZAMO 初始化 + 解析过极点修正 + `r_cam=64M`）** 实现 `kerr_metric.glsl.js` 与 `lab.html`，并通过科学顾问的 5 项量化物理检验（史瓦西 `±5.196M` 退化、`a=0.985/0.998` 左侧 D 形与非对称比、棋盘极轴零接缝、俯仰角 D 形退化、零 NaN 与帧率红线）以及黑洞美学总监的审图签字。

### 启动【子项目 B：真 3D 体积吸积盘材质与流场】的新对话开场白
> 请先阅读 `docs/00_INDEX_AND_GOVERNANCE.md`、`docs/01_ASTROPHYSICS_SPEC.md`、`docs/02_BLACKHOLE_AESTHETIC_SPEC.md` 和 `docs/04_FAILURE_LESSONS_RSI.md`。  
> 本次只推进 **子项目 B（`stage1_blackhole_sandbox/modular/subB_volumetric_disk/`）**：复用已验收的子项目 A K1-Mino 光线核，按《黑洞美学宪法》实现**真 3D 体积辐射传输吸积盘**（大笔触银白烈焰撕裂 + 深蓝暗纹星云分界，绝对零金色、零绿色、零 2D 平面贴点，Premultiplied Alpha 物理合成），并在 `+14°/+23°/+40°/0°/-15°/+70°`、`200px` 缩略态与三档底色下通过科学顾问与黑洞美学总监的 8 项硬闸门验收。

### 启动【子项目 C：外围信息艺术可视化与主装配】的新对话开场白
> 请先阅读 `docs/00_INDEX_AND_GOVERNANCE.md`、`docs/02_BLACKHOLE_AESTHETIC_SPEC.md` 和 `docs/05_MODULAR_ARCHITECTURE.md`。  
> 本次推进 **子项目 C（`stage1_blackhole_sandbox/modular/subC_outer_dataviz/`）与主装配集成**：实现 Zone B 合一的 3D 冰晶星尘/Token 极简表达（`>=90%` 净空，待机 16–32 颗）、外围不同流速引力透镜（按用户拆解图）、Zone C 去毒绿珍珠冰虹 12 刻进度弧、外撇 `)(` 飞白喷流与「隐没归渊」，最终装配进 `modular/index.html` 并更新 `compare.html`。
