# HK437 跨设备开发日志（SESSION_LOG）

## 2026-12-18 20:10 (+08:00) | macOS MacBook Air
- **协作规则落地**：新建项目级 `AGENTS.md`，固化三条铁律：① 禁止默认生成离线渲染图（改用轻量 2D 线稿或 Blender 视口）；② 单部件精准聚焦；③ 多部件默认交付**单一轻量 `.blend` + 单一多部件 `.3mf`**（`.gitignore` 新增 `!exports/**/*.blend`，`.gitattributes` 补充 `*.3mf`/`*.blend` 二进制标记）。
- **完成项**：
  1. **独立前连接锁块总成 v2（`Handschutzaufnahme 65`）**：对照 HK433 拆解视频（16:22–16:47）与专利 `DE102017002242A1` 完成真枪机械结构还原（上机匣 `437.009` 零外孔内收下延双耳 + 锁块 `437.011` 中央横穿 `Ø8×29.4` 空心下机匣枢轴销 + 下机匣 `437.012` 闭口内盲 C 钩 + 护木 `437.010` 零新增孔单 `M5×12` 锚定 `10B`）。全部 12 件 `nm = 0`、32/32 BVH 零干涉、双线程+双运动学全通过；打包为 `exports/front_lug_mount_v1/HK437_FrontLugMount_v2_Kit.blend` + `.3mf`（复现脚本 `scripts/build_front_lug_mount.py`）。
  2. **免工具左右切换 + 随动/不随动双模式拉机柄总成 v1**：严格仅在 `437.002` 前端平面（`X = 399.59 mm`）加对称舌片 + `Ø4.4` 孔（未触碰 `008` Hop-Up / `017` 枪机 / `004` 推嘴 / 顶部复进簧走廊），完成 11 件全对称双导轨内滑块 + 左右双中继销 + 图 1/2 45° 斜槽解锁滑钮换边机构 + 尾端 0°–180° 折叠拉手（带 HK Langloch 长圆槽）+ 图 7 按压助推 & 隐藏式 `+45°` 旋转防震卡口 L 槽随动锁定机构。定位并修复 Blender 5.3 `BEAUTY` 凹面三角化翻面缺陷（全面切换 `EAR_CLIP`）；11/11 `.blend`/`.3mf` 回读 `nm = 0`、27/27 静态 BVH 零干涉、5/5 运动学测试全部通过；交付 `exports/charging_handle_v1/HK437_ChargingHandle_Ambi_DualMode_Kit.blend` + `.3mf`（复现脚本 `scripts/build_charging_handle_ambidextrous.py`）。
- **下一步**：等用户在 Blender 中复核拉机柄与前连接锁块结构后按需微调，再进入 MWS 内构（`017`/`004`/`008`）联动与避让阶段。

## 2026-12-17 22:25 (+08:00) | Windows 台式机 (`CHINAMI-KTGEPQM`)
- **首次迁移极空间私有 Gitea**：补齐跨平台 `.gitignore`（排除超大 `.blend`/`.zip`/`.pdf` 与敏感文件）、`.gitattributes`（脚本/文档强制 LF 换行）及 `.ai_memory/` 记忆胶囊。
- **完成项**：
  1. 导气箍 + 双横销 + 横向防滑纹双翼跷板 + 快慢机级径向弹簧顶销三档段落调节总成（输出 `HK437_Handguard_ALock60_Suppressor_GasBlock_FullSet.glb`）。
  2. 回退至原始未动 `Rifle(1).blend`，精准完成 `437.012` 双侧 8 槽前食指防滑垫与 `437.013` HK437/VP9 三段波浪颗粒握把防滑纹。
  3. 完成 `437.012` 下机匣 `9.60 mm` 握把榫舌 + 防转方螺母 `Grip_CaptiveNut_M6` + 真 ISO `M6×25` 螺栓 + `437.013` 顶部 U 槽与掏空 + 图 2 可拆底盖 `Grip_BottomCap` 及倒三叉双翼按压自锁卡扣 `437.018`（全 6 件均 `nm = 0`、零干涉、真螺纹旋合/卡死双测通过）。
  4. 按用户新约定，将本次修改/新增的 6 件独立 Binary STL 整理导出到 `exports/grip_mount_v1/`，复现脚本归档到 `scripts/`。
- **下一步**：等待用户指定下一个单一修改部位，后续默认仅导出对应改动部件的 STL 文件。
