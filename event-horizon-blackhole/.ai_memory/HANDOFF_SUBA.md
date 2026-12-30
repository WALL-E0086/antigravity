# 无损交接单 · 黑昼-子项目A（克尔事件视界与时空透镜核）

- **最后更新时间**：2026-12-30 18:08 (+08:00)
- **原超时旧对话（已弃用）**：`e4499cd6-a6bd-445a-8b53-535e89cb6037`
- **当前进度**：**✅ 100% 完成并已双顾问终签封版（`fd0beb1` + `99ace11`），子项目 B 已正式解锁**
- **本地预览服务**：`http://127.0.0.1:8765/modular/subA_kerr_horizon/lab.html`

---

## 1. 已提交封版成果
- **`stage1_blackhole_sandbox/modular/subA_kerr_horizon/kerr_metric.glsl.js`**（已提交 `fd0beb1`）：
  - 完整实现无刚性 `u = 1/r` **K1-Mino** 二阶 Boyer–Lindquist 速度-Verlet + ZAMO 前向光子初始化 + 精确解析过极点修正 + 自适应视界安全壳，并暴露可复用给子项目 B 的 `KerrRay` / `kerrInitRay` / `kerrStepRay` / `kerrExitDir` / `kerrDopplerG`。
- **`stage1_blackhole_sandbox/modular/subA_kerr_horizon/lab.html`**（已提交 `99ace11`）：
  - 完整实现 3 通道点星管线（2,400 颗 Fibonacci 球独立实例化 Billboard 点星、6,000 主/次/顺行绕行像 + K1-Mino 阻尼 LM + 各向同性 Moffat PSF + HDR ACES 色调映射），完成左侧 D 壁绕行像修复、`200px` 桌宠态去结块缩晕与全屏星点锐化。

---

## 2. 终审验收记录（2026-12-30）
1. **5 项物理量化闸门（浏览器 GPU 读回全 PASS，0 控制台/WebGL 报错）**：
   - 史瓦西退化（`a=0, 0°`）：`-5.130M / +5.130M`（相对渐近误差 `1.27%`，椭圆度 `0.00%`）
   - 极端克尔 D 形与手性（`0°`）：`a=0.985` `-2.292M / +6.927M`（`3.02:1`）；`a=0.998` `-2.109M / +6.927M`（`3.28:1`，左壁直度 `0.23M`）
   - 极轴 `x=0` 零接缝（`a=0.985`）：`exitDir` 二阶跳变 `0°:0.0118 | 14°:0.0118 | 40°:0.0111 | 70°:0.0111`
   - 俯仰角 D 形退化（`a=0.998`）：`0°:3.28 → +14°:3.18 → +40°:2.43 → +70°:1.42 → +85°:1.09`
   - 零 `NaN` 与算力预算：`NaN=0`，全屏 `28M` 均值步数 `16.5`（预算 `≤ 44`，M3 Air 估算 `< 1.0 ms/帧`）
2. **双顾问终签（4 张 `medium` 复审图：`0° / +14° / +40° / 200px`）**：
   - **科学顾问**：`[APPROVED WITH MINOR NOTES]`（`docs/01` 第 25 行 `a=0.985` 的 `r_ISCO` 锚点可顺手从 `1.545M` 勘正为精确值 `1.541M`）。
   - **黑洞美学总监**：`[APPROVED WITH MINOR NOTES]`（`200px` 眯眼测试优秀、零金/绿越界、左侧 D 壁暗死区已清零）。

## 3. 面向子项目 B 的接入备忘
1. 拼接 Shader 时须保证 `${GLSL_COMMON}` 在 `${KERR_METRIC_GLSL}` 之前；体积步进循环中用 `if (mid.dlam > 0.0)` 守卫辐射累加，跳过末步越界视界。
2. 子项目 B **仅复用 `kerr_metric.glsl.js`**，切勿直接叠加 Sub-A 点星实验室的 6,000 实例 LM Pass；若主装配保留背景星，需乘以吸积盘透射率 `T`、克制密度并将最亮档 `alphaM` 压至 `~3.8–4.2px`，同时重新执行中灰/浅砂底 Premultiplied Alpha 闸门 7 抽检。
