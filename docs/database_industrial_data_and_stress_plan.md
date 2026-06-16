# CityPulse 工业级数据填充与数据库压测实施方案

## 1. 目标与适用范围

本文档面向数据库课程期末大作业，目标不是把系统做成“互联网生产环境”，而是把当前 `CityPulse / CITYWALK` 从演示级样例库提升到：

1. 数据规模看起来接近真实中型城市文旅/CityWalk 业务。
2. 数据生成过程可复现、可批量化、可解释。
3. 压测过程有指标、有对照、有 `EXPLAIN`/`EXPLAIN ANALYZE` 证据。
4. 方案与当前项目现有 MySQL 8.0 表结构一致，能直接落地。

当前项目中的对应关系如下：

- `User` 对应“用户表”
- `City` 对应“City_Hub / 城市与行政区划主表”
- `POI` 对应“POI_Point”
- `Route` + `Route_POI` 对应“Route_Master / 多节点路线”
- `Review` 对应“Route_Comment / 路线评论”

## 2. 答辩推荐的数据量级规划

### 2.1 推荐采用“三档数据量”展示

为方便答辩，建议不要只准备一个数据量，而是准备三档：

| 档位 | 用途 | 特征 |
| --- | --- | --- |
| 基线档 | 功能演示 | 证明系统可运行 |
| 答辩档 | 课程展示主档 | 看起来不像玩具，能做性能测试 |
| 压测档 | 性能上限测试 | 用于体现索引与优化效果 |

### 2.2 各核心表推荐行数

#### 1. `User`

- 基线档：`5,000 ~ 20,000`
- 答辩档：`50,000 ~ 150,000`
- 压测档：`300,000 ~ 1,000,000`

推荐答辩目标：`100,000`

原因：

- CityWalk/文旅类系统天然是“读多写少”，用户规模应明显大于路线创作者规模。
- 10 万用户足以支撑后续收藏、评论、浏览日志的放大。
- 对 MySQL 单机本地压测来说，10 万用户不会过重，但已经足以脱离“样例库”观感。

#### 2. `City` / `City_Hub`

- 如果只保留城市主表：`30 ~ 80`
- 如果扩展到“城市 + 区县/行政区”：`200 ~ 600`

推荐答辩目标：

- `City` 主表：`40 ~ 60`
- 新增 `District` 或 `City_District` 维表：`250 ~ 400`

原因：

- 城市/行政区划是典型维表，不需要靠“百万级”体现价值。
- 真正重要的是完整性和可筛选性，不是行数本身。
- 你可以把“主业务城市聚焦合肥，同时维表覆盖全国主要城市 + 行政区”作为答辩表述，这样更合理。

#### 3. `POI`

- 基线档：`5,000 ~ 15,000`
- 答辩档：`30,000 ~ 100,000`
- 压测档：`150,000 ~ 500,000`

推荐答辩目标：`50,000`

原因：

- 一个中型城市加上“文旅、街区、公园、餐饮、纪念地、博物馆”等分类后，5 万级 POI 非常适合展示检索、筛选和空间分布。
- POI 是路线拼装和地图展示的基础，量级必须显著高于路线数。
- 5 万行配合联合索引已经可以明显看出“有无索引”的延迟差异。

#### 4. `Route` / `Route_Master`

- 基线档：`2,000 ~ 5,000`
- 答辩档：`10,000 ~ 30,000`
- 压测档：`50,000 ~ 200,000`

推荐答辩目标：`20,000`

原因：

- 路线是高价值内容，不应多到接近 POI 数量。
- 一条路线通常由 `4 ~ 12` 个 POI 组成，因此 `20,000` 条路线会把 `Route_POI` 拉到 `8 ~ 20` 万行，足够形成真实连接表压力。
- `Route` 规模到 2 万时，列表页筛选、详情页联表、热门排行都已经有明显查询负载。

#### 5. `Review` / `Route_Comment`

