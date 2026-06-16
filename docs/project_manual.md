# CITYWALK 城市文化探索与路线信息管理系统

---

## 一、系统简介

### 1.1 系统概述

CITYWALK 城市文化探索与路线信息管理系统是一个面向城市文化爱好者的信息管理平台。系统以**路线**为核心，整合**文化地点（POI）**和**用户评价**，为用户提供高质量的城市探索路线，同时支持路线编辑者创建和管理主题路线。

**系统定位**：精而专的路线展示和管理系统

**核心价值链**：路线规划者 → 创建优质路线 → 用户浏览收藏 → 产生热度数据 → 推荐优质内容

### 1.2 设计理念

- **聚焦核心**：3大功能模块，围绕路线展示和评价
- **清晰的数据设计**：10个核心实体 + 2个详情扩展表，关系明确
- **技术突破点**：路线-POI有序关联，地图可视化展现
- **可扩展性**：为二期功能留下扩展空间

---

## 二、系统功能架构

### 2.1 用户角色

| 用户角色       | 核心权限                              |
| -------------- | ------------------------------------- |
| **普通用户**   | 浏览路线、查看POI、评分评论、收藏路线 |
| **路线编辑者** | 创建/编辑路线、添加POI、上架下架路线  |
| **系统管理员** | 审核路线、删除违规内容、数据维护      |

---

### 2.2 核心功能模块

#### 模块 1：路线管理系统
- **创建路线**：设定路线名称、主题、描述、封面
- **编辑路线**：修改基本信息，调整POI顺序
- **路线发布**：提交审核 → 管理员审核 → 上线
- **路线下架**：编辑者或管理员可下架路线

#### 模块 2：POI 及路线地点关联
- **POI基础库管理**：地点名、坐标、描述、分类
- **路线-POI关联**：一条路线包含多个POI，需要保存顺序、方向、段间距离
- **POI搜索**：按城市、分类、名称查询

#### 模块 3：用户评价体系
- **路线评分评论**：用户对整条路线的评价（不是单个POI）
- **用户收藏**：用户收藏喜爱的路线
- **热度统计**：基于浏览量、收藏数、评分计算路线热度

---

### 2.3 前端展示重点

#### 技术难点 A：路线在地图上的可视化
- 问题：如何存储和展示路线的地理轨迹？
- 方案：保存路线中每个POI的坐标，在地图上绘制连线
- 数据表支持：`Route_POI` 表需记录POI顺序

#### 技术难点 B：路线详情页的信息展现
- 路线基本信息（名称、主题、描述）
- POI列表（按顺序展示，含位置、描述、过路时间）
- 用户评价（评分分布、评论列表）
- 交互功能（收藏、分享、地图预览）

---

## 三、核心业务流程

### 3.1 路线浏览流程（用户端）

```
1. 用户打开系统
   ↓
2. 浏览路线列表（按热度、时间排序）
   ↓
3. 点击某条路线查看详情
   ↓
4. 显示：
   - 路线基本信息
   - 地图上的POI序列
   - 每个POI的详细介绍
   - 他人评价
   ↓
5. 用户可选择：
   - 收藏路线
   - 发表评价
   - 分享路线
```

### 3.2 路线创建流程（编辑者端）

```
1. 编辑者登录
   ↓
2. 创建新路线 → 输入基本信息
   ↓
3. 选择/创建POI → 添加到路线
   ↓
4. 调整POI顺序、输入段间说明
   ↓
5. 保存为草稿 / 提交审核
   ↓
6. 管理员审核 → 批准/驳回
   ↓
7. 批准后路线上线，用户可浏览
```

### 3.3 数据统计流程

```
系统定期统计：
- 每条路线的 view_count（浏览量，由 Route_View_Log 浏览记录统计得到）
- 每条路线的 collect_count（收藏数）
- 每个POI的 visit_count（被访问次数）
- 平均评分 avg_rating

根据以上数据生成：
- 热门路线排行
- 热门地点排行
- 用户活跃度分析
```

---

## 四、数据库设计

### 4.1 核心实体及属性

#### 实体 1：用户（User）

