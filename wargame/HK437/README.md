# HK437 拉机柄总成（Durchladehebel 13）— 交付说明

依据资料：
- DE102018001984A1（拉机柄专利：图 1a/1b、2a/2b、3a/3b、4–7、10a–c、15、17–20）
- HK437 Handbook DE（第 5 页“DURCHLADEHEBEL”实拍图）
- 现有 HK437-3DPrint.blend 中的机匣/导气管接口

## 交付文件

| 文件 | 说明 |
|---|---|
| `HK437_ChargingHandle_Assembly.blend` | 拉机柄总成独立场景（原点在转轴处，含材质、灯光、相机、README 文本块；折叠手柄 + 默认隐藏的展开手柄） |
| `HK437_ChargingHandle_Installed.blend` | 整枪场景：已删除旧占位件，替换为新总成，位置 (X=-112, Y=-14.5, Z=248.5) mm |
| `预览_折叠状态.png` / `预览_展开状态.png` / `预览_装机状态.png` | 验收渲染图 |

## 零件（按专利编号命名，模型单位：米，真实尺寸）

| 对象名 | 专利号 | 说明 |
|---|---|---|
| CH_Grip_15 | 15 Ladehebelgriff | 折叠手柄，柄体 33×18×11.5mm（含后叉舌总长 47mm）（楔形外侧面、前端斜切“喙”、上下各 7 道细防滑槽、后部叉舌带长圆孔） |
| CH_Grip_15_DEPLOYED | 15 | 展开 90° 状态（默认隐藏） |
| CH_Holder_17 | 17 Ladehebelhalter | 手柄座，带上下叉耳、竖直转轴孔、后部卡笋槽、右侧两颗紧固件 |
| CH_Latch_23 | 23 Rastnase | 卡笋（带钩鼻），折叠时卡入机匣缺口 |
| CH_LatchSpring_35 | 35 | 卡笋弹簧（Ø2.5 螺旋） |
| CH_Plunger_44 | 44 | 顶销 |
| CH_Sled_59 | 59 Ladehebelgehäuse | 滑座体，长 173mm，顶部 U 形导气管槽（Ø7.2）、左侧减重长槽与 2 个减重窗、底部导轨、前端挂钩、后端止推凸台 |
| CH_EngPin_60 | 60 | 闭膛辅助啮合销（Ø3.1） |
| CH_EngButton | 101 | 啮合销按钮（右侧，带滚花） |
| CH_PivotPin_31 | 31 | 竖直转轴（Ø3.0，带钉头） |
| CH_RetainingClip_117 | 117/7 | 转轴卡簧 |
| REF_GasPistonRod | 71 | 参考件：导气管 Ø7.2（仅用于核对装配关系） |

## 动作关系

- 手柄绕竖直转轴在 0°（贴机匣折叠，见实拍图）与 90°（向外展开，见图 18b/19b）间旋转。
- 手柄叉舌上是沿 X 方向 6.4mm 的长圆孔（Langloch），转轴在孔内，允许手柄在卡笋作用下小量前后平移、定位。
- 卡笋 23 由弹簧 35/顶销 44 压紧，折叠时钩住机匣缺口（Gegenrast）；展开时释放。
- 手柄前压（贴向机匣）时，右侧按钮推动啮合销 60 进入导气管缺口，实现“闭膛辅助（Schließhilfe）”。

## 装配/使用

1. 用 Blender（4.2 以上，本次用 5.3 保存）直接打开 `.blend`。
2. 独立场景里根空物体 `CH_ASSEMBLY_ROOT` 在原点，可整体移动/缩放；展开状态把 `CH_Grip_15` 隐藏、显示 `CH_Grip_15_DEPLOYED`。
3. 装机版直接打开即可看到替换后的拉机柄；旧的 `Non-reciprocating_Charging_Handle` 等占位对象已删除。

## 版本记录