- 基线档：`20,000 ~ 50,000`
- 答辩档：`100,000 ~ 500,000`
- 压测档：`1,000,000+`

推荐答辩目标：`200,000`

原因：

- 评论表是典型高增长事实表。
- 平均每条发布路线 `8 ~ 15` 条评论就能达到 16 万到 30 万级别，符合业务直觉。
- 该表很适合演示：
  - `route_id + review_time` 索引的排序收益
  - `AVG(rating)` 聚合的性能变化
  - 视图/汇总表优化前后的查询差异

### 2.3 建议一起放大的关联表

如果只放大 5 张主表，压测会不够真实。建议同时准备：

| 表 | 推荐答辩量级 | 说明 |
| --- | --- | --- |
| `Route_POI` | `120,000 ~ 240,000` | 2 万路线，每条 6~12 个节点 |
| `User_Collection` | `200,000 ~ 600,000` | 收藏行为放大后更像真实系统 |
| `Route_View_Log` | `2,000,000 ~ 10,000,000` | 最适合做高频日志压测 |
| `Route_Detail` | 与 `Route` 同量级 | 1:1 扩展表 |
| `POI_Detail` | 与 `POI` 同量级或 60% 覆盖 | 便于演示冷热数据分离 |

### 2.4 推荐最终答辩数据包

建议你最终答辩时使用这一档：

- `User`: `100,000`
- `City`: `50`
- `District`（建议新增）: `300`
- `POI`: `50,000`
- `Route`: `20,000`
- `Route_POI`: `180,000`
- `Review`: `200,000`
- `User_Collection`: `300,000`
- `Route_View_Log`: `3,000,000`

这一组数据量已经足以让老师认可“不是玩具”，同时单机 MySQL 8.0 在合理索引下也能跑得动。

## 3. 建议补充的答辩型结构优化

当前项目的标准化设计已经比较清晰，但为了支撑“首页复合筛选”和“压测亮点”，建议额外增加两类表。

### 3.1 行政区划扩展表

建议新增：

```sql
CREATE TABLE `District` (
    `district_id` INT NOT NULL AUTO_INCREMENT,
    `city_id` INT NOT NULL,
    `district_name` VARCHAR(50) NOT NULL,
    `adcode` VARCHAR(20) NULL,
    `latitude` DECIMAL(10,8) NOT NULL,
    `longitude` DECIMAL(11,8) NOT NULL,
    PRIMARY KEY (`district_id`),
    KEY `idx_district_city_name` (`city_id`, `district_name`)
);
```

用途：

- 让“City_Hub”不再只是几十行主城表。
- POI 生成时可分布到不同行政区，更像真实城市。

### 3.2 路线检索事实表

当前项目中“树荫率 > 70% 且耗时 < 2h”的查询字段并未直接入库。建议新增一个面向检索和压测的事实表：

```sql
CREATE TABLE `Route_Search_Fact` (
    `route_id` INT NOT NULL,
    `city_id` INT NOT NULL,
    `status` ENUM('draft', 'pending', 'published', 'archived') NOT NULL,
    `estimated_duration` INT NOT NULL,
    `shade_ratio` TINYINT UNSIGNED NOT NULL,
    `poi_count` SMALLINT UNSIGNED NOT NULL,
    `hot_score` DECIMAL(10,2) NOT NULL,
    `updated_at` TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (`route_id`),
    KEY `idx_search_city_status_shade_duration`
        (`city_id`, `status`, `shade_ratio`, `estimated_duration`, `hot_score`)
);
```

用途：

- 避免首页筛选临时扫 `Route + Route_POI + POI + Review + View_Log`
- 非常适合展示“面向 OLTP 检索场景的反规范化优化”
- 能天然构造“优化前 / 优化后”对照实验

说明：

- `shade_ratio` 可以由 POI 分类、公园占比、街道树荫标签、高德步行路径经过绿地片段比例估算。
- 这是答辩亮点表，不是对原始模型的否定，而是“读优化副本”。