| 属性          | 类型                            | 说明                 |
| ------------- | ------------------------------- | -------------------- |
| user_id       | INT                             | 用户编号（主键）     |
| username      | VARCHAR(50)                     | 用户名（唯一）       |
| password      | VARCHAR(255)                    | 登录密码（加密存储） |
| phone_number  | VARCHAR(100)                    | 手机号（唯一）       |
| avatar_url    | VARCHAR(255)                    | 用户头像路径/URL     |
| role          | ENUM('user', 'editor', 'admin') | 用户角色             |
| register_time | TIMESTAMP                       | 注册时间             |
| last_login    | TIMESTAMP                       | 最后登录时间         |

**说明**：用户头像采用外置存储，User表仅保存 `avatar_url`。本地资源建议统一放在 `/image/avatars/` 下，例如 `/image/avatars/alice.png`。

---

#### 实体 2：路线（Route）

| 属性               | 类型                                              | 说明                       |
| ------------------ | ------------------------------------------------- | -------------------------- |
| route_id           | INT                                               | 路线编号（主键）           |
| route_name         | VARCHAR(100)                                      | 路线名称                   |
| theme_id           | INT                                               | 主题ID（外键指向Theme表）✨ |
| city_id            | INT                                               | 城市ID（外键指向City表）✨  |
| description        | TEXT                                              | 路线描述                   |
| cover_image_url    | VARCHAR(255)                                      | 路线封面图片路径/URL       |
| creator_id         | INT                                               | 创建者ID（外键）           |
| status             | ENUM('draft', 'pending', 'published', 'archived') | 路线状态                   |
| create_time        | TIMESTAMP                                         | 创建时间                   |
| update_time        | TIMESTAMP                                         | 更新时间                   |
| total_distance     | DECIMAL(8,2)                                      | 总距离（单位：km）         |
| estimated_duration | INT                                               | 预计耗时（单位：分钟）     |

**设计要点**（3NF优化）：
- `status` 字段区分草稿、待审核、已发布、已下架
- ✨ `theme_id` 和 `city_id` 改为外键，指向维度表
- ✨ 图片采用外置存储，Route表仅保存 `cover_image_url`，避免把图片二进制写入数据库
- ✨ 删除衍生数据：`view_count`, `collect_count`, `avg_rating` → 通过视图计算
- 统计数据通过 `Route_Stats` 视图动态计算，确保数据一致性

---

#### 实体 2.1：路线详情（Route_Detail）✨ 新增

| 属性                | 类型      | 说明                 |
| ------------------- | --------- | -------------------- |
| route_id            | INT       | 路线ID（主键，外键） |
| detail_description  | LONGTEXT  | 路线长文本详情       |
| cultural_background | TEXT      | 文化背景说明         |
| tips                | TEXT      | 游览建议             |
| created_at          | TIMESTAMP | 创建时间             |
| updated_at          | TIMESTAMP | 更新时间             |

**设计说明**：
- ✨ 将低频访问的长文本从 Route 主表拆出，列表页只读取主表短字段
- 路线详情页再按需读取 Route_Detail，减少常规列表查询的数据读取量
- 与 Route 为 1:1 关系，`route_id` 同时作为主键和外键

#### 实体 3：兴趣点（POI）

| 属性        | 类型          | 说明                          |
| ----------- | ------------- | ----------------------------- |
| poi_id      | INT           | 兴趣点编号（主键）            |
| poi_name    | VARCHAR(100)  | 地点名称                      |
| category_id | INT           | 分类ID（外键指向Category表）✨ |
| city_id     | INT           | 城市ID（外键指向City表）✨     |
| address     | VARCHAR(200)  | 详细地址                      |
| latitude    | DECIMAL(10,8) | 纬度                          |
| longitude   | DECIMAL(11,8) | 经度                          |
| description | TEXT          | 地点描述（包含文化故事）      |
| image_url   | VARCHAR(255)  | POI图片路径/URL               |

