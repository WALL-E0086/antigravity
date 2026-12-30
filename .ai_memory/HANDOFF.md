# AI Memory Handoff Capsule — Event Horizon（视界 / 黑昼主项目）

- **最后更新设备**：Windows 台式机
- **最后更新时间**：2026-12-30 16:45 (+08:00)
- **当前分支**：`master`
- **私有同步远端**：`http://192.168.50.172:3000/yuhao/event-horizon-blackhole.git`（极空间私有 Gitea，严禁推公网 GitHub）

---

## 1. 各子项目最新精准状态（2026-12-30 无损交接快照）

> 原 3 个并行旧对话（A/C/D）均因运行至 248–291 步且未压缩高清图导致 `5m0s stream idle timeout` 死锁，**已全部无损提取独立交接单，直接弃用旧壳、换轻量新对话逐个收口**：

| 子项目 | 独立交接单 | 磁盘现状 | 下一步行动 |
| --- | --- | --- | --- |
| **黑昼-子项目A**（克尔视界与透镜核） | [HANDOFF_SUBA.md](./HANDOFF_SUBA.md) | `kerr_metric.glsl.js` 已提交 `fd0beb1`；`lab.html` 独立点星透镜 + step 262 左侧 D 壁修复已落盘 | 1 轮浏览器 4 图复验 + 双顾问签字 + 本地提交 → **解锁子项目 B** |
| **黑昼-子项目C**（外围信息可视化） | [HANDOFF_SUBC.md](./HANDOFF_SUBC.md) | `outer_viz.glsl.js` v5 与 `lab.html` 已落盘（清零糊点星场、3D 冰晶与珍珠刻度已成型） | 修完美学总监 4 项硬伤 + 2 项精修 → 复验双签 + 提交 |
| **黑昼-子项目D**（阶段 2 黑洞娘设计） | [HANDOFF_SUBD.md](./HANDOFF_SUBD.md) | `stage2_concept/` 已有 8 个阶段目录；用户已放入最新 `wifu/2.0/` 交接包与 5 条 `/grill-me` 指令 | 角色总监 × 黑洞总监联动，回应 5 条反馈并出 Plan A（还原 2.0）vs Plan B（我方升级）A/B Test |
| **黑昼-子项目B**（真 3D 体积吸积盘） | 待子项目 A 签字后启动 | 骨架已就绪 | 等子项目 A 最终提交后，复用 `kerrInitRay/kerrStepRay/kerrDopplerG` 正式开工 |

---

## 2. 防超时协作铁律（已写入 `docs/00_INDEX_AND_GOVERNANCE.md` 第 6 节）
1. 单对话超过 **80–100 步** 或主对话累计读图 **6–8 张** 前，主动落盘交接单并提醒 `/compact` 或换新对话。
2. 审图默认 `MediaResolution="medium"`，仅局部查像素问题时用 `high`。
3. **错峰逐个推进**，绝不同时并发唤醒多个大上下文对话。