## 4. 工业级模拟数据生成方案

## 4.1 总体策略

建议采用“两阶段生成法”：

1. 先生成稳定维表与主实体。
2. 再生成高频行为表和统计压测表。

生成顺序建议如下：

1. `City`
2. `District`（可选）
3. `Theme`
4. `Category`
5. `User`
6. `POI`
7. `POI_Detail`
8. `Route`
9. `Route_Detail`
10. `Route_POI`
11. `Review`
12. `User_Collection`
13. `Route_View_Log`
14. `Route_Search_Fact`（可选）

## 4.2 方案 A：Python + Faker 脚本伪造

仓库内建议使用：

- 脚本文件：[scripts/generate_benchmark_data.py](/D:/05_fourteen/ustc-life/2026spring/DB/final/scripts/generate_benchmark_data.py)
- 运行环境：`conda activate db_env`

### 4.2.1 环境准备

```powershell
conda activate db_env
pip install faker pymysql python-dotenv
```

### 4.2.2 脚本设计原则

脚本应满足以下要求：

1. 使用 `Faker("zh_CN")` 生成中文人名、街道名、文本片段。
2. 用户口令哈希格式必须兼容当前后端的 `pbkdf2_sha256`。
3. POI 名称不能只是随机字符串，要符合“中国城市命名习惯”。
4. 路线必须满足空间逻辑：起点 -> 途经点 -> 终点。
5. 路线节点顺序与 `Route_POI.sequence_order` 一致。
6. 支持输出 CSV。
7. 支持直接 `executemany` 导入或 `LOAD DATA LOCAL INFILE` 导入。
8. 可选接入高德 API 修正坐标、路径距离和耗时。

### 4.2.3 中文 POI 命名模板

建议按“行政区/街道 + 类别 + 修饰语”组合：

- `包河老街艺术街区`
- `庐阳城市记忆博物馆`
- `蜀山湖畔步道公园`
- `三孝口梧桐漫步道`
- `淮河路口述历史展馆`

命名模板示例：

```text
{district_name}{culture_word}{category_name}
{street_name}{style_word}{category_name}
{landmark_word}{theme_word}{category_name}
```

可用修饰词：

- 文化类：`记忆`、`文脉`、`旧城`、`百年`、`街巷`
- 生态类：`湖畔`、`梧桐`、`绿荫`、`滨水`、`花园`
- 商业类：`烟火`、`市集`、`夜巷`、`创意`、`慢行`

### 4.2.4 路线生成逻辑

建议每条路线按以下逻辑生成：

1. 先随机选定 `city_id`
2. 再从该城市 POI 中按主题筛选候选点
3. 取 `4 ~ 10` 个 POI 作为路线节点
4. 选一个起点、一个终点，中间插入若干途经点
5. 按“近邻优先 + 主题相似度”排序，避免路线跳跃过大
6. 计算每段 `segment_distance` 和 `estimated_time`
7. 汇总写入 `Route.total_distance` 与 `Route.estimated_duration`

推荐的空间排序策略：

- 先随机选中心 POI
- 取半径 `1.5km ~ 6km` 内候选 POI
- 用“最近邻贪心”拼接顺序
- 最后可少量制造环线，演示 `Route_POI` 允许同一 POI 作为起终点重复出现

### 4.2.5 高德 API 的接入建议

你当前仓库 `backend/.env` 已配置了高德相关 Key。可把它用于两类增强：

1. 地理编码/逆地理编码
2. 步行路径规划

推荐接入点：

- 生成 POI 时：
  - 根据城市 + 行政区 + 地址关键字做一次地理编码
  - 获取更真实的经纬度
- 生成路线时：
  - 对连续两个 POI 请求步行路径
  - 用返回的步行距离和步行耗时写入
  - 从而让 `Route.total_distance` 和 `estimated_duration` 更接近真实值

答辩表述建议：