**设计要点**（3NF优化）：
- 经纬度用DECIMAL存储，精度足以支持地图展示
- `description` 融合了文化故事信息
- ✨ 图片采用外置存储，POI表仅保存 `image_url`
- ✨ `category_id` 和 `city_id` 改为外键，指向维度表
- ✨ 删除衍生数据：`visit_count` → 通过 `POI_Stats` 视图计算
- 坐标应为唯一约束（同一地点不应重复）

---

#### 实体 3.1：兴趣点详情（POI_Detail）✨ 新增

| 属性           | 类型         | 说明                 |
| -------------- | ------------ | -------------------- |
| poi_id         | INT          | POI ID（主键，外键） |
| cultural_story | LONGTEXT     | 文化故事长文本       |
| visit_tips     | TEXT         | 参观建议             |
| opening_hours  | VARCHAR(100) | 开放时间             |
| created_at     | TIMESTAMP    | 创建时间             |
| updated_at     | TIMESTAMP    | 更新时间             |

**设计说明**：
- ✨ 将文化故事、参观提示等长文本从 POI 主表拆出
- POI搜索和地图标记只读取主表，详情页再读取 POI_Detail
- 与 POI 为 1:1 关系，`poi_id` 同时作为主键和外键

#### 实体 7：主题维度表（Theme）✨ 新增

| 属性              | 类型         | 说明                   |
| ----------------- | ------------ | ---------------------- |
| theme_id          | INT          | 主题编号（主键，自增） |
| theme_name        | VARCHAR(50)  | 主题名称（唯一）       |
| theme_description | VARCHAR(200) | 主题描述               |
| created_at        | TIMESTAMP    | 创建时间               |

**设计说明**：
- ✨ 新增维度表，标准化theme数据
- 消除Route表中theme的重复数据
- 便于添加新主题和扩展主题信息
- 样本数据：红色文化、建筑探索、美食文化、文艺创意、自然生态

---

#### 实体 8：分类维度表（Category）✨ 新增

| 属性                 | 类型         | 说明                     |
| -------------------- | ------------ | ------------------------ |
| category_id          | INT          | 分类编号（主键，自增）   |
| category_name        | VARCHAR(50)  | 分类名称（唯一）         |
| category_description | VARCHAR(200) | 分类描述                 |
| icon_path            | VARCHAR(255) | 图标路径（用于前端展示） |
| created_at           | TIMESTAMP    | 创建时间                 |

**设计说明**：
- ✨ 新增维度表，标准化category数据
- 消除POI表中category的重复数据
- 支持前端通过icon展示分类
- 样本数据：博物馆、古建筑、街区、餐厅、公园、纪念地

---

#### 实体 9：城市维度表（City）✨ 新增

| 属性        | 类型          | 说明                   |
| ----------- | ------------- | ---------------------- |
| city_id     | INT           | 城市编号（主键，自增） |
| city_name   | VARCHAR(50)   | 城市名称（唯一）       |
| province    | VARCHAR(50)   | 所属省份               |
| region      | VARCHAR(50)   | 地区代码               |
| latitude    | DECIMAL(10,8) | 城市中心纬度           |
| longitude   | DECIMAL(11,8) | 城市中心经度           |
| description | TEXT          | 城市描述               |
| created_at  | TIMESTAMP     | 创建时间               |

**设计说明**：
- ✨ 新增维度表，统一管理城市数据
- 消除Route表和POI表中city的冗余
- 支持城市级的统计分析
- 样本数据：北京、上海、杭州等

---

#### 实体 4：路线-POI关联表（Route_POI）

| 属性             | 类型         | 说明                                 |
| ---------------- | ------------ | ------------------------------------ |
| route_poi_id     | INT          | 关联编号（主键）                     |
| route_id         | INT          | 路线ID（外键）                       |
| poi_id           | INT          | POI ID（外键）                       |
| sequence_order   | INT          | 在路线中的顺序                       |
| segment_distance | DECIMAL(8,2) | 前一个POI到本POI的距离（km）         |
| estimated_time   | INT          | 从前一个POI到本POI的预计时间（分钟） |
| note             | TEXT         | 该POI在本路线中的特别说明            |

