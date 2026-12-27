# AI Memory Handoff Capsule — Event Horizon（视界）

- **最后更新设备**：Windows 台式机
- **最后更新时间**：2026-12-27 11:50 (+08:00)
- **当前分支**：`master`
- **私有同步远端**：`http://192.168.50.172:3000/yuhao/event-horizon-blackhole.git`（极空间私有 Gitea，严禁推公网 GitHub）

---

## 1. 项目目标与总路线
打造跨平台（Windows 台式机 + 13" M3 16GB MacBook Air）专属 AI 伴侣「黑洞娘」（代号 **Event Horizon / 视界**）：
- **阶段 1（当前）**：零依赖 WebGL2 真 3D 克尔黑洞本体沙盘（已重构为模块化 3 子项目）
- **阶段 2（可并行启动）**：黑洞娘概念定妆与三视图（默认走用户云端网页接口 / Google Flow Nano Banana 3）
- **阶段 3**：Blender 3 转 2 轻量化模型（评估 `baitouwuya/any-hair` + `meshmuse`）→ `GLB/VRM`
- **阶段 4**：Tauri v2 原生透明桌宠（拖入回收站、桌面引力折射、语音视觉、RSI 记忆）

---

## 2. 已锁定的核心架构与双签宪法（详见 `docs/` SSOT）
1. **唯一真相源**：`docs/00`–`docs/05`（已经**科学顾问**与**黑洞美学总监**双签审定）。
2. **四角色治理**：项目 Leader（主 Agent）+ `science-advisor`（物理造假否决权）+ `bh-art-director`（美学减法权与 8 闸门冷眼审图）+ `char-art-director`（阶段 2/3 角色总监）。
3. **物理底线（`docs/01`）**：
   - 统一自然单位 $G=c=M=1$（`r_cam=64M`，`r_esc=84M`，`a=0.985` 默认，范围 `0..0.998`，`MAX_STEPS=96`，强制 `highp`）；
   - 锁定 **K1-Mino**（Mino 时间二阶 Boyer–Lindquist 速度-Verlet + ZAMO 前向光子初始化 + 1 行解析 `atan` 过极点修正），确保 M3 Air 60+ FPS；
   - **永久禁令**：禁止 2D 屏幕假日食圆环、禁止零厚度 `s=0` 平面吸积盘与 2D 贴纸星尘。
4. **美学底线（`docs/02`）**：
   - Zone A/B 严格禁金、禁绿（HSV `H ∈ [40°, 165°]` 零容忍）；纯月光银白 + 薄透明冰青/月紫火彩 + 深蓝暗纹星云；
   - 黄金三区尺度：Zone A `≤14.5M`、Zone B `14.5–23.5M`（`≥90%` 纯净虚空，3D 冰晶星尘与 Token 合一，待机 16–32 颗，砍掉常驻 V6 雾气）、Zone C 中心 `24.8M`（去毒绿珍珠冰虹，静息 `Y ≤ 0.38`）；
   - 8 项硬性验收闸门（含 `200×200px` 桌宠实拍、三档底色 `#04060B/#2A2E38/#DCE2EC` Alpha 校验、`+70°` 极点、`2.0s` 动态对比）。
5. **外部工具裁定**：按「勿增实体」暂不安装 `gemini-local-master-hub` / `geminidock`。

---

## 3. 已完成项
- 历史演进基线完整只读归档：`index.html`（V8.9）、`index_v9_flow.html`、`index_v10_inkriver.html`、`index_v11_synthesis.html`、`index_v12_bhpf1.html`（至 V12-4）、`compare.html` 与 `archive/` 里程碑图。
- 6 份 `docs/` SSOT 文档完成双顾问审计合入。
- `stage1_blackhole_sandbox/modular/` 模块化总控台、共享契约（`contract.js`/`gl_utils.js`/`glsl_common.js`）及 `subA_kerr_horizon/`、`subB_volumetric_disk/`、`subC_outer_dataviz/` 三个独立实验室搭建完毕并全部实测 HTTP 200、0 报错（144/72/144 FPS）。

---

## 4. 下一步并行待办（建议各开干净新对话）
- **[可立刻并行 1] 子项目 A（`modular/subA_kerr_horizon/`）**：实现完整 K1-Mino 真 3D 克尔光线积分核，并通过科学顾问 5 项物理检验。
- **[可立刻并行 2] 子项目 C（`modular/subC_outer_dataviz/`）**：完善 Zone B 合一 3D 冰晶/Token 与 Zone C 珍珠冰虹；等待用户提供“外围不同流速引力透镜”拆解图。
- **[可立刻并行 3] 阶段 2 角色设计**：由角色美学总监审阅 `wifu/` 与根目录 `nikke` 参考图，使用用户默认云端网页接口 / Google Flow（Nano Banana 3）推进黑洞娘造型与服饰定妆。
- **[严格串行，等子项目 A 验收后启动] 子项目 B（`modular/subB_volumetric_disk/`）**：基于已通过验证的 K1-Mino 核实现真 3D 体积吸积盘（避免返工），最终装配 `modular/index.html`。