“基础样本由 Faker 批量生成，空间坐标和步行耗时则由高德 Web Service 做二次校准，因此既具备规模性，也具备空间真实性。”

注意：

- 不建议对全部几十万条数据都实时调用高德接口，会过慢，也可能触发配额限制。
- 更合理的方式是：
  - `90%` 使用本地几何估算
  - `10%` 进行高德抽样校准
  - 用校准样本估计绕行系数和步行速度

### 4.2.6 本地估算公式

若不调用高德，可采用：

- 两点球面距离：Haversine
- 实际步行距离 ≈ 直线距离 × `1.18 ~ 1.35`
- 步行速度按 `4.2 km/h ~ 4.8 km/h`

例如：

```text
estimated_walk_distance = haversine_distance * 1.25
estimated_time_minutes = estimated_walk_distance / 4.5 * 60
```

这样生成出的路线比纯随机数字更可信。

## 4.3 方案 B：高效批量导入

### 4.3.1 方案 B1：`LOAD DATA LOCAL INFILE`

这是答辩中最值得展示的导入方式。

优点：

- 速度通常显著快于逐条 `INSERT`
- 万级、十万级数据可在秒级或数十秒内导入
- 学术展示效果很好

推荐流程：

1. Python 先生成 CSV
2. 临时关闭外键检查
3. 按父表到子表顺序导入
4. 导入完成后恢复外键检查

示例：

```sql
SET FOREIGN_KEY_CHECKS = 0;

LOAD DATA LOCAL INFILE 'D:/05_fourteen/ustc-life/2026spring/DB/final/outputs/generated_data/User.csv'
INTO TABLE `User`
CHARACTER SET utf8mb4
FIELDS TERMINATED BY ','
OPTIONALLY ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 LINES
(`user_id`, `username`, `password`, `phone_number`, `avatar_url`, `role`, `register_time`, `last_login`);

SET FOREIGN_KEY_CHECKS = 1;
```

注意事项：

1. MySQL 客户端要允许 `LOCAL INFILE`
2. PyMySQL 连接要开启 `local_infile=True`
3. CSV 编码统一用 `utf-8`
4. 导入顺序必须正确

### 4.3.2 方案 B2：Python `executemany`

适合：

- 你要一边生成一边写库
- 你不想手工执行多条 `LOAD DATA`
- 你想把造数脚本做成“一键式”

推荐写法：

```python
cursor.executemany(
    """
    INSERT INTO `POI`
    (`poi_id`, `poi_name`, `category_id`, `city_id`, `address`,
     `latitude`, `longitude`, `description`, `image_url`)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """,
    batch_rows,
)
```

建议：

- 每批 `1,000 ~ 5,000` 行
- 每批提交一次事务
- 日志表可批量到 `10,000` 行

### 4.3.3 为什么不要单条 `INSERT`

单条插入在以下方面都很差：

- 网络往返多
- 事务开销大
- redo/binlog 频繁刷写
- 导入几十万行时耗时极不稳定

答辩时可以明确说：

“我没有采用逐条 `INSERT` 的低效方案，而是采用 `LOAD DATA` 和 `executemany` 两种工业常见批量导入方法，并比较了导入耗时。”

## 5. 压测指标与实验设计

## 5.1 压测核心思路

你的压测不应只回答“快不快”，而要回答以下 4 个问题：

1. 数据量变大后是否还能稳定查询
2. 索引是否真的命中
3. 优化前后差异有多大
4. 读优化与写代价之间有什么权衡

## 5.2 推荐压测查询集合

建议至少准备 5 组核心查询。

### Q1 路线首页筛选

当前 schema 可直接测：

```sql
SELECT
    r.`route_id`,
    r.`route_name`,
    r.`city_id`,
    r.`estimated_duration`,
    rs.`avg_rating`,
    rs.`popularity_score`
FROM `Route` r
JOIN `Route_Stats` rs ON r.`route_id` = rs.`route_id`
WHERE r.`city_id` = ?
  AND r.`status` = 'published'
  AND r.`estimated_duration` <= 120
ORDER BY rs.`popularity_score` DESC
LIMIT 20;
```