**设计要点**：
- **核心创新**：用`sequence_order`明确POI在路线中的顺序
- 同一条路线允许同一POI出现多次，适配起点和终点相同的环线场景
- 唯一约束应设置为 `(route_id, sequence_order)`，而不是 `(route_id, poi_id)`
- `segment_distance` 和 `estimated_time` 用于优化路线展示
- `note` 允许不同路线中同一POI有不同的描述

---

#### 实体 5：路线评价（Review）

| 属性        | 类型         | 说明             |
| ----------- | ------------ | ---------------- |
| review_id   | INT          | 评论编号（主键） |
| route_id    | INT          | 路线ID（外键）   |
| user_id     | INT          | 用户ID（外键）   |
| rating      | DECIMAL(2,1) | 评分（0-5）      |
| comment     | TEXT         | 评论内容         |
| review_time | TIMESTAMP    | 评论时间         |

**说明**（3NF优化）：
- 评价对象是整条路线，而不是单个POI
- ✨ 新增唯一约束：`UNIQUE KEY (user_id, route_id)` - 防止用户对同一路线重复评价

---

#### 实体 6：用户收藏（User_Collection）

| 属性          | 类型      | 说明             |
| ------------- | --------- | ---------------- |
| collection_id | INT       | 收藏编号（主键） |
| user_id       | INT       | 用户ID（外键）   |
| route_id      | INT       | 路线ID（外键）   |
| collect_time  | TIMESTAMP | 收藏时间         |

**设计要点**（3NF优化）：
- 用于统计收藏数，支持用户查看"我的收藏"功能
- ✨ 新增唯一约束：`UNIQUE KEY (user_id, route_id)` - 防止重复收藏同一路线

---

#### 实体 10：路线浏览记录（Route_View_Log）✨ 新增

| 属性       | 类型        | 说明                                   |
| ---------- | ----------- | -------------------------------------- |
| view_id    | BIGINT      | 浏览记录编号（联合主键组成部分，自增） |
| route_id   | INT         | 被浏览路线ID（逻辑外键）               |
| user_id    | INT         | 浏览用户ID（逻辑外键，可为空）         |
| ip_address | VARCHAR(45) | 访问IP地址，兼容IPv4和IPv6             |
| view_time  | DATETIME    | 浏览时间（联合主键组成部分，分区键）   |

**设计说明**：
- ✨ 将“浏览路线”建模为独立用户行为记录，而不是把 `view_count` 直接存入 Route 表
- 支持匿名用户浏览，因此 `user_id` 可为空
- `view_count` 通过统计视图动态计算，既能满足热度排序需求，又避免在 Route 表中保存衍生字段
- ✨ Route_View_Log 属于高频写入日志表，按 `view_time` 做 RANGE 分区，降低历史日志对近期查询的影响
- MySQL 分区表对外键存在限制，因此浏览日志采用逻辑引用方式保存 `route_id`、`user_id`，由业务逻辑保证引用有效
- 后续可扩展用户行为分析，例如路线访问趋势、热门城市、用户活跃度等

### 4.2 核心实体关系设计

#### 关系总览（3NF优化版）

```
User (1) ──创建── (N) Route ──属于── Theme
         ├─评价→ (N) Review          └──属于── City
         └─收藏→ (N) User_Collection    ├─包含── (N) Route_POI
                                       ├─评价← (N) Review
                                       ├─收藏← (N) User_Collection
                                       └─浏览← (N) Route_View_Log

POI ──属于── Category
    ──属于── City
    ──被包含← (N) Route_POI
```

**关键设计说明**（3NF优化）：
- **User-Route**（1:N）：一个用户可创建多条路线
- **Route-Theme**（N:1）✨：多条路线属于同一主题（消除重复）
- **Route-City**（N:1）✨：多条路线可在同一城市（消除重复）
- **Route-POI**（M:N）：通过`Route_POI`中间表实现，**且有序**
- **Route-Route_Detail**（1:1）✨：路线长文本详情拆分存储
- **Route-Review**（1:N）：一条路线可有多个评价，**唯一约束** `(user_id, route_id)`
- **Route-User_Collection**（N:N）：多个用户可收藏同一路线，**唯一约束** `(user_id, route_id)`
- **Route-Route_View_Log**（1:N）✨：一条路线可产生多条浏览记录，通过日志统计浏览量
- **POI-Category**（N:1）✨：多个POI属于同一分类（消除重复）
- **POI-City**（N:1）✨：多个POI可在同一城市（消除重复）
- **POI-POI_Detail**（1:1）✨：POI文化故事等长文本拆分存储

