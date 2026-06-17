# Backend Module

`backend/` 提供 CityPulse 的本地 Python 服务层、数据库访问层和烟雾测试。当前并不是独立部署的 Web Server，而是被 `client/` 直接导入调用。

## 目录结构

```text
backend/
├─ .env                          # 本地数据库与地图配置
├─ pyproject.toml                # 包元数据，声明 Python >= 3.10
├─ requirements.txt              # 运行依赖
├─ citywalk_backend/
│  ├─ main.py                    # 占位入口，当前只输出 ready 信息
│  ├─ core/
│  │  ├─ config.py               # 读取 .env，导出数据库和高德地图配置
│  │  └─ security.py             # PBKDF2 密码哈希、验签、角色判断
│  ├─ db/
│  │  ├─ connection.py           # PyMySQL 连接与游标上下文
│  │  └─ transaction.py          # 显式事务边界封装
│  ├─ repositories/              # SQL 访问层
│  ├─ services/                  # 业务规则层
│  ├─ schemas/                   # 数据结构定义
│  └─ models/                    # 预留模型包
└─ tests/
   ├─ smoke_test_db.py
   ├─ smoke_test_auth.py
   ├─ smoke_test_repositories.py
   ├─ smoke_test_services.py
   └─ smoke_test_route_transactions.py
```

## 分层职责

### `core/`

- `config.py`：统一读取 `backend/.env`
- `security.py`：密码哈希、密码校验、角色级别判断

### `db/`

- `connection.py`：创建 `PyMySQL DictCursor` 连接
- `transaction.py`：保证多 SQL 操作的提交/回滚一致性

### `repositories/`

直接执行 SQL，不承载业务规则。典型文件：

- `route_repository.py`：路线详情、路线 POI、浏览日志、审核状态更新
- `poi_repository.py`：POI 搜索、POI 明细、分类查询
- `review_repository.py`：路线评论查询/写入
- `stats_repository.py`：统计排行与缓存刷新

### `services/`

封装业务逻辑与权限判断。典型文件：

- `auth_service.py`：登录、注册、头像更新
- `route_service.py`：路线浏览、创建、编辑、审核、归档
- `collection_service.py`：收藏/取消收藏
- `stats_service.py`：榜单与统计缓存刷新

## 关键设计

### 1. 本地 API 形态

客户端通过 `client/api/local_api.py` 调用 service，而不是 HTTP 请求。优点是实现简单；代价是：

- 客户端与 backend Python 环境强耦合
- 部署时需要同时具备 GUI 依赖和数据库访问能力

### 2. 权限模型

当前角色只有两级：

- `user`
- `admin`

`has_role()` 通过简单等级映射判断权限，审核、归档等操作必须为管理员。

### 3. 事务边界

`RouteService.create_route()`、`edit_route()`、`audit_route()` 等多表写操作使用事务包装，避免：

- 路线主表已写入，但 `Route_POI` 未完整落库
- 审核状态与主题解析不一致

## 配置变量

| 变量 | 作用 |
| --- | --- |
| `DB_HOST` | MySQL 主机 |
| `DB_PORT` | MySQL 端口 |
| `DB_USER` | MySQL 用户 |
| `DB_PASSWORD` | MySQL 密码 |
| `DB_NAME` | 数据库名，默认 `CityPulse` |
| `DB_CHARSET` | 连接字符集，默认 `utf8mb4` |
| `AMAP_WEB_KEY` | 高德 JS 地图 Key |
| `AMAP_WEB_SERVICE_KEY` | 高德服务 Key，供脚本或地图调用 |
| `AMAP_SECURITY_JS_CODE` | 高德安全码 |
| `AMAP_SERVICE_HOST` | 可选代理服务地址 |
| `AMAP_MAP_STYLE` | 地图样式 |

## 运行与测试

在仓库根目录执行：

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\backend\tests\smoke_test_db.py
python .\backend\tests\smoke_test_auth.py
python .\backend\tests\smoke_test_repositories.py
python .\backend\tests\smoke_test_services.py
python .\backend\tests\smoke_test_route_transactions.py
```

## 已知边界

- `backend/citywalk_backend/main.py` 当前不是长期驻留服务，只是占位入口。
- 若后续要做局域网部署或多端接入，建议把 `services/` 再封装为 FastAPI / Flask HTTP API。
