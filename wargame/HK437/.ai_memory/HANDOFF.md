# HK437 3D打印复刻项目 — 跨设备交接记忆（HANDOFF）

- **最后更新**：2026-12-19 22:20 (+08:00)
- **当前基线文件**：`Rifle1219.blend`（102 对象，1:1 米制，工程数据统一报 mm）
- **私有远端**：`http://192.168.50.172:3000/yuhao/HK437.git`（仅推家庭极空间 NAS 私有 Gitea，严禁推公网）

> **新对话极速启动**：所有已验证坐标、工艺规范、避坑账本与 Blender 复用工具均已沉淀为仓库级知识库，**无需再保留长对话上下文**！新对话直接激活 `.agents/skills/hk437-cad/SKILL.md` 并读取 `knowledge/hk437_facts.json` 即可秒接进度。

---

## 1. 仓库内“四层轻量知识库”结构（2026-12-19 新建）

| 层级 | 路径 | 作用 |
| :--- | :--- | :--- |
| 规则层（常驻极简） | `AGENTS.md` | 外观优先、主动纠错、默认全打印、禁渲染、单部件聚焦、`.blend+.3mf` 交付 |
| 技能层（按需加载） | `.agents/skills/hk437-cad/SKILL.md` | 渐进式工程工作流 + `references/blender-fdm-rules.md` + `references/real-steel-and-lessons.md`（含已否决方案账本） |
| 事实层（机器可读） | `knowledge/hk437_facts.json` | `Rifle1219.blend` 实测轴线、零件身份（区分停放副本 `437.011`/`437.012`）、`437.009` 基准 `nm=36`、已完成产物与待办 |
| 工具层（零重复代码） | `scripts/hk437_lib.py` + `scripts/hk437_probe.py` | 共享 `EAR_CLIP`、`apply_bool_per_island`、真 60° ISO 螺纹、BVH/ASCII 剖面、`.blend+.3mf` 导出与 CLI 探测 |

---

## 2. 当前已完成产物与状态

| 部位 | 脚本 | 交付物 | 状态 |
| :--- | :--- | :--- | :--- |
| 阶梯枪管 + A-LOCK 消音 + 导气箍/调节阀 | （早期阶段产物） | `HK437_Handguard_ALock60_Suppressor_GasBlock_FullSet.glb` | 已验证 |
| 前食指防滑垫 & HK 握把颗粒纹 | `scripts/apply_pad_and_grip_textures.py` | 整枪历史版本 | 已验证 |
| 握把骑跨螺接 + 可拆底盖 | `scripts/build_grip_mount_and_cap.py` | `exports/grip_mount_v1/` | 已验证 |
| 独立前连接锁块 v2 (`65`) | `scripts/build_front_lug_mount.py` | `exports/front_lug_mount_v1/HK437_FrontLugMount_v2_Kit.{blend,3mf}` | 已验证 |
| 左右可换拉机柄总成 v2（原件 STL 重建） | `scripts/build_charging_handle_v2.py` | `exports/charging_handle_v2/HK437_ChargingHandle_v2_Authentic_Kit.{blend,3mf}` | 用户认可 |
| 枪管节套 `127/23/183` + MWS 接口 v1 | `scripts/build_barrel_trunnion_mws.py` | `exports/barrel_trunnion_mws_v1/HK437_BarrelTrunnion_MWS_v1_Kit.{blend,3mf}` | 机械通过；备注 `04_MWS_Chamber_LockBlock` 顶部 `1.31mm` 薄桥待改加厚双夹耳 `04L/04R` |
| 后托卡钩 SCAR 悬臂版 v1 | `scripts/build_stock_hook_scar.py` | `exports/stock_hook_scar_v1/HK437_StockHook_SCAR_v1_Kit.{blend,3mf}` | 机械通过，**外观被否定**（长悬浮片不像 HK437） |

---

## 3. 下一步待办（建议直接开新对话逐个推进）

- [ ] **后托卡扣（外观还原优先版）**：基于 `Ring`（`Z=14.9..18.0`）配合目标，按 **HK437 真枪紧凑外形** 重新设计（弃用长悬浮悬臂片）。
- [ ] **`04_MWS_Chamber_LockBlock` 加厚改进**：按需把 `1.31 mm` 顶部薄桥改为左右加厚双夹耳（`04L`/`04R`）。
- [ ] **MWS 内部联动**：后续阶段推进 `437.002` ↔ `HK437-3DPrint.017` 枪机联动与 `HK437-3DPrint.008` Hop-Up 避让槽。