#### 核心创新

路线的**有序关联**设计是本系统的重要特色：
- `Route_POI` 表通过 `sequence_order` 字段明确POI在路线中的顺序
- 这样可以精确表示路线的地理轨迹，便于地图展示
- 支持路线编辑时调整POI顺序
- 支持同一POI在同一路线中多次出现，例如环线起点和终点相同

**3NF优化的价值**：
- ✨ 通过维度表（Theme、Category、City）消除数据冗余
- ✨ 删除衍生数据（view_count、collect_count、avg_rating、visit_count），其中 view_count 由 Route_View_Log 统计得到
- ✨ 通过视图和查询动态计算统计数据，确保数据一致性
- ✨ 图片外置存储，数据库只保存URL或路径
- ✨ Route_Detail、POI_Detail 拆分长文本，降低列表查询负担
- ✨ 提高数据完整性和可维护性

---

## 五、数据库设计亮点（3NF优化）

### 5.0 关键优化：衍生数据与统计视图 ✨

**原问题**：Route表中包含衍生字段 `view_count`, `collect_count`, `avg_rating`，违反3NF

**优化方案**：使用SQL视图动态计算统计数据

#### Route_Stats 视图（替代Route表中的统计字段）

```sql
CREATE VIEW Route_Stats AS
SELECT 
    r.route_id,
    r.route_name,
    COUNT(DISTINCT rvl.view_id) AS view_count,
    COUNT(DISTINCT uc.collection_id) AS collect_count,
    COUNT(DISTINCT rev.review_id) AS review_count,
    COALESCE(AVG(rev.rating), 0) AS avg_rating,
    COALESCE(MIN(rev.rating), 0) AS min_rating,
    COALESCE(MAX(rev.rating), 0) AS max_rating
FROM Route r
LEFT JOIN Route_View_Log rvl ON r.route_id = rvl.route_id
LEFT JOIN User_Collection uc ON r.route_id = uc.route_id
LEFT JOIN Review rev ON r.route_id = rev.route_id
GROUP BY r.route_id;
```

**使用场景**：
```sql
-- 查询热门路线排行（替代原来的 ORDER BY view_count DESC）
SELECT 
    r.route_id,
    r.route_name,
    t.theme_name,
    c.city_name,
    rs.view_count,
    rs.collect_count,
    rs.avg_rating
FROM Route r
JOIN Theme t ON r.theme_id = t.theme_id
JOIN City c ON r.city_id = c.city_id
JOIN Route_Stats rs ON r.route_id = rs.route_id
WHERE r.status = 'published'
ORDER BY rs.view_count DESC, rs.avg_rating DESC, rs.collect_count DESC
LIMIT 10;
```

#### POI_Stats 视图（替代POI表中的visit_count）

```sql
CREATE VIEW POI_Stats AS
SELECT 
    p.poi_id,
    p.poi_name,
    COUNT(DISTINCT rp.route_id) AS route_count,
    COUNT(DISTINCT rp.route_id) AS visit_count
FROM POI p
LEFT JOIN Route_POI rp ON p.poi_id = rp.poi_id
GROUP BY p.poi_id;
```

**效果**：
- ✨ 满足第三范式，消除衍生数据
- ✨ 统计数据实时计算，永远保持一致
- ✨ 新增评价或收藏时自动反映在视图中，无需手工更新

---

### 5.0.1 索引设计与查询方式说明

本项目使用 MySQL InnoDB 存储引擎。显式创建的主键索引、唯一索引、普通索引均为 **B+ 树索引**。B+ 树适合本系统中的范围查询、排序查询和联合条件查询，例如：

