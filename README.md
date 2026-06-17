# CityPulse

一个面向城市漫游与路线内容管理的课程型 C/S 项目。项目采用 `PyQt6` 客户端、`Python` 业务服务层和 `MySQL 8.0+` 数据库，围绕“城市路线 Route + 兴趣点 POI + 用户收藏/评价 + 管理审核”构建完整闭环。

## 项目简介

CityPulse 的目标不是做一个通用旅游平台，而是聚焦于“可编辑、可审核、可统计”的 CityWalk 路线管理系统：

- 普通用户可以浏览路线、查看路线详情、收藏路线、提交评分与评论。
- 内容发布者可以创建路线、维护 POI 顺序、提交审核。
- 管理员可以审核待发布路线，控制内容上线。
- 数据库层提供完整的表结构、索引、统计视图、迁移脚本和压测数据生成脚本。

当前代码实现的真实架构是：

- `client/` 为桌面 GUI 客户端。
- `backend/citywalk_backend/` 为本地 Python 服务层与数据访问层。
- `database/` 为 MySQL schema / index / view / seed / migration。
- `scripts/` 为初始化、备份、压测和数据生成工具。

这不是一个典型的 HTTP 前后端分离项目。当前客户端通过本地 Python 调用 `backend` 的 service/repository 访问 MySQL。

## 技术栈

| 层次 | 技术 |
| --- | --- |
| 客户端 | Python 3.10+, PyQt6, PyQt6-WebEngine |
| 服务层 | Python, dataclass, Pydantic, python-dotenv |
| 数据访问 | PyMySQL |
| 数据库 | MySQL 8.0+ |
| 地图 | AMap JS API（可选），未配置时回退到本地地图占位模式 |
| 工具链 | PowerShell, mysqldump, mysql client |
| 压测/造数 | Faker, 自定义 benchmark/data generator 脚本 |

## 核心特性

- 路线、POI、评论、收藏、浏览日志的完整关系建模。
- `Route_POI(sequence_order)` 显式维护路线中的 POI 顺序，支持“同一 POI 在一条路线中重复出现”的环线场景。
- 管理员审核流：`draft -> pending -> published/archived`。
- `Route_Stats` / `POI_Stats` 统计视图和 `Route_Stats_Cache` 缓存表配合使用，兼顾准确性与查询效率。
- PyQt6 客户端包含登录、首页、探索页、发布页、个人页、审核页。
- 集成高德 Web 地图；当 `AMAP_WEB_KEY` 缺失时自动回退，不阻塞系统运行。
- 提供数据库初始化、迁移、备份、压测、百万级造数脚本。

## 仓库结构

| 路径 | 说明 |
| --- | --- |
| [client/README.md](./client/README.md) | PyQt6 客户端模块说明 |
| [backend/README.md](./backend/README.md) | 服务层、仓储层、配置与测试说明 |
| [database/README.md](./database/README.md) | MySQL schema/index/view/migration 说明 |
| [scripts/README.md](./scripts/README.md) | 初始化、备份、造数、压测脚本说明 |
| [docs/project_structure_audit.md](./docs/project_structure_audit.md) | 项目审查与目录架构图 |
| [docs/reproduction_guide.md](./docs/reproduction_guide.md) | 保姆级复现步骤 |
| [docs/demo_day_summary.md](./docs/demo_day_summary.md) | PPT / Demo Day 汇报稿 |

## 快速开始

以下命令默认在仓库根目录执行，且使用 PowerShell。

### 1. 环境准备

推荐使用 Conda：

```powershell
conda create -n db_env python=3.10 -y
conda activate db_env
python -m pip install --upgrade pip
python -m pip install -r .\backend\requirements.txt
python -m pip install faker
```

如果 `PyQt6-WebEngine` 在你的环境中安装失败，推荐额外执行：

```powershell
conda install -c conda-forge pyqtwebengine -y
```

### 2. 准备 MySQL

要求：

- MySQL `8.0+`
- `mysql` 和 `mysqldump` 已加入 PATH
- 本地存在可用账号，例如 `root`

### 3. 配置 `backend/.env`

在 `backend/.env` 中确认以下变量：

```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=CityPulse
DB_CHARSET=utf8mb4

AMAP_WEB_KEY=
AMAP_WEB_SERVICE_KEY=
AMAP_SECURITY_JS_CODE=
AMAP_SERVICE_HOST=
AMAP_MAP_STYLE=amap://styles/normal
```

说明：

- 只要数据库配置正确，系统就能启动。
- `AMAP_WEB_KEY` 为空时，客户端会使用本地回退地图模式。

### 4. 初始化数据库

```powershell
Get-Content .\scripts\init_db.sql -Encoding UTF8 | mysql -h 127.0.0.1 -P 3306 -u root -p --default-character-set=utf8mb4
```

成功后应看到 `SHOW TABLES;` 输出的业务表，例如：

- `User`
- `Route`
- `POI`
- `Route_POI`
- `Review`
- `User_Collection`
- `Route_View_Log`

### 5. 统一演示账号密码

项目种子数据中已经存在 `alice`、`bob_editor`、`admin`。为了确保演示账号口令一致，执行：

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\update_demo_passwords.py
```

成功 checkpoint：

- 控制台输出 `Updated demo passwords for ... users.`
- 控制台输出 `Demo password: citypulse123`

### 6. 运行后端烟雾测试

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\backend\tests\smoke_test_db.py
python .\backend\tests\smoke_test_auth.py
python .\backend\tests\smoke_test_services.py
python .\backend\tests\smoke_test_route_transactions.py
```

预期关键输出：

- `Transaction rollback check: ok`
- `Auth smoke test passed.`
- `Service smoke test passed.`
- `Route transaction smoke test passed.`

### 7. 启动客户端

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\client\main.py
```

预期成功 checkpoint：

- 弹出 `CityPulse` 登录窗口。
- 使用以下账号可登录：
  - `alice / citypulse123`
  - `admin / citypulse123`
- 登录后可以切换首页、探索页、发布页、个人页；管理员额外看到审核页。

## 贡献指南

### 提交前建议

- 先运行数据库初始化或 migration，确保 schema 与代码一致。
- 先运行 smoke tests，再提交功能改动。
- 不要把 `backups/`、`outputs/`、本地 IDE 配置目录作为默认提交内容。

### 建议的开发流程

```powershell
git checkout -b feat/your-topic
```

完成改动后：

```powershell
git add -A
git commit -m "feat: describe your change"
```

如果改动涉及数据库：

- 新增 `database/migrations/NNN_xxx.sql`
- 不要直接把增量改动写回 `database/schema.sql` 当作唯一变更记录

## 已有文档

- [项目结构审查](./docs/project_structure_audit.md)
- [复现指南](./docs/reproduction_guide.md)
- [Demo Day 汇报稿](./docs/demo_day_summary.md)
- [数据库迁移说明](./database/migrations/README.md)
- [原始项目手册](./docs/project_manual.md)
