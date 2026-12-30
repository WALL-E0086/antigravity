---
name: hk437-cad
description: >-
  HK437 (.300 BLK 9") FDM 3D-printable replica CAD workflow adapted for Tokyo Marui MWS GBB internals in Blender 5.3.
  Activate whenever the user asks to design, modify, inspect, fix, or verify any HK437 part in Rifle1219.blend,
  generate .blend/.3mf print kits, check clearances/threads/kinematics, or save lessons after completing a part.
---

# HK437 CAD 工程技能（极速低 Token 工作流）

本技能旨在让每一个**全新对话**在 10 秒内恢复全部已验证的 HK437 工程上下文、坐标基准、真枪外观原则与 Blender 5.3 工具链，避免重复探测和踩坑。

## 第一步：按需读取事实（切忌盲猜或重跑大段探索脚本）
1. 读取 [hk437_facts.json](../../../knowledge/hk437_facts.json) — 获取当前基线 `Rifle1219.blend`、精确轴线、`437.xxx` 与 `HK437-3DPrint.xxx` 身份对照（注意避开停放副本 `437.011`/`437.012`！）、已完成导出包及待办项。
2. 涉及建模/布尔/螺纹/公差时，读取 [blender-fdm-rules.md](./references/blender-fdm-rules.md)。
3. 涉及外观方案或新部位设计时，读取 [real-steel-and-lessons.md](./references/real-steel-and-lessons.md)（重点核查**已否决方案账本**，严禁重犯）。

## 第二步：先核验“外观 + 坐标”，再动笔写脚本
1. **外观还原优先**：若方案会在真枪轮廓外增加突兀结构（如长悬浮片、外挂块、多余打孔），先停下来与用户对齐更贴近真枪的外形方案。
2. **主动纠错**：用 `scripts/hk437_probe.py` 快速核验配合件坐标；一旦发现用户所指部位与真实坐标不符，**立刻用数值指出**。
3. **快速探测命令**（不要手写冗长 `--python-expr`）：
   ```powershell
   E:\blender\blender.exe --background --python scripts/hk437_probe.py -- --bbox 437.009 Ring@180
   E:\blender\blender.exe --background --python scripts/hk437_probe.py -- --islands 437.009
   E:\blender\blender.exe --background --python scripts/hk437_probe.py -- --slice-yz 256 -15 -32 24 14 437.009 Ring@180 StockFB@180
   E:\blender\blender.exe --background --python scripts/hk437_probe.py -- --overlap 437.009 Ring@180
   ```

## 第三步：复用 `scripts/hk437_lib.py` 编写极简构建脚本
新部位脚本放在 `scripts/build_<部位>.py`，开头统一引入共享库（将脚本压到 ~100–200 行）：
```python
import os, sys, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hk437_lib as lib
```
必调安全原语：
- `lib.open_baseline()` → 打开 `Rifle1219.blend`
- `lib.apply_bool_per_island(upper_obj, cutter_obj, op='UNION')` → 修改 `437.009` 必用
- `lib.make_true_iso_thread_band_bm(...)` + `lib.verify_thread_pitch_twist(...)` → 真 60° ISO 螺纹
- `lib.check_mesh(...)` + `lib.check_overlap(...)` + `lib.print_ascii_slice_yz(...)` → 零渲染低成本验收
- `lib.export_kit_pair(kit_objs, kit_col, out_dir, stem)` → 一键导出轻量 `.blend`（`< 3 MB`）+ 毫米 `.3mf`

## 第四步：收尾沉淀（为下一个新对话省 Token）
当某个部位经用户确认通过（**或被明确否决**）时，务必顺手把简短结论回写到：
- `knowledge/hk437_facts.json` 的 `completed_exports` / `open_items`（以及如有新测出的精确坐标）
- 如属重要避坑或被否决外观方案，补充一行到 `references/real-steel-and-lessons.md` 的账本表
这样用户随时关掉旧对话、重开新对话，都能零损失接力。