- `Route(city_id, status)`：支持按城市和发布状态筛选路线
- `Route(theme_id, status)`：支持按主题和发布状态筛选路线
- `POI(city_id, category_id)`：支持按城市查询，以及按城市+分类联合查询
- `POI(category_id)`：支持只按分类查询POI
- `Route_POI(route_id, sequence_order)`：支持按路线读取有序POI序列
- `Review(route_id, review_time)`：支持读取某路线评论并按时间排序
- `Route_View_Log(route_id, view_time)`：支持统计某路线在时间范围内的浏览量

对于纯等值查询，例如按用户名、手机号、主键ID查询，B+树索引同样可以高效支持。InnoDB 可能通过自适应哈希索引（Adaptive Hash Index）对高频等值访问进行内部优化，但本项目不手动创建 HASH 索引。

---

### 5.0.2 数据存放位置与冷热数据分离

本系统按照数据访问频率和数据类型做以下区分：

1. **核心业务表**：`User`、`Route`、`POI`、`Route_POI`、`Review`、`User_Collection` 等表使用 InnoDB 常规存储，保证事务一致性和主外键关系。
2. **高频日志表**：`Route_View_Log` 属于持续增长的浏览日志表，按 `view_time` 做 RANGE 分区，便于近期浏览统计和历史日志管理。
3. **图片资源**：路线封面、POI图片、用户头像、分类图标不以二进制形式存入数据库，而是外置存放在文件目录或对象存储中，数据库仅保存 `cover_image_url`、`image_url`、`avatar_url`、`icon_path`。本地开发环境约定使用项目根目录下的 `/image/routes/`、`/image/pois/`、`/image/avatars/` 等目录。
4. **长文本详情**：`Route_Detail`、`POI_Detail` 存放低频访问的长文本内容，列表页只读取主表短字段，详情页再读取详情表。

这种设计可以减少常规列表查询的数据读取量，同时为日志数据扩展和图片资源管理留下空间。

---

### 5.1 路线顺序的精准表示

**需求**：如何在数据库中精确表示"路线中的POI按特定顺序展示"？

**解决方案**：
```sql
-- Route_POI 关联表中的关键字段
route_id, poi_id, sequence_order, segment_distance, estimated_time

-- 同一条路线允许同一POI重复出现，只要求sequence_order不重复
UNIQUE KEY (route_id, sequence_order)

-- 查询某路线的POI序列
SELECT poi.poi_name, poi.latitude, poi.longitude, rop.sequence_order, rop.segment_distance
FROM Route_POI rop
JOIN POI poi ON rop.poi_id = poi.poi_id
WHERE rop.route_id = ?
ORDER BY rop.sequence_order ASC;
```

这样可以清晰地表示路线的地理轨迹。

---

### 5.2 路线生命周期管理

**设计方案**：

路线通过 `status` 字段管理生命周期：
- `draft`：编辑者保存的草稿
- `pending`：等待管理员审核
- `published`：已上线，用户可浏览
- `archived`：已下架

这种设计支持完整的内容审核流程和生命周期管理。

---

### 5.3 热度计算与推荐支持

系统记录路线的关键指标：
- `view_count`：浏览量，由 `Route_View_Log` 统计得到
- `collect_count`：收藏数，由 `User_Collection` 统计得到
- `avg_rating`：平均评分，由 `Review` 统计得到

基于这些指标可以计算热度分数：
```sql
SELECT 
    r.route_id, 
    r.route_name,
    rs.view_count * 0.3 + rs.collect_count * 0.5 + (rs.avg_rating * 100) * 0.2 AS popularity_score
FROM Route r
JOIN Route_Stats rs ON r.route_id = rs.route_id
WHERE r.status = 'published'
ORDER BY popularity_score DESC;
```

这样可以实现热门路线推荐和排序。

---

## 六、C/S架构实现方向

### 6.1 总体架构

本项目采用 **C/S 架构**：

- **Client**：Python + PyQt6，负责桌面端界面展示、用户交互和地图可视化
- **Server**：Python 服务端模块，负责业务逻辑、权限判断、事务处理和数据库访问封装
- **Database**：MySQL / CityPulse，负责核心数据存储、约束、索引、视图和统计查询

