# CityPulse 保姆级复现指南

本指南以 Windows + PowerShell 为默认环境，目标是做到“复制即可运行”。

## 1. 复现目标

完成以下结果即视为复现成功：

1. MySQL 中成功创建 `CityPulse` 数据库及业务表
2. Smoke tests 全部通过
3. PyQt6 客户端成功启动并显示登录窗口
4. 使用 `alice / citypulse123` 或 `admin / citypulse123` 能正常登录

## 2. 环境要求

| 项目 | 要求 |
| --- | --- |
| 操作系统 | Windows 10/11 |
| Python | 3.10 及以上，建议 3.10.x |
| 数据库 | MySQL 8.0+ |
| 包管理 | `pip` 或 `conda` |
| 地图 | 高德地图 Key 可选；未配置时可使用回退地图 |
| CUDA | 不需要 |
| Node.js | 不需要 |

## 3. 第一步：获取源码

如果你已经拿到源码目录，直接进入项目根目录：

```powershell
cd D:\05_fourteen\ustc-life\2026spring\DB\final
```

## 4. 第二步：创建 Python 环境

推荐 Conda：

```powershell
conda create -n db_env python=3.10 -y
conda activate db_env
python -m pip install --upgrade pip
python -m pip install -r .\backend\requirements.txt
python -m pip install faker
```

如果 `PyQt6-WebEngine` 安装异常，再执行：

```powershell
conda install -c conda-forge pyqtwebengine -y
```

成功 checkpoint：

```powershell
python --version
```

预期输出包含：

```text
Python 3.10
```

## 5. 第三步：安装并启动 MySQL

要求：

- 机器中已安装 MySQL 8.0+
- 命令行可直接使用 `mysql` 和 `mysqldump`
- 你知道一个可用账号，例如 `root`

自检命令：

```powershell
mysql --version
```

预期输出包含：

```text
mysql  Ver 8.0
```

## 6. 第四步：配置 `backend/.env`

在 `backend/.env` 中写入或确认以下内容：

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

- 如果暂时不演示高德地图，把 `AMAP_WEB_KEY` 留空即可。
- 只要数据库配置正确，客户端仍然可以运行。

## 7. 第五步：初始化数据库

在仓库根目录执行：

```powershell
Get-Content .\scripts\init_db.sql -Encoding UTF8 | mysql -h 127.0.0.1 -P 3306 -u root -p --default-character-set=utf8mb4
```

执行后会提示你输入 MySQL 密码。

成功 checkpoint：

- 命令执行无报错
- 最后出现 `SHOW TABLES;` 结果
- 至少能看到这些表：
  - `User`
  - `Route`
  - `POI`
  - `Route_POI`
  - `Review`
  - `User_Collection`
  - `Route_View_Log`

## 8. 第六步：统一演示账号密码

为保证演示账号可直接使用，执行：

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\update_demo_passwords.py
```

成功 checkpoint：

- 输出 `Updated demo passwords for ... users.`
- 输出 `Demo password: citypulse123`

此后默认演示账号为：

| 用户名 | 密码 | 角色 |
| --- | --- | --- |
| `alice` | `citypulse123` | 普通用户 |
| `bob_editor` | `citypulse123` | 当前种子数据中的普通发布者账号 |
| `admin` | `citypulse123` | 管理员 |

## 9. 第七步：运行烟雾测试

### 9.1 数据库测试

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\backend\tests\smoke_test_db.py
```

成功 checkpoint：

- 输出 `Transaction rollback check: ok`

### 9.2 认证测试

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\backend\tests\smoke_test_auth.py
```

成功 checkpoint：

- 输出 `Auth smoke test passed.`
- 输出 `Demo login: alice / citypulse123`

### 9.3 Service 层测试

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\backend\tests\smoke_test_services.py
```

成功 checkpoint：

- 输出 `Service smoke test passed.`

### 9.4 路线事务测试

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\backend\tests\smoke_test_route_transactions.py
```

成功 checkpoint：

- 输出 `Route transaction smoke test passed.`
- 输出 `Audit transition: pending -> published`
- 输出 `Rolling back temporary writes.`

## 10. 第八步：启动客户端

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\client\main.py
```

成功 checkpoint：

- 屏幕弹出 `CityPulse` 登录窗口
- 输入 `alice / citypulse123` 可以登录
- 输入 `admin / citypulse123` 登录后能看到审核入口

## 11. 第九步：可选的高德地图配置

如果你希望演示高德地图而不是回退地图：

1. 申请高德 Web JS Key
2. 填入 `backend/.env`
3. 重启客户端

```env
AMAP_WEB_KEY=your_amap_web_js_key
AMAP_WEB_SERVICE_KEY=your_amap_web_service_key
AMAP_SECURITY_JS_CODE=your_local_development_security_code
AMAP_SERVICE_HOST=
AMAP_MAP_STYLE=amap://styles/normal
```

成功 checkpoint：

- 探索页地图不再显示回退提示
- 路线点位与连线可在 Web 地图中展示

## 12. 第十步：可选的 benchmark 与造数

### 12.1 生成大规模数据

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\generate_benchmark_data.py --profile thesis_demo --import-method none
```

预期输出：

- `[csv] User rows=...`
- `[csv] POI rows=...`
- `[done] benchmark dataset is ready.`

### 12.2 核心查询压测

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\benchmark_queries.py --scenario core --iterations 300 --concurrency 1 8
```

预期输出：

- `[bench] Q1_route_homepage avg=...`
- `[output] ...json`
- `[output] ...md`

## 13. 常见问题排查

### 问题 1：`ModuleNotFoundError: No module named 'citywalk_backend'`

原因：没有设置 `PYTHONPATH`。

解决：

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
```

### 问题 2：`Invalid username or password.`

原因：

- 还没执行 `update_demo_passwords.py`
- 种子数据被改动

解决：

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\scripts\update_demo_passwords.py
```

### 问题 3：地图不可用

原因可能是：

- 未安装 `PyQt6-WebEngine`
- `AMAP_WEB_KEY` 未配置
- Key 无效

影响：

- 不会阻止系统启动
- 客户端会自动回退到本地占位地图

### 问题 4：`Unknown database 'CityPulse'`

原因：数据库尚未初始化。

解决：重新执行第 7 步的 `init_db.sql`。

## 14. 最终复现成功标志

如果你已经完成以下四项，就说明复现成功：

1. `smoke_test_db.py` 通过
2. `smoke_test_auth.py` 通过
3. `smoke_test_services.py` 通过
4. `client/main.py` 成功弹出登录界面并可登录
