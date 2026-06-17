# CityPulse 项目审查与文件架构图

## 1. 审查结论

CityPulse 当前已经具备一个数据库课程项目所需的完整骨架，且不是“只画 ER 图”的静态作业，而是已经形成了：

- 可运行的 PyQt6 客户端
- 可落库的 Python 业务层
- 可初始化、可迁移、可压测的 MySQL 数据库
- 可演示的路线审核与统计流程

从工程组织看，项目采用了比较清晰的分层：

- `client` 负责展示与交互
- `backend` 负责业务规则与 SQL 封装
- `database` 负责结构定义和数据治理
- `scripts` 负责运维、初始化、压测与造数

这是当前项目最大的优点。

## 2. 设计亮点

### 2.1 分层清晰

- `repository` 与 `service` 分层明确，SQL 没有直接散落在 UI 里。
- 数据库脚本与业务代码解耦，便于课程答辩时分别讲“工程实现”和“数据库设计”。

### 2.2 数据库建模合理

- `Route_POI(sequence_order)` 很好地表达了路线的顺序关系。
- `Route_Detail` / `POI_Detail` 把长文本拆出主表，符合冷热分离思路。
- `Route_Stats` / `POI_Stats` 视图能支撑统计型查询。

### 2.3 演示链路完整

- 可以初始化数据库
- 可以运行烟雾测试
- 可以启动桌面客户端
- 可以使用管理员账号走审核流
- 可以生成大规模数据并做 benchmark

## 3. 当前主要风险

### 3.1 客户端与服务层强耦合

当前 `client/api/local_api.py` 直接实例化 backend service，并没有通过 HTTP/RPC 解耦。这意味着：

- 客户端无法独立分发
- 多端接入能力弱
- 后续若要做 Web 端或移动端，需要额外补 API 层

### 3.2 资源与产物目录混杂

仓库中同时存在：

- 源码目录
- 图片资源目录
- 备份目录
- benchmark 输出目录

如果后续继续迭代，建议进一步规范：

- `image/` 保留长期资产
- `outputs/`、`backups/` 默认不入库或改为发布产物

### 3.3 部分界面文案存在乱码

从 `client/widgets/login_window.py`、`main_window.py` 等文件可见，部分中文字符串已有乱码迹象。这个问题会直接影响：

- 产品完成度
- 课堂演示观感
- 代码可维护性

建议优先统一源码编码为 UTF-8，并逐页校验 UI 文案。

## 4. 项目目录树

说明：

- 下方以“源码级完整结构”为主。
- 对于 `image/routes/` 这类包含大量重复资源文件的目录，采用折叠表示。
- `__pycache__`、临时缓存文件不作为核心架构的一部分展开。

