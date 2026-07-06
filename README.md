# CityPulse

CityPulse 是一个面向 CityWalk / 城市慢游场景的 C/S 数据库应用项目。项目以“路线 Route”为核心对象，把 POI 顺序编排、路线发布审核、用户收藏评论、浏览日志、统计视图和性能压测串成一条完整链路，既能展示数据库设计能力，也能作为可运行的桌面端作品集项目。

当前实现不是传统 HTTP 前后端分离架构：`client/` 中的 PyQt6 桌面客户端会直接调用 `backend/` 的 Python service / repository 层，再访问 MySQL。

## 项目亮点

- 完整业务闭环：登录注册、路线浏览、路线详情、收藏、评论、路线发布、管理员审核。
- 路线顺序建模：通过 `Route_POI(sequence_order)` 显式维护一条路线中的 POI 顺序，并支持同一 POI 在同一路线中重复出现。
- 数据库工程化：包含 schema、索引、视图、种子数据、迁移脚本、备份脚本、查询样例和压测工具。
- 统计与性能设计：使用 `Route_Stats` / `POI_Stats` 视图和 `Route_Stats_Cache` 缓存表支持热门路线、评分、收藏量等统计查询。
- 可运行 GUI：PyQt6 客户端包含登录页、首页、探索页、路线发布页、个人页和管理员审核页。
- 地图降级方案：支持高德 Web 地图；未配置 Key 或 WebEngine 不可用时，会回退到本地地图展示模式。

## 技术栈

| 层次 | 技术 |
| --- | --- |
| 客户端 | Python 3.10+, PyQt6, PyQt6-WebEngine, QSS |
| 业务层 | Python service / repository, Pydantic, python-dotenv |
| 数据访问 | PyMySQL |
| 数据库 | MySQL 8.0+ |
| 地图 | AMap JS API，可选 |
| 工具脚本 | PowerShell, mysql client, mysqldump |
| 数据生成与压测 | Faker, 自定义 benchmark scripts |

## 仓库结构

```text
.
├── backend/                  # 本地 Python 服务层、仓储层、配置与 smoke tests
├── client/                   # PyQt6 桌面客户端
├── database/                 # MySQL schema / indexes / views / seed / migrations
├── docs/                     # 架构、复现、优化与汇报文档
├── scripts/                  # 初始化、备份、造数、压测、演示辅助脚本
├── outputs/                  # 压测输出与生成数据，默认视为运行产物
├── backups/                  # 数据库备份，默认不建议提交
└── README.md
```

更多细节见：

- [backend/README.md](./backend/README.md)
- [client/README.md](./client/README.md)
- [database/README.md](./database/README.md)
- [scripts/README.md](./scripts/README.md)
- [docs/reproduction_guide.md](./docs/reproduction_guide.md)
- [docs/database_optimization_report.md](./docs/database_optimization_report.md)

## 快速开始

以下命令默认在仓库根目录下执行，命令示例使用 PowerShell。

### 1. 准备 Python 环境

推荐使用 Conda：

```powershell
conda create -n citypulse python=3.10 -y
conda activate citypulse
python -m pip install --upgrade pip
python -m pip install -r .\backend\requirements.txt
python -m pip install faker
```

如果 `PyQt6-WebEngine` 安装失败，可以尝试：

```powershell
conda install -c conda-forge pyqtwebengine -y
```

### 2. 准备 MySQL

要求：

- MySQL 8.0+
- `mysql` 和 `mysqldump` 已加入 PATH
- 本地有可用账号，例如 `root`

### 3. 配置环境变量

复制示例配置文件，并在 `backend/.env` 中写入本地数据库配置：

```powershell
Copy-Item .\backend\.env.example .\backend\.env
```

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

- `backend/.env` 不应提交到 Git。
- 高德地图 Key 为空时，客户端仍可用，只是地图会进入回退展示模式。

### 4. 初始化数据库

```powershell
Get-Content .\scripts\init_db.sql -Encoding UTF8 | mysql -h 127.0.0.1 -P 3306 -u root -p --default-character-set=utf8mb4
```

初始化脚本会依次加载：

- `database/schema.sql`
- `database/indexes.sql`
- `database/views.sql`
- `database/seed.sql`
- `database/city_seed.sql`

### 5. 统一演示账号密码

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\update_demo_passwords.py
```

演示账号：

| 账号 | 密码 | 角色 |
| --- | --- | --- |
| `alice` | `citypulse123` | 普通用户 |
| `admin` | `citypulse123` | 管理员 |

### 6. 运行 smoke tests

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\backend\tests\smoke_test_db.py
python .\backend\tests\smoke_test_auth.py
python .\backend\tests\smoke_test_repositories.py
python .\backend\tests\smoke_test_services.py
python .\backend\tests\smoke_test_route_transactions.py
python .\backend\tests\smoke_test_search.py
```

### 7. 启动客户端

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\client\main.py
```

启动后会打开 CityPulse 登录窗口。可以使用 `alice / citypulse123` 或 `admin / citypulse123` 登录体验完整流程。

## 数据库设计摘要

核心业务表：

- `User`
- `Route`
- `Route_Detail`
- `POI`
- `POI_Detail`
- `Route_POI`
- `Review`
- `User_Collection`
- `Route_View_Log`

维度与统计对象：

- `Theme`
- `Category`
- `City`
- `Route_Stats`
- `POI_Stats`
- `Route_Stats_Cache`

重点设计：

- `Route_POI(route_id, sequence_order)` 表达路线内 POI 的有序结构。
- `Review`、`User_Collection`、`Route_View_Log` 作为统计数据来源，避免把评分、收藏量、浏览量长期硬写入主表。
- `database/migrations/` 保存增量变更，便于保留数据库演进轨迹。

## 压测与数据生成

生成演示规模数据：

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\generate_benchmark_data.py --profile thesis_demo --import-method none
```

执行核心查询压测：

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\benchmark_queries.py --scenario core --iterations 300 --concurrency 1 8
```

执行索引对比压测：

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\benchmark_index_comparison.py
```

压测结果默认写入 `outputs/benchmarks/`。建议只提交经过筛选、能支撑项目说明的少量结果文档，避免提交大批运行产物。

## 适合作品集展示的能力点

- 数据库建模：多表关系、主外键、唯一约束、路线顺序关系、统计视图。
- 查询优化：联合索引、统计查询、索引前后性能对比。
- 事务控制：路线创建、编辑、审核等多表写操作有明确事务边界。
- 工程组织：客户端、业务层、仓储层、数据库脚本、文档和工具脚本分层清晰。
- 可复现性：从建库、种子数据、演示账号、smoke tests 到客户端启动都有明确步骤。

## 公开仓库注意事项

上传 GitHub 前建议确认：

- 不提交 `backend/.env`、数据库备份、个人 IDE 配置、生成数据和大体积临时文件。
- 可以补充少量 `docs/screenshots/` 截图，用于展示登录页、探索页、路线详情、发布页和审核页。
- 如果项目作为求职作品集长期展示，建议补充 `LICENSE`，并在 GitHub 仓库描述中写明关键词：`PyQt6`, `MySQL`, `Database Design`, `CityWalk`, `Benchmark`。