客户端不直接拼接复杂SQL，而是通过服务端模块调用业务接口。服务端模块内部划分为：

- `repositories`：负责执行SQL和读取数据库结果
- `services`：负责业务规则、权限控制和事务边界
- `schemas`：负责服务端和客户端之间传递的数据结构
- `db`：负责数据库连接、游标管理和事务封装
- `core`：负责配置、密码校验和角色判断

这种设计既符合C/S课程设计要求，又能保持数据库访问逻辑清晰可维护。

---

## 七、客户端实现方向

### 7.1 核心窗口

1. **路线列表窗口**
   - 显示所有已发布的路线
   - 支持按热度、时间、主题排序
   - 每个路线卡片显示：名称、主题、城市、评分、收藏数

2. **路线详情窗口**（技术重点）
   - 左侧：地图组件（显示POI位置和连线）
   - 右侧：路线信息栏
     - 基本信息（名称、描述、总距离、耗时）
     - POI列表（可点击高亮地图）
     - 用户评价（评分分布、评论）

3. **路线编辑窗口**（编辑者）
   - 路线基本信息编辑
   - POI拖拽排序
   - POI搜索和添加
   - 段间说明编辑

4. **我的收藏窗口**
   - 显示用户收藏的所有路线
   - 支持取消收藏

### 7.2 地图集成方案

**推荐技术栈**：
- PyQt6 WebEngine 内嵌地图页面，地图层可采用 Leaflet + OpenStreetMap
- 根据 Route_POI 表中的坐标和顺序，在地图上：
  1. 标记每个POI的位置
  2. 按 sequence_order 连接POI，绘制路线轨迹
  3. 支持点击POI标记，在右侧显示详情

---

## 八、项目实施计划

### 8.1 数据库阶段

1. ✅ 需求分析与数据库设计（本文档）
2. ✅ 绘制ER图
3. ✅ 编写SQL建表脚本
4. ✅ 设计索引和视图优化查询

### 8.2 服务端模块阶段（C/S）

5. ✅ 数据库连接与事务封装
6. 📋 用户认证服务
7. 📋 路线管理服务（CRUD + 审核）
8. ✅ POI查询服务
9. ✅ 评价、收藏和统计服务

### 8.3 客户端阶段（PyQt6）

10. 📋 UI框架搭建
11. 📋 主窗口和页面切换结构
12. 📋 地图集成（重点）
13. 📋 各窗口功能实现
14. 📋 响应式设计

### 8.4 测试与优化

15. 📋 单元测试
16. 📋 集成测试
17. 📋 性能优化

---

## 九、系统的现实价值与课程价值

### 8.1 现实价值

✅ **切实可用**
- 用户可真实浏览和收藏城市文化路线
- 编辑者可创建和管理优质路线
- 管理员可维护平台内容质量

✅ **服务大众**
- 对喜爱城市文化探索的用户有实际帮助
- 可为文旅部门提供数据支持
- 路线和POI数据可持续积累

### 8.2 课程价值（数据库重心）

✅ **数据库设计的完整性**
- 清晰的实体定义和关系
- 有序关联表（Route_POI）的设计
- 合理的主外键设计