### Q2 你答辩里最亮眼的复合筛选

建议基于 `Route_Search_Fact` 测：

```sql
SELECT
    r.`route_id`,
    r.`route_name`,
    f.`shade_ratio`,
    f.`hot_score`,
    r.`estimated_duration`
FROM `Route_Search_Fact` f
JOIN `Route` r ON r.`route_id` = f.`route_id`
WHERE f.`city_id` = ?
  AND f.`status` = 'published'
  AND f.`shade_ratio` >= 70
  AND f.`estimated_duration` <= 120
ORDER BY f.`hot_score` DESC
LIMIT 20;
```

### Q3 路线详情页联表

```sql
SELECT
    rp.`sequence_order`,
    p.`poi_name`,
    p.`latitude`,
    p.`longitude`,
    rp.`segment_distance`,
    rp.`estimated_time`
FROM `Route_POI` rp
JOIN `POI` p ON rp.`poi_id` = p.`poi_id`
WHERE rp.`route_id` = ?
ORDER BY rp.`sequence_order`;
```

### Q4 某条路线评论列表

```sql
SELECT
    rev.`review_id`,
    rev.`rating`,
    rev.`comment`,
    rev.`review_time`
FROM `Review` rev
WHERE rev.`route_id` = ?
ORDER BY rev.`review_time` DESC
LIMIT 50;
```

### Q5 热门路线统计

```sql
SELECT
    r.`city_id`,
    COUNT(*) AS route_count,
    AVG(rs.`avg_rating`) AS avg_rating,
    AVG(rs.`popularity_score`) AS avg_hot
FROM `Route` r
JOIN `Route_Stats` rs ON r.`route_id` = rs.`route_id`
WHERE r.`status` = 'published'
GROUP BY r.`city_id`
ORDER BY avg_hot DESC;
```

## 5.3 压测指标怎么统计

推荐采集以下指标：

| 指标 | 含义 | 是否必须 |
| --- | --- | --- |
| 平均响应时间 Avg Latency | 平均耗时 | 必须 |
| P50 | 50 分位耗时 | 必须 |
| P95 | 95 分位耗时 | 必须 |
| P99 | 99 分位耗时 | 建议 |
| TPS/QPS | 吞吐量 | 必须 |
| Rows Examined | 扫描行数 | 必须 |
| access type | `ref/range/ALL` | 必须 |
| key | 实际命中的索引名 | 必须 |
| filtered | 过滤比例 | 建议 |

### 5.3.1 单查询基准测试方法

建议每条 SQL 用 Python 重复执行：

1. 预热 `20` 次
2. 正式执行 `200 ~ 1000` 次
3. 使用 `time.perf_counter_ns()` 记录
4. 去掉明显异常值后计算 `Avg/P50/P95/P99`

### 5.3.2 并发测试方法

建议做三档并发：

- `1` 线程
- `8` 线程
- `32` 线程

答辩中可以展示：

- 单线程证明索引有效
- 多线程证明吞吐提升空间

## 5.4 推荐的“合格阈值”

在本地单机环境下，答辩可参考：

| 场景 | 可接受目标 |
| --- | --- |
| 首页 Top-N 路线列表 | `Avg < 100 ms`，`P95 < 200 ms` |
| 路线详情页 | `Avg < 80 ms` |
| 评论分页 | `Avg < 60 ms` |
| 热门统计聚合 | `Avg < 300 ms` |
| 写入日志 | 单批写入稳定，无锁等待暴涨 |

这是课程展示口径，不是互联网 SLO，但足够专业。

## 6. `EXPLAIN` / `EXPLAIN ANALYZE` 展示方法

## 6.1 基本展示套路

答辩里不要只贴 SQL，要贴执行计划关键字段：