```text
CityPulse/
├─ README.md                                      # 根文档：项目简介、快速开始、导航
├─ DBS2026.pdf                                    # 课程/答辩相关材料
├─ .gitignore                                     # Git 忽略规则
├─ .claude/                                       # 本地代理/辅助配置目录
├─ .vscode/                                       # IDE 本地配置目录
│
├─ backend/                                       # 本地 Python 服务层
│  ├─ README.md                                   # backend 模块说明
│  ├─ .env                                        # 本地数据库/地图配置
│  ├─ pyproject.toml                              # Python 包元数据
│  ├─ requirements.txt                            # backend 运行依赖
│  ├─ citywalk_backend/
│  │  ├─ __init__.py                              # 包入口
│  │  ├─ main.py                                  # backend 占位入口
│  │  ├─ core/
│  │  │  ├─ __init__.py
│  │  │  ├─ config.py                             # .env 配置加载
│  │  │  └─ security.py                           # 密码哈希/权限判断
│  │  ├─ db/
│  │  │  ├─ __init__.py
│  │  │  ├─ connection.py                         # PyMySQL 连接封装
│  │  │  └─ transaction.py                        # 事务上下文
│  │  ├─ models/
│  │  │  └─ __init__.py                           # 预留模型包
│  │  ├─ repositories/
│  │  │  ├─ __init__.py
│  │  │  ├─ city_repository.py                    # 城市查询
│  │  │  ├─ collection_repository.py              # 收藏相关 SQL
│  │  │  ├─ poi_repository.py                     # POI 查询/写入
│  │  │  ├─ review_repository.py                  # 评论查询/写入
│  │  │  ├─ route_repository.py                   # 路线、明细、浏览日志、审核
│  │  │  ├─ stats_repository.py                   # 排行/统计缓存
│  │  │  ├─ theme_repository.py                   # 主题维表访问
│  │  │  └─ user_repository.py                    # 用户查询/注册/头像更新
│  │  ├─ schemas/
│  │  │  ├─ __init__.py
│  │  │  ├─ poi_schema.py                         # POI 数据结构
│  │  │  ├─ route_schema.py                       # Route 数据结构
│  │  │  └─ user_schema.py                        # User 数据结构
│  │  └─ services/
│  │     ├─ __init__.py
│  │     ├─ auth_service.py                       # 登录/注册/角色校验
│  │     ├─ city_service.py                       # 城市聚合查询
│  │     ├─ collection_service.py                 # 收藏业务
│  │     ├─ poi_service.py                        # POI 搜索/补录
│  │     ├─ review_service.py                     # 评论业务
│  │     ├─ route_service.py                      # 路线浏览/创建/编辑/审核
│  │     ├─ stats_service.py                      # 排行与统计缓存刷新
│  │     └─ theme_service.py                      # 主题业务
│  └─ tests/
│     ├─ __init__.py
│     ├─ smoke_test_auth.py                       # 认证烟雾测试
│     ├─ smoke_test_db.py                         # 数据库连通性测试
│     ├─ smoke_test_repositories.py               # repository 层测试
│     ├─ smoke_test_route_transactions.py         # 事务/审核流测试
│     └─ smoke_test_services.py                   # service 层测试
│
├─ client/                                        # PyQt6 桌面客户端
│  ├─ README.md                                   # client 模块说明
│  ├─ __init__.py
│  ├─ main.py                                     # 客户端入口
│  ├─ style_loader.py                             # QSS 样式加载
│  ├─ filter_presets.py                           # 首页/探索页筛选预设
│  ├─ api/
│  │  ├─ __init__.py
│  │  └─ local_api.py                             # 本地 API 适配层
│  ├─ map/
│  │  ├─ __init__.py
│  │  └─ static_amap_provider.py                  # 地图静态提供器
│  ├─ resources/
│  │  ├─ .gitkeep
│  │  ├─ auth/
│  │  │  ├─ leaf_shadow.png                       # 登录页装饰资源
│  │  │  ├─ leaf_shadow_left.png
│  │  │  ├─ leaf_shadow_right.png
│  │  │  ├─ paper_texture.png
│  │  │  ├─ paper_texture.svg
│  │  │  └─ street_illustration.png              # 登录页主插图
│  │  ├─ avatars/
│  │  │  ├─ user_1_1781569322.jpg                # 本地头像资源
│  │  │  └─ user_3_1781623438.jpg
│  │  └─ map/
│  │     └─ amap_map.html                        # WebEngine 中的高德地图页
│  ├─ styles/
│  │  └─ app.qss                                  # 全局样式
│  └─ widgets/
│     ├─ __init__.py
│     ├─ amap_web_view.py                         # 高德地图封装
│     ├─ audit_page.py                            # 管理员审核页
│     ├─ auth_illustration_widget.py              # 登录插图组件
│     ├─ auth_title_bar.py                        # 登录窗口标题栏
│     ├─ collection_widget.py                     # 收藏列表组件
│     ├─ combo_box_utils.py                       # 下拉框辅助
│     ├─ explore_map_canvas.py                    # 回退地图画布
│     ├─ explore_map_view.py                      # 探索页地图视图
│     ├─ explore_page.py                          # 探索页
│     ├─ explore_utils.py                         # 探索页辅助函数
│     ├─ footstep_button.py                       # 自定义按钮
│     ├─ home_page.py                             # 首页
│     ├─ login_window.py                          # 登录/注册窗口
│     ├─ main_window.py                           # 主窗口
│     ├─ map_placeholder_widget.py                # 地图占位组件
│     ├─ menu_utils.py                            # 菜单辅助
│     ├─ profile_page.py                          # 个人页
│     ├─ publish_route_page.py                    # 路线发布页
│     ├─ register_dialog.py                       # 注册弹窗
│     ├─ rounded_image_widget.py                  # 圆角图片组件
│     ├─ route_detail_widget.py                   # 路线详情组件
│     ├─ route_list_widget.py                     # 路线列表组件
│     ├─ stats_widget.py                          # 统计组件
│     └─ themed_message_box.py                    # 自定义消息框
│
├─ database/                                      # 数据库结构与迁移
│  ├─ README.md                                   # database 模块说明
│  ├─ schema.sql                                  # 主表结构定义
│  ├─ indexes.sql                                 # 索引与唯一约束
│  ├─ views.sql                                   # 统计视图
│  ├─ seed.sql                                    # 核心样例数据
│  ├─ city_seed.sql                               # 城市主数据
│  ├─ queries.sql                                 # 查询样例
│  └─ migrations/
│     ├─ .gitkeep
│     ├─ README.md                                # 增量迁移规范
│     ├─ 001_add_user_avatar_url.sql
│     ├─ 002_simplify_user_roles.sql
│     ├─ 003_city_master_data.sql
│     ├─ 004_add_city_unique_constraint.sql
│     └─ 005_publish_route_extensions.sql
│
├─ scripts/                                       # 初始化/备份/压测/造数工具
│  ├─ README.md                                   # scripts 模块说明
│  ├─ backup_db.ps1                               # PowerShell 备份脚本
│  ├─ benchmark_index_comparison.py               # 索引效果对比
│  ├─ benchmark_queries.py                        # 查询压测
│  ├─ fill_route_placeholder_images.py            # 路线封面占位填充
│  ├─ generate_benchmark_data.py                  # 大规模造数脚本
│  ├─ init_db.sql                                 # 初始化数据库
│  ├─ reset_db.sql                                # 重置数据库
│  └─ update_demo_passwords.py                    # 演示账号密码统一
│
├─ docs/                                          # 说明文档与汇报材料
│  ├─ .gitkeep
│  ├─ citypulse_pyqt6_ui_architecture.md          # PyQt6 UI 架构说明
│  ├─ database_industrial_data_and_stress_plan.md # 工业级造数与压测计划
│  ├─ project_manual.md                           # 原始项目手册
│  ├─ project_structure_audit.md                  # 本文：项目审查与架构图
│  ├─ reproduction_guide.md                       # 复现指南
│  └─ demo_day_summary.md                         # 汇报总结稿
│
├─ image/                                         # 路线/POI 图片资产
│  ├─ pois/
│  │  └─ gugong.jpg 等资源                        # POI 静态图片
│  └─ routes/
│     └─ 大量 jpg/png 资源                         # 路线封面与占位图
│
├─ outputs/                                       # 运行产物目录
│  ├─ benchmarks/                                 # benchmark 输出
│  ├─ generated_data/                             # 造数结果 CSV/SQL
│  ├─ route_cover_backup_*.csv                    # 路线封面备份
│  └─ route_cover_fill_manifest_*.csv             # 封面填充清单
│
├─ backups/                                       # 数据库备份文件
│  └─ CityPulse_*.sql                             # mysqldump 结果
```

## 5. 核心文件说明

### 启动入口

- `client/main.py`：整个 GUI 的真实入口
- `backend/citywalk_backend/main.py`：当前只是占位，不承载服务监听
- `scripts/init_db.sql`：数据库初始化总入口

### 业务骨架

- `client/api/local_api.py`：连接 GUI 与 backend service 的关键桥梁
- `backend/citywalk_backend/services/route_service.py`：路线主业务核心
- `backend/citywalk_backend/repositories/route_repository.py`：路线 SQL 核心
- `database/schema.sql`：数据库设计的主文件

### 可演示能力

- `backend/tests/*.py`：运行级烟雾测试
- `scripts/benchmark_queries.py`：展示性能结果
- `scripts/generate_benchmark_data.py`：展示工程扩展性

## 6. 建议的下一步整理方向

1. 优先修复客户端乱码文案，保证答辩观感。
2. 把 `outputs/`、`backups/` 默认排除出版本控制。
3. 为 `client/resources/` 和 `image/` 制定统一资源管理规则。
4. 若准备继续扩展，新增 HTTP API 层以解耦客户端与 backend。
