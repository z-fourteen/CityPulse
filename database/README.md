# Database Module

`database/` 保存 CityPulse 的 MySQL 结构定义、索引、统计视图、种子数据与增量迁移脚本。

## 目录结构

```text
database/
├─ schema.sql                    # 主表结构定义，含 DROP / CREATE
├─ indexes.sql                   # 唯一约束与性能索引
├─ views.sql                     # Route_Stats / POI_Stats 统计视图
├─ seed.sql                      # 核心样例数据
├─ city_seed.sql                 # 城市主数据补充
├─ queries.sql                   # 查询样例
└─ migrations/
   ├─ README.md                  # 增量迁移说明
   └─ 00x_*.sql                  # 版本化 migration
```

## 核心数据设计

### 主体业务表

- `User`
- `Route`
- `Route_Detail`
- `POI`
- `POI_Detail`
- `Route_POI`
- `Review`
- `User_Collection`
- `Route_View_Log`

### 维度表

- `Theme`
- `Category`
- `City`

### 统计对象

- `Route_Stats` 视图
- `POI_Stats` 视图
- `Route_Stats_Cache` 缓存表

## 设计亮点

### 1. 路线顺序建模

`Route_POI(route_id, sequence_order)` 是项目的核心设计之一：

- 显式保存路线中的 POI 顺序
- 支持同一 POI 在一条路线中重复出现
- 适合地图轨迹、路线详情和编辑排序场景

### 2. 统计视图

`views.sql` 中定义：

- `Route_Stats`：浏览量、收藏量、评论量、均分、热度
- `POI_Stats`：路线覆盖情况与访问统计

### 3. 索引设计

`indexes.sql` 重点覆盖：

- 路线按 `city/status`、`theme/status`、`creator/status`
- POI 按 `city/category`、`category`、`poi_name`
- 评论按 `route/time`
- 收藏按 `user/time`
- 浏览日志按 `route/time`

根据仓库现有 benchmark 输出，索引能将部分查询提升到原来的约 `17x ~ 21x`。

## 初始化数据库

首次建库或开发重建：

```powershell
Get-Content .\scripts\init_db.sql -Encoding UTF8 | mysql -h 127.0.0.1 -P 3306 -u root -p --default-character-set=utf8mb4
```

## 备份数据库

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\backup_db.ps1
```

## 编写增量迁移

不要直接依赖 `schema.sql` 做数据保留型更新。正确方式：

1. 先备份数据库
2. 在 `database/migrations/` 新建编号 SQL
3. 只写增量语句，如 `ALTER TABLE` / `CREATE INDEX` / `UPDATE`

参考：[database/migrations/README.md](./migrations/README.md)
