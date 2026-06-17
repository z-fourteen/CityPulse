# Scripts Module

`scripts/` 提供数据库初始化、备份、测试数据生成、压测与演示环境准备脚本。

## 脚本一览

| 脚本 | 作用 |
| --- | --- |
| `init_db.sql` | 首次初始化数据库，依次加载 schema/index/views/seed/city_seed |
| `reset_db.sql` | 重置数据库辅助脚本 |
| `backup_db.ps1` | 使用 `mysqldump` 备份当前数据库 |
| `update_demo_passwords.py` | 统一演示账号密码为 `citypulse123` |
| `generate_benchmark_data.py` | 生成大规模测试数据，可选直接导入 MySQL |
| `benchmark_queries.py` | 压测核心读查询 |
| `benchmark_index_comparison.py` | 比较有索引/忽略索引时的性能差异 |
| `fill_route_placeholder_images.py` | 为路线封面补齐占位图片 |

## 常用命令

### 初始化数据库

```powershell
Get-Content .\scripts\init_db.sql -Encoding UTF8 | mysql -h 127.0.0.1 -P 3306 -u root -p --default-character-set=utf8mb4
```

### 备份数据库

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\backup_db.ps1
```

### 更新演示账号密码

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\update_demo_passwords.py
```

### 生成 thesis demo 规模数据

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\generate_benchmark_data.py --profile thesis_demo --import-method none
```

### 直接导入大规模数据

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\generate_benchmark_data.py --profile thesis_demo --import-method load-data
```

### 执行核心查询压测

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\benchmark_queries.py --scenario core --iterations 300 --concurrency 1 8
```

## 依赖补充

除 `backend/requirements.txt` 之外，以下脚本还需要：

- `faker`

安装方式：

```powershell
python -m pip install faker
```

## 输出目录

脚本会把结果写入以下目录：

- `outputs/generated_data/`
- `outputs/benchmarks/`
- `backups/`

这些目录默认属于运行产物，不建议作为功能代码的一部分频繁提交。
