# AI Memory Handoff Capsule — Event Horizon（视界 / 黑昼主项目）

- **最后更新设备**：Windows 台式机
- **最后更新时间**：2026-12-30 18:30 (+08:00)
- **当前分支**：`master`（独立仓） / `main`（`antigravity` 总仓 `event-horizon-blackhole/` 子目录）
- **双端私有同步远端**：
  - **GitHub 私有总仓**：`https://github.com/WALL-E0086/antigravity.git`（一级目录 `event-horizon-blackhole/`，支持 MacBook Air 一次克隆与 Antigravity Remote Agents 云端对话同步）
  - **极空间私有 Gitea**：`http://192.168.50.172:3000/yuhao/event-horizon-blackhole.git`（后续在极空间新建私有空仓 `antigravity` 后可直接与 GitHub 配置同仓双推）

---

## 1. 各子项目最新精准状态（2026-12-30 跨设备同步快照）

> 原 3 个并行旧对话（A/C/D）因 248–291 步高清图累积触发超时后已弃用，现按独立交接单逐个收口；**子项目 A 已正式验收封版，子项目 B 已解锁**：

| 子项目 | 独立交接单 | 磁盘现状 | 下一步行动 |
| --- | --- | --- | --- |
| **黑昼-子项目A**（克尔视界与透镜核） | [HANDOFF_SUBA.md](./HANDOFF_SUBA.md) | **✅ 已封版**（`kerr_metric.glsl.js` `fd0beb1` + `lab.html` `99ace11`；5 项物理量化闸门全 PASS，科学顾问 & 黑洞美学总监双终签 `[APPROVED WITH MINOR NOTES]`） | 已结项；接口冻结供子项目 B 复用 |
| **黑昼-子项目B**（真 3D 体积吸积盘） | —（直接读 `docs/00`、`01`、`02`、`05` 与 `HANDOFF_SUBA.md` 接入提示） | **🟢 已解锁**（骨架已就绪，Sub-A `kerrInitRay`/`kerrStepRay`/`kerrDopplerG` 100% 就绪） | 新开 `黑昼-子项目B-3D体积吸积盘与主装配` 对话，按双顾问方案评审 → 3D 体积辐射传输实现 → 复验闭环开工 |
| **黑昼-子项目C**（外围信息可视化） | [HANDOFF_SUBC.md](./HANDOFF_SUBC.md) | `outer_viz.glsl.js` v5 与 `lab.html` 已随本次存档同步上库（清零糊点星场、3D 冰晶与珍珠刻度已成型） | 修完美学总监 4 项硬伤 + 2 项精修 → 复验双签 + 提交 |
| **黑昼-子项目D**（阶段 2 黑洞娘设计） | [HANDOFF_SUBD.md](./HANDOFF_SUBD.md) | `stage2_concept/` 下 8 个阶段目录及更新后的 `docs/03` 已同步上库（注：用户本地原图 `wifu/2.0/` 按 `.gitignore` 未入库，需本地保留或单独拷贝至 Mac） | 角色总监 × 黑洞总监联动，回应 5 条 `/grill-me` 反馈并出 Plan A（还原 2.0）vs Plan B（我方升级）A/B Test |

---

## 2. 防超时协作铁律（已写入 `docs/00_INDEX_AND_GOVERNANCE.md` 第 6 节）
1. 单对话超过 **80–100 步** 或主对话累计读图 **6–8 张** 前，主动落盘交接单并提醒 `/compact` 或换新对话。
2. 审图默认 `MediaResolution="medium"`，仅局部查像素问题时用 `high`。
3. **错峰逐个推进**，绝不同时并发唤醒多个大上下文对话。