```sql
EXPLAIN FORMAT=TRADITIONAL
SELECT ...
```

或在 MySQL 8.0 上直接用：

```sql
EXPLAIN ANALYZE
SELECT ...
```

### 你重点看这几个字段

| 字段 | 解释 | 理想状态 |
| --- | --- | --- |
| `type` | 访问类型 | `const` / `ref` / `range`，尽量不要 `ALL` |
| `possible_keys` | 可用索引 | 不为空 |
| `key` | 实际使用索引 | 命中目标索引 |
| `rows` | 预计扫描行数 | 尽可能小 |
| `Extra` | 额外信息 | 尽量避免 `Using temporary`、`Using filesort` |

### 例子 1：路线详情 POI 顺序读取

```sql
EXPLAIN
SELECT
    rp.`sequence_order`,
    p.`poi_name`
FROM `Route_POI` rp
JOIN `POI` p ON rp.`poi_id` = p.`poi_id`
WHERE rp.`route_id` = 12001
ORDER BY rp.`sequence_order`;
```

你要强调：

- 命中 `idx_route_poi_route_order`
- `WHERE route_id = ?` + `ORDER BY sequence_order` 一次完成
- 避免额外排序

### 例子 2：评论列表倒序分页

```sql
EXPLAIN
SELECT
    `review_id`, `rating`, `review_time`
FROM `Review`
WHERE `route_id` = 12001
ORDER BY `review_time` DESC
LIMIT 50;
```

你要强调：

- 命中 `idx_review_route_time`
- 不再全表扫描评论
- 只在目标路线评论子集上排序/读取

### 例子 3：首页复合筛选

```sql
EXPLAIN
SELECT
    `route_id`, `shade_ratio`, `hot_score`
FROM `Route_Search_Fact`
WHERE `city_id` = 15
  AND `status` = 'published'
  AND `shade_ratio` >= 70
  AND `estimated_duration` <= 120
ORDER BY `hot_score` DESC
LIMIT 20;
```

你要强调：

- 这是典型复合条件查询
- 通过联合索引将扫描范围收缩
- 比把筛选逻辑放在多表实时聚合里更适合首页高频访问

## 7. 性能调优对比实验设计

这是答辩最容易出亮点的部分。

## 7.1 你至少做三组对比

### 对比 A：无索引 vs 有索引

适合查询：

- 评论分页
- 路线详情 POI 顺序查询
- 按城市筛选路线

### 对比 B：实时联表聚合 vs 统计视图/事实表

适合查询：

- 首页热门路线
- 城市热门路线排行榜
- “树荫率 + 用时 + 热度”综合筛选

### 对比 C：无触发器/无汇总表 vs 触发器维护汇总表

适合写操作：

- 新增评论
- 新增收藏
- 新增浏览日志

答辩时要说明：

- 触发器能降低读时聚合成本
- 但会增加写延迟
- 这是数据库设计中的读写权衡，而不是“谁绝对更好”

## 7.2 PPT 可直接使用的对比表模板

### 模板 1：查询优化前后对比

| 场景 | SQL 编号 | 数据量 | 优化前 | 优化后 | 提升倍数 | 说明 |
| --- | --- | --- | --- | --- | --- | --- |
| 首页路线筛选 | Q1 | Route 2万 / Review 20万 | Avg 420 ms | Avg 48 ms | 8.75x | 命中联合索引 |
| 评论分页 | Q4 | Review 20万 | Avg 310 ms | Avg 22 ms | 14.1x | 避免全表扫描 |
| 路线详情 | Q3 | Route_POI 18万 | Avg 95 ms | Avg 8 ms | 11.9x | 顺序索引覆盖 |

### 模板 2：执行计划对比