✅ **查询的多样性**（3NF优化后）
```sql
-- 典型查询场景

-- 1. 查询某路线的完整POI序列（含主题和城市）
SELECT 
    r.route_id,
    r.route_name,
    t.theme_name,
    c.city_name,
    p.poi_id,
    p.poi_name,
    cat.category_name,
    rop.sequence_order,
    rop.segment_distance,
    rop.estimated_time
FROM Route r
JOIN Theme t ON r.theme_id = t.theme_id
JOIN City c ON r.city_id = c.city_id
JOIN Route_POI rop ON r.route_id = rop.route_id
JOIN POI p ON rop.poi_id = p.poi_id
JOIN Category cat ON p.category_id = cat.category_id
WHERE r.route_id = ? AND r.status = 'published'
ORDER BY rop.sequence_order ASC;

-- 2. 查询热门路线排行（通过Route_Stats视图）
SELECT r.*, t.theme_name, c.city_name, rs.view_count, rs.collect_count, rs.avg_rating
FROM Route r
JOIN Theme t ON r.theme_id = t.theme_id
JOIN City c ON r.city_id = c.city_id
JOIN Route_Stats rs ON r.route_id = rs.route_id
WHERE r.status = 'published'
ORDER BY rs.view_count DESC, rs.avg_rating DESC, rs.collect_count DESC
LIMIT 10;

-- 3. 计算某路线的平均评分（确保一致性）
SELECT AVG(rating) FROM Review WHERE route_id = ?;

-- 4. 用户收藏的所有路线（含维度信息）
SELECT r.*, t.theme_name, c.city_name, rs.avg_rating
FROM Route r 
JOIN Theme t ON r.theme_id = t.theme_id
JOIN City c ON r.city_id = c.city_id
JOIN User_Collection uc ON r.route_id = uc.route_id
LEFT JOIN Route_Stats rs ON r.route_id = rs.route_id
WHERE uc.user_id = ? AND r.status = 'published';

-- 5. 统计某POI在哪些路线中出现（含详细信息）
SELECT 
    r.route_id,
    r.route_name,
    t.theme_name,
    c.city_name,
    rop.sequence_order,
    rop.segment_distance
FROM Route r 
JOIN Theme t ON r.theme_id = t.theme_id
JOIN City c ON r.city_id = c.city_id
JOIN Route_POI rop ON r.route_id = rop.route_id 
WHERE rop.poi_id = ? AND r.status = 'published'
ORDER BY r.route_id, rop.sequence_order;

-- 6. 查询某城市的所有分类POI（新增）
SELECT 
    cat.category_name,
    COUNT(p.poi_id) as poi_count
FROM POI p
JOIN Category cat ON p.category_id = cat.category_id
JOIN City c ON p.city_id = c.city_id
WHERE c.city_id = ?
GROUP BY cat.category_id
ORDER BY poi_count DESC;
```

✅ **数据可视化的可能性**
- 路线在地图上的可视化（前端展示）
- 热度分析图表
- 用户行为分析

---

## 十、后续扩展方向（二期功能）

如果项目做得好，可考虑添加：

1. **打卡功能** → 用户沿着路线打卡，记录探索足迹
2. **用户社交** → 用户关注、点赞路线、留言互动
3. **无障碍信息** → 为每个POI标注无障碍设施
4. **推荐系统** → 基于用户行为推荐路线
5. **活动组织** → 基于路线组织团队探索活动

---

## 十一、总结

通过**精简功能、聚焦核心、明确突破点、满足范式要求**，本方案优化为：

- ✨ **概念清晰**：10个核心实体（含3个维度表和1个浏览记录表）+ 2个详情扩展表，功能一目了然
- 🎯 **设计精妙**：Route_POI有序关联表 + 维度表标准化 + 统计视图
- 📊 **课程价值高**：
  - 满足第三范式（3NF）要求
  - 消除数据冗余和衍生数据
  - 提高数据完整性和一致性
  - 数据库设计完整，查询场景丰富
- 🗺️ **前端可行**：路线-地图集成是明确的技术突破
- 🚀 **易于迭代**：二期功能扩展空间大
- ✅ **范式达成**：所有表均满足3NF

**3NF优化亮点**：
- 新增Theme、Category、City维度表，消除字符串重复
- 新增Route_View_Log浏览记录表，将浏览量建模为可统计的用户行为
- 新增Route_Detail、POI_Detail详情扩展表，实现长文本冷热数据分离
- 删除衍生字段（view_count、collect_count、avg_rating、visit_count）
- 通过Route_Stats和POI_Stats视图实现统计数据的动态计算
- 添加唯一约束确保Review和User_Collection的数据完整性

**时间投入分配建议**：
- 数据库设计与实现：30%
- 服务端模块开发：30%
- PyQt6客户端与地图集成：35%
- 测试与优化：5%

这个版本既满足了"信息管理系统"的基本要求，又通过精妙的数据库设计（3NF）、地图展示和统计视图突出了技术亮点，是一个兼具理论完整性、范式合规性和实践可行性的优秀方案。
