# Antigravity Projects Monorepo

私有统一多项目总仓（**GitHub Private + 家里极空间私有 Gitea 双端同步**），遵循 **「1 个独立项目 = 1 个一级目录，单个项目内部模块不拆散」** 原则。

## 目录结构

| 一级目录 | 项目说明 | 状态 |
| --- | --- | --- |
| `event-horizon-blackhole/` | Event Horizon（视界 / 黑昼）· 真 3D 克尔黑洞引擎、外围信息可视化与黑洞娘角色设计（内部含 `docs/`、`.ai_memory/`、`stage1_blackhole_sandbox/modular/{subA,subB,subC,shared}`、`stage2_concept/`） | 子项目 A 已封版，子项目 B 已解锁，C/D 推进中 |
| `437/` *(待迁入)* | 独立项目 437 | 待并入 |

## 跨设备同步（Windows ↔ MacBook Air）

1. **新电脑首次克隆（只需一次）**：
   ```bash
   git clone https://github.com/WALL-E0086/antigravity.git
   cd antigravity
   ```
2. **开启极空间 + GitHub 一键双推**（在家里极空间 `http://192.168.50.172:3000` 建好同名私有空仓 `antigravity` 后执行一次）：
   ```bash
   git remote set-url --add --push origin https://github.com/WALL-E0086/antigravity.git
   git remote set-url --add --push origin http://192.168.50.172:3000/yuhao/antigravity.git
   ```
   之后每次说 **“存档”**，一条 `git push` 自动双推 GitHub + 极空间；换电脑打开项目说 **“继续”** 即可自动拉取续接。
3. **云端对话框同步**：在 Antigravity 中可将本私有仓库接入 **Remote Agents**，或在主台式机开启 **Remote Control**，跨设备直接查看与续接同一对话框。
