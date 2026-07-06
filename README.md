# CityPulse

CityPulse 是一个面向 CityWalk 场景的城市路线发现与个人探索系统。项目基于用户问卷调研设计，关注 CityWalk 信息分散、路线难以沉淀、个人发现难以复用的问题，支持用户浏览他人发布的路线，也支持用户在探索过程中记录 POI、组织路线并发布给社区。

当前版本采用 PyQt6 + Python Service + MySQL 的本地 C/S 架构，实现了路线浏览、POI 编排、收藏评论、路线发布、管理员审核、统计视图与查询压测等完整流程。

## Features

- 路线社区：浏览已发布路线，查看路线详情、POI 顺序、评分、评论与收藏信息。
- 个人探索：记录和组织 POI，创建自己的 CityWalk 路线并提交审核。
- 内容治理：管理员审核路线，控制路线从草稿、待审核到发布的状态流转。
- 数据建模：使用 `Route_POI(sequence_order)` 表达路线中的 POI 顺序，支持真实行走路径建模。
- 统计分析：基于浏览、收藏、评论数据构建路线统计视图与缓存表。
- 工程工具：提供数据库初始化、迁移、备份、造数、benchmark 和 smoke test 脚本。

## Tech Stack

| Layer | Stack |
| --- | --- |
| Client | Python 3.10+, PyQt6, PyQt6-WebEngine, QSS |
| Service | Python service / repository, Pydantic, python-dotenv |
| Database | MySQL 8.0+, PyMySQL |
| Map | AMap JS API，可选；未配置时使用本地回退模式 |
| Tooling | PowerShell, mysql client, mysqldump, Faker |

## Architecture

```text
PyQt6 Client -> Python Service / Repository -> MySQL
```

当前不是 HTTP 前后端分离架构。桌面客户端通过 `client/api/local_api.py` 调用 `backend/` 中的 service 层，service 层再通过 repository 访问 MySQL。

```text
.
├── backend/                  # Python 服务层、仓储层、配置与 smoke tests
├── client/                   # PyQt6 桌面客户端
├── database/                 # schema / indexes / views / seed / migrations
├── docs/                     # 架构、复现、优化与汇报文档
├── scripts/                  # 初始化、备份、造数、压测脚本
├── outputs/                  # 运行输出，默认不作为核心源码提交
└── backups/                  # 数据库备份，默认不提交
```

核心数据对象：

- `User`
- `Route`
- `POI`
- `Route_POI`
- `Review`
- `User_Collection`
- `Route_View_Log`
- `Route_Stats`
- `POI_Stats`
- `Route_Stats_Cache`

## Quick Start

以下命令默认在仓库根目录执行，示例环境为 PowerShell。

### 1. Install Dependencies

```powershell
conda create -n citypulse python=3.10 -y
conda activate citypulse
python -m pip install --upgrade pip
python -m pip install -r .\backend\requirements.txt
python -m pip install faker
```

如果 `PyQt6-WebEngine` 安装失败：

```powershell
conda install -c conda-forge pyqtwebengine -y
```

### 2. Configure Environment

准备 MySQL 8.0+，并确保 `mysql`、`mysqldump` 已加入 PATH。

```powershell
Copy-Item .\backend\.env.example .\backend\.env
```

编辑 `backend/.env`：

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

`backend/.env` 包含本地密码，不应提交到 Git。

### 3. Initialize Database

```powershell
Get-Content .\scripts\init_db.sql -Encoding UTF8 | mysql -h 127.0.0.1 -P 3306 -u root -p --default-character-set=utf8mb4
```

### 4. Prepare Demo Accounts

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\update_demo_passwords.py
```

Demo accounts:

| Username | Password | Role |
| --- | --- | --- |
| `alice` | `citypulse123` | user |
| `admin` | `citypulse123` | admin |

### 5. Run Smoke Tests

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\backend\tests\smoke_test_db.py
python .\backend\tests\smoke_test_auth.py
python .\backend\tests\smoke_test_repositories.py
python .\backend\tests\smoke_test_services.py
python .\backend\tests\smoke_test_route_transactions.py
python .\backend\tests\smoke_test_search.py
```

### 6. Launch Client

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\client\main.py
```

## Benchmark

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

执行索引对比：

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\benchmark_index_comparison.py
```

## Documentation

- [backend/README.md](./backend/README.md)
- [client/README.md](./client/README.md)
- [database/README.md](./database/README.md)
- [scripts/README.md](./scripts/README.md)
- [docs/reproduction_guide.md](./docs/reproduction_guide.md)
- [docs/database_optimization_report.md](./docs/database_optimization_report.md)

## Roadmap

- 补充路线截图与演示数据说明。
- 扩展无障碍友好的路线标签，例如轮椅友好、少台阶、休息点充足、靠近地铁。
- 将本地 service 层进一步封装为 HTTP API，支持 Web 或移动端接入。