| 场景 | 优化前 `type` | 优化后 `type` | 优化前 `rows` | 优化后 `rows` | 命中索引 |
| --- | --- | --- | --- | --- | --- |
| 评论分页 | `ALL` | `range` | 200000 | 120 | `idx_review_route_time` |
| POI 顺序读取 | `ALL` | `ref` | 180000 | 8 | `idx_route_poi_route_order` |
| 城市筛选路线 | `ALL` | `ref` | 20000 | 600 | `idx_route_city_status` |

### 模板 3：触发器/汇总设计对比

| 场景 | 方案 | 写入 Avg | 查询 Avg | 优点 | 缺点 |
| --- | --- | --- | --- | --- | --- |
| 热度统计 | 实时联表聚合 | 低 | 高 | 结构简单 | 读开销大 |
| 热度统计 | 触发器维护汇总表 | 中 | 低 | 查询快 | 写入更重 |
| 热度统计 | 定时批处理汇总表 | 低 | 低 | 读写平衡 | 数据非绝对实时 |

## 7.3 建议你在答辩里重点说的结论

1. 小表看不出索引价值，大表才看得出。
2. 单列索引不一定够，复杂筛选要靠联合索引。
3. 标准化模型适合存储，但高频首页检索可引入事实表做反规范化加速。
4. 触发器不是万能优化，它是拿写性能换读性能。
5. `EXPLAIN ANALYZE` 比“我感觉变快了”更有说服力。

## 8. 推荐实验实施步骤

## 8.1 造数

```powershell
conda activate db_env
python scripts\generate_benchmark_data.py --profile thesis_demo --import-method none
```

## 8.2 导入

使用以下两种方式之一：

1. `python scripts\generate_benchmark_data.py --profile thesis_demo --import-method executemany`
2. `python scripts\generate_benchmark_data.py --profile thesis_demo --import-method load-data`

## 8.3 建索引

```sql
SOURCE database/indexes.sql;
SOURCE database/views.sql;
```

若你新增 `District` 或 `Route_Search_Fact`，也要补充相应索引。

## 8.4 先跑“无索引”实验

做法：

1. 备份数据库
2. 临时删除目标辅助索引
3. 测试 Q1/Q3/Q4
4. 记录延迟和执行计划

## 8.5 再跑“有索引”实验

做法：

1. 恢复索引
2. 再次测试同一组 SQL
3. 保持数据量、机器、连接数一致
4. 只比较索引差异

## 8.6 再跑“读优化结构”实验

做法：

1. 对比“实时聚合”与“`Route_Search_Fact` / 汇总表”
2. 比较首页复杂筛选延迟
3. 比较插入评论/浏览日志时的写入开销

## 9. 本仓库建议的脚本使用方式

脚本文件：

- [scripts/generate_benchmark_data.py](/D:/05_fourteen/ustc-life/2026spring/DB/final/scripts/generate_benchmark_data.py)

推荐命令：

```powershell
conda activate db_env
python scripts\generate_benchmark_data.py --profile thesis_demo --import-method none
python scripts\generate_benchmark_data.py --profile thesis_demo --import-method executemany
python scripts\generate_benchmark_data.py --profile stress --import-method load-data
```

其中：

- `thesis_demo` 适合期末答辩
- `stress` 适合极限压测

## 10. 最终建议

如果你的目标是“让老师一眼看出不是玩具”，最有效的组合不是只堆一张大表，而是同时完成下面 4 件事：

1. 把 `POI / Route / Review / View_Log` 拉到万级、十万级、百万级。
2. 用脚本批量造数，证明数据不是手填的。
3. 用 `LOAD DATA` 或 `executemany` 展示工业化导入。
4. 用 `EXPLAIN ANALYZE + 延迟对比表` 展示数据库优化是有效的。

建议你最终答辩主线这样讲：

“我先基于当前规范化模型完成了 10 万用户、5 万 POI、2 万路线、20 万评论、300 万浏览日志的数据填充；再通过联合索引、统计视图和检索事实表对高频查询进行优化，并用 `EXPLAIN ANALYZE` 与前后对照实验验证优化效果。”

这套话术和实现路径是完整的，老师一般会认可。