- v1：首版总成（13 个对象），装入机匣并验收。
- v2：按手册实拍图与专利图 7 重新校核手柄比例——柄体由 48mm 缩至 33mm（含叉舌 47mm），上下防滑槽由 3 道改为 7 道；卡笋改为带钩鼻的折线杠杆轮廓；座体前端增加倒角鼻口与底部让位缺口。
- 验收：Blender 5.3 重新打开两个 .blend，13 个对象齐全、尺寸如上；装机渲染与手册第 5 页实拍布局一致。

## v3 增补：滑块尾部/白点 + 抛壳窗防尘盖

- CH_Sled_59：尾部改为弧形收腰 + 尾舌（x 170-193mm），左侧面加 3 个白色对位点；顶面 U 槽保持不变。
- 新集合 HK437_EjectionPort_DustCover（右侧抛壳窗）：
  - DC_Cover 盖板 50×10×2mm，外表面 2 个白色对位点（无刻字，按要求暂不刻编号）
  - DC_Latch 盖板尾端锁扣
  - DC_ReturnSpring 复位弹簧
- 装配关系：防尘盖设计为滑动式，后拉滑块/枪机时向后滑开（约 45mm）露出抛壳窗；本版只做了关闭状态，后滑状态可通过整体移动集合里的盖板实现。
- 说明：当前机匣右侧开口与左侧手柄槽同高且等长（左右可换装）；本版把防尘盖放在该开口上。若后续要在右侧也装拉机柄，需要把抛壳窗改到槽下方并单独开孔（下一版处理）。

## 当前对象清单

HK437_ChargingHandle_Assembly 集合：CH_Grip_15、CH_Grip_15_DEPLOYED、CH_Holder_17、CH_Latch_23、CH_LatchSpring_35、CH_Plunger_44、CH_Sled_59、CH_EngPin_60、CH_EngButton、CH_PivotPin_31、CH_RetainingClip_117、REF_GasPistonRod、CH_ASSEMBLY_ROOT。

HK437_EjectionPort_DustCover 集合：DC_Cover、DC_Latch、DC_ReturnSpring。

## v4：抛壳窗下移开孔 + 滑动防尘盖 + 打开状态

- **机匣开孔**：在右侧拉机柄滑槽下方（z 226.3-239.7mm）用布尔运算切出抛壳窗 + 滑轨槽（x -113 到 -11mm），槽内保留深色枪机框参考面 REF_BoltCarrier。
- **防尘盖（新位置）**：DC_Cover 50×10mm 放在抛壳窗上（x -112..-62），外表面 2 个白色对位点（无编号），右端 DC_Latch 锁扣，后接 DC_ReturnSpring 弹簧；DC_TrackShroud 为固定在滑槽上的导轨盖板（x -61..-11），盖板可滑入其下。
- **右侧滑槽保留**：拉机柄槽左右同高仍在，总成挂在 CH_ASSEMBLY_ROOT，沿 Y 镜像即可换到右侧——此时防尘盖在槽下方，不再冲突。
- **打开状态集合**（Installed 版）：HK437_PulledState_OPEN，默认在视图层排除；把 HK437_ChargingHandle_INSTALLED、HK437_EjectionPort_DustCover 关掉并勾选它，可看到总成 + 防尘盖整体后移 45mm、抛壳窗打开的状态。
- 预览：port_wide_closed.png（关）/port_wide_open.png（开）。

## v5：整车装配 + 后拉关键帧动画

文件：HK437_ChargingHandle_Animated.blend

- 在 HK437_ChargingHandle_Installed.blend 基础上加入时间轴动画（25fps，1-110 帧，4.4 秒）：
  - 1-15 静止 → 15-40 拉机柄总成整体后移 45mm、防尘盖同步后滑（抛壳窗打开）→ 40-60 保持 → 60-85 复位 → 85-110 静止。
- 动画对象：CH_ASSEMBLY_ROOT（总成整体 X 位移）、DC_Cover、DC_Latch（防尘盖与锁扣 X 位移）；关键帧已写入对象动画数据。
- 打开文件后按空格播放；按数字键 1 可跳回第 1 帧。
- 文件内文本块 README_播放说明 也写了同样的说明。
- 预览动画：nim_pull_preview.gif（右侧灰尘盖动画在此视角外，需转到右侧看）。
- 关于 surface.stl：核对后它与现有整枪外形为同一套模型（同样的滑槽、护木、机匣外形），所以动画直接在已装有开孔/防尘盖的整枪场景里制作，保证抛壳窗开孔与防尘盖位置一致。

## v6：改用 surface 外壳网格作为枪身（动画版）

文件：HK437_ChargingHandle_Animated_Surface.blend

- 枪身改用 surface.stl（先清掉了其中旧拉机柄的 8 个零件组，hk437_work\surface_clean.stl）。
- 在 surface 机匣上补切：左侧贯通滑槽 173mm（x 270-388mm）+ 右侧抛壳窗/滑轨槽（x 275-377mm，z 22.3-35.7mm）。
- 拉机柄总成（13 个 CH_*）与防尘盖（4 个 DC_* + 2 个 REF_*）平移装配到 surface 坐标（整体偏移 X+388、Y-2837.4、Z-204mm，并按实测右侧蒙皮 y=-2.819 校正防尘盖贴合）。
- 关键帧动画与 v5 相同（1-110 帧，25fps）：15-40 后拉 45mm，防尘盖同步后滑；40-60 保持；60-85 复位。
- 预览 GIF：nim_pull_preview_surface.gif。
- 说明：surface.stl 只有机匣/护木/下机匣/弹匣/握把这一段，没有枪管、枪托、瞄具；如需完整外形仍需后续与 MWS/下机匣合并。

## v7：修正抛壳窗/防尘盖位置

- 之前抛壳窗开孔与防尘盖放在 surface 坐标 x 0.276-0.326mm（对应 blender 坐标 -113..-11mm），实测偏离参考：surface 模型自身的枪机零件 Bolt3.002 在 x 0.373-0.422、z 0.0135-0.030，“Made in Germany” 文字在 x 0.401-0.442、z -0.025~-0.016。
- 修正后：抛壳窗开孔 x 0.392-0.494、z 0.017-0.0315；防尘盖 x 0.394-0.444（正好在文字上方、枪机之前）、z 0.0184-0.0314；导轨盖板 x 0.445-0.495。
- 同步修正了 blend 坐标系里的位置（-113..-11 → 4..106mm），并重建 Installed/Animated。
- 预览：预览_surface版_右侧关闭.png、预览_surface版_右侧打开.png（第 40 帧）。

## v8：滑槽改为真正贯通的长滑槽

- 问题：Blender 布尔切割在 surface 的 281k 面、3961 个非封闭壳体上未生效（EXACT/FLOAT 都在切割处留下封面或不动），导致可见窗口仍是 model 自带的 28mm 短口。
- 改法：改用 bmesh 平面切分（bisect_plane 沿 x/z 各 4 个面）+ 删除框内面，直接做出贯通孔。
  - 左侧滑槽：x 270-388mm、z 38-50.5mm，贯通（射线验证 x 271-388 全部无遮挡）。
  - 右侧抛壳窗：x 392-494mm、z 17-31.5mm。
- 结果：后拉 45mm 时滑槽全长露出（不再是 28mm 短口），与参考图一致。
- 预览：预览_surface版_左侧关闭.png、预览_surface版_左侧后拉.png、预览_surface版_右侧关闭.png、预览_surface版_右侧打开.png、nim_pull_preview_surface.gif。

## v9：隐藏防尘盖回位弹簧

- DC_ReturnSpring 是我为“滑动防尘盖自动闭合”加的内部零件（参考照片/专利里没有这根外露弹簧），之前它在抛壳窗打开时露在窗口里，属于画蛇添足。
- 已把它移到枪机框后方（枪身内，y 由 +14.2mm 改到约 +1.6mm），打开抛壳窗时看不到。
- 如需彻底删掉这根弹簧，告诉我即可。
