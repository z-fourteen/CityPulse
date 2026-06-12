# CityPulse PyQt6 客户端主界面 UI 与窗口架构设计

## 1. 项目理解

CityPulse 是一个面向城市文化探索的 PyQt6 桌面客户端。它不是传统旅游软件，也不是数据库后台管理系统，而是围绕 City Walk 路线、文化 POI、收藏与评价构建的城市漫游工具。用户打开软件时，应感受到的是一本可以继续书写的电子城市手账，而不是一组表格和管理入口。

现有实验手册和数据库设计已经明确：系统以路线为核心，路线通过 `Route_POI.sequence_order` 形成有序 POI 序列，并通过 `Route_Stats`、`POI_Stats` 等视图展示热度、评分和收藏数据。当前客户端已经具备 `LoginWindow`、`MainWindow`、`RouteListWidget`、`RouteDetailWidget`、`CollectionWidget` 等基础模块，后端服务包括 `RouteService`、`POIService`、`CollectionService`、`ReviewService`、`AuthService`。

因此主界面不应重新设计成多个割裂窗口，而应在现有 `QMainWindow + QStackedWidget` 基础上继续演进。整体结构保留单窗口体验，通过少量核心导航组织用户动线，让用户始终知道自己在哪里、下一步可以做什么。

设计目标可以概括为：

> 脚步会记录城市，而 CityPulse 会记录脚步。

## 2. 客户端整体信息架构

主导航只保留最重要的入口：

- 首页
- 探索
- 我的
- 审核，管理员可见

其中“收藏”和“我的足迹”不作为一级导航，而是收进“我的”页面。这样可以避免客户端像后台系统一样堆满功能入口，也更符合普通用户的心理模型：先看首页，想找路线去探索，之后回到“我的”查看自己的收藏和创作。

整体信息架构如下：

```text
MainWindow
├── 首页 Home
│   ├── 欢迎区
│   ├── 今日推荐
│   ├── 热门路线
│   └── 最近收藏入口
├── 探索 Explore
│   ├── 路线筛选
│   ├── 路线列表
│   └── 路线详情 + 地图联动
├── 我的 Profile
│   ├── 我的收藏
│   ├── 我的足迹
│   └── 账号信息
└── 审核 Audit，仅 admin 可见
    ├── 待审核路线
    └── 审核详情
```

数据流以路线为主线：

1. 首页从路线列表和收藏数据中取少量摘要，提供轻入口。
2. 探索页调用 `RouteService.list_routes()` 获取已发布路线。
3. 选择路线后调用 `RouteService.get_route_detail()` 获取路线详情、POI 序列和评论。
4. 路线详情页内嵌地图组件，根据 POI 经纬度和顺序绘制路径。
5. 用户收藏写入 `User_Collection`，评价写入 `Review`，然后刷新详情和统计展示。
6. “我的”页面读取用户收藏和用户创建的路线，形成个人足迹。
7. 管理员审核页只处理 `Route.status = pending` 的路线。

## 3. 页面划分与模块组织

### 首页 HomePage

功能职责：承接登录后的第一眼体验，让用户知道“这里可以继续探索城市”，而不是直接面对复杂表格。

内部模块：

- `WelcomePanel`：显示用户名、城市漫游式欢迎语。
- `TodayRoutePanel`：展示一条推荐路线。
- `HotRouteStrip`：展示 3 到 5 条热门路线。
- `RecentCollectionPanel`：展示最近收藏路线的入口。

数据来源：

- `RouteService.list_routes(sort_by="hot")`
- `CollectionService.list_user_collections(user_id)`
- `Route_Stats` 视图

页面关系：

- 点击推荐路线进入探索页中的路线详情。
- 点击“开始探索”进入探索页。
- 点击最近收藏进入“我的”的收藏分区。

### 探索 ExplorePage

功能职责：承担路线发现、筛选、查看详情的核心流程。

内部模块：

- `ExploreFilterBar`：城市、主题、排序筛选。
- `RouteListPanel`：路线列表，可先使用 `QTableWidget`，后续升级为卡片式 `QScrollArea`。
- `RouteDetailPanel`：路线详情、收藏、评价、POI 时间线。
- `RouteMapWidget`：嵌在详情区域中的地图组件。

数据来源：

- `RouteService.list_routes(city_id, theme_id, sort_by)`
- `RouteService.get_route_detail(route_id, user_id, ip_address, record_view=True)`
- `CollectionService.is_collected(user_id, route_id)`
- `ReviewService.submit_review(user_id, route_id, rating, comment)`

页面关系：

- 探索页内部推荐使用 `QSplitter` 左右布局：左侧路线列表，右侧详情与地图。
- 用户单击路线时右侧更新详情。
- 用户点击 POI 时间线时地图高亮对应标记。
- 用户点击地图标记时右侧 POI 信息同步切换。

### 路线详情 RouteDetailPanel

功能职责：让用户理解一条路线为什么值得走，以及这条路线如何走。

内部模块：

- 路线标题、城市、主题、距离、预计耗时、评分。
- 收藏按钮。
- 路线故事：`description`、`detail_description`、`cultural_background`、`tips`。
- POI 时间线：按 `sequence_order` 展示地点、分类、段间距离、预计时间、路线备注。
- 地图：显示 POI marker 和路线连线。
- 评论区：评分输入、评论输入、评论列表。

数据来源：

- `Route`
- `Route_Detail`
- `Route_POI`
- `POI`
- `Category`
- `Review`
- `Route_Stats`

页面关系：

- 详情不作为独立导航入口，而是探索页的核心内容区。
- 从首页推荐、我的收藏、我的足迹都可以跳转到探索页并定位到对应路线。

### 我的 ProfilePage

功能职责：承载所有“和我有关”的内容，减少主导航数量。

内部模块：

- `ProfileHeader`：用户名、角色、最后登录信息。
- `MyCollectionsSection`：我的收藏。
- `MyFootprintsSection`：我的足迹。
- `AccountSection`：基础账号信息。

“我的收藏”数据来源：

- `CollectionService.list_user_collections(user_id)`
- `User_Collection`
- `Route`
- `Theme`
- `City`
- `Route_Stats`

“我的足迹”含义：

- 对普通用户：可以先展示我评价过、浏览过或收藏过的路线摘要。当前数据库有 `Review`、`User_Collection`、`Route_View_Log`，可以逐步支持。
- 对编辑者：展示我创建的路线，包括草稿、待审核、已发布、已下架。
- 对管理员：可在个人页看到自己的管理身份，但审核仍通过独立管理员入口完成。

页面关系：

- 点击收藏路线进入探索页详情。
- 点击我创建的路线进入编辑页面或详情预览。
- 普通用户不会看到复杂的内容管理按钮。

### 我的足迹 MyFootprintsSection

功能职责：替代“创作中心”这个偏管理的命名，让编辑能力更符合 CityPulse 的品牌气质。

内部模块：

- 我创建的路线列表。
- 新建路线按钮。
- 草稿、待审核、已发布、已下架状态标签。
- 路线编辑表单。
- POI 搜索与添加。
- POI 顺序调整列表。

数据来源：

- `RouteService.create_route(editor_user, route_data, poi_items)`
- `RouteService.edit_route(editor_user, route_id, route_data, poi_items)`
- `RouteService.submit_route_for_audit(editor_user, route_id)`
- `POIService.search_pois(city_id, category_id, keyword)`
- `Route`
- `Route_Detail`
- `Route_POI`
- `POI`

页面关系：

- `MyFootprintsSection` 在“我的”页面中显示。
- 只有 `editor` 和 `admin` 角色显示新建与编辑能力。
- 普通用户可以看到偏浏览型足迹，如收藏、评论、最近浏览。

### 审核 AuditPage

功能职责：管理员审核待发布路线，属于管理职责，不暴露给普通用户和编辑者。

内部模块：

- 待审核路线列表。
- 路线详情预览。
- POI 序列预览。
- 批准 / 驳回按钮。

数据来源：

- `Route.status = pending`
- `RouteService.audit_route(admin_user, route_id, approved=True/False)`
- 需要后续补充待审核路线查询接口。

页面关系：

- 仅当 `current_user["role"] == "admin"` 时，左侧导航显示“审核”。
- 审核通过后路线进入 `published`，可在探索页被普通用户看到。
- 驳回后路线回到 `draft`，由编辑者在“我的足迹”中修改。

## 4. 用户操作动线分析

### 第一次打开软件

用户先看到登录/注册窗口。窗口左侧呈现 CityPulse 品牌、城市漫步文案和路线意象，右侧是简洁认证表单。这样能在进入系统前建立“城市手账”的气质，而不是普通账号系统。

注册只收集用户名、手机号、密码、确认密码，和后端 `User` 表及 `AuthService.register()` 对齐。登录成功后进入主窗口。

### 登录之后

用户第一眼看到首页，而不是路线表格。首页展示欢迎语、今日推荐、热门路线和最近收藏入口。

这样设计的原因是：首页负责建立情绪和方向，探索页负责承载密集操作。用户不需要一登录就面对全部功能。

### 想探索城市

用户点击左侧“探索”，进入路线浏览页。默认展示热门路线，用户可按城市、主题、热度、最新、评分筛选。

推荐交互：

1. 左侧路线列表展示路线摘要。
2. 用户单击路线，右侧立即显示详情。
3. 右侧上半部分是路线摘要和地图，下半部分是 POI 时间线与评论。

整个流程不需要打开新窗口。

### 想查看路线

用户可以从三个地方进入路线详情：

- 首页推荐路线。
- 探索页路线列表。
- 我的收藏或我的足迹。

无论从哪里进入，都落到探索页中的同一套详情组件。这样可以避免重复页面，也能保证收藏、评价、地图联动逻辑一致。

### 想收藏路线

当前数据库的收藏对象是路线，不是单个 POI，因此 UI 文案应统一为“收藏路线”或“收藏这条漫游”。

用户在路线详情中点击收藏按钮：

1. 调用 `CollectionService.collect_route(user_id, route_id)`。
2. 写入 `User_Collection`。
3. 刷新收藏按钮状态和收藏数。
4. “我的”页面中的收藏列表同步可见。

取消收藏同理调用 `CollectionService.cancel_collection()`。

### 想记录自己的路线

编辑者进入“我的”，打开“我的足迹”，点击“新建路线”。编辑流程如下：

1. 输入路线名称、城市、主题、描述。
2. 搜索 POI 并添加到路线。
3. 通过列表调整 POI 顺序。
4. 为每一段补充距离、预计时间和备注。
5. 保存草稿或提交审核。

这个流程放在“我的足迹”中，比“创作中心”更贴合 CityPulse 的叙事，也降低工具感。

### 想回到主页

左侧导航始终固定，用户点击“首页”即可返回。详情区也可以提供轻量面包屑，例如：

```text
探索 / 梧桐路旧书店漫游
```

但不建议引入复杂的浏览器式历史栈。桌面客户端更适合清晰的固定导航。

## 5. 地图接入方案设计

地图不作为独立一级导航，也不作为首页主体，而是和路线详情联动。原因是 CityPulse 的核心不是“看地图”，而是“理解一条城市漫游路线”。地图应服务路线，不应压过路线故事。

### 方案一：地图作为首页主体

用户体验：探索感强，但首屏容易变成地图工具。  
信息密度：地图占据大量空间，首页推荐和个人入口被削弱。  
PyQt6 实现难度：`QWebEngineView` 首屏加载成本较高，离线或网络不佳时影响第一印象。  
后续扩展：适合成熟版本，不适合当前主线。  
结论：不推荐。

### 方案二：地图作为独立页面

用户体验：入口清晰，但路线信息和地图被拆开，用户需要频繁切换。  
信息密度：地图页纯度高，但路线故事弱。  
PyQt6 实现难度：较低。  
后续扩展：可扩展为城市总览，但会增加导航复杂度。  
结论：不作为一级导航。

### 方案三：地图和路线信息左右布局

用户体验：最适合桌面端。用户一边看路线故事，一边看空间关系。  
信息密度：平衡，适合 1180px 以上主窗口。  
PyQt6 实现难度：可控，使用 `QSplitter + QWebEngineView + QFrame` 即可。  
后续扩展：支持 marker 点击、POI 高亮、路线切换、路线编辑预览。  
结论：推荐。

### 方案四：地图作为背景，信息卡片浮层显示

用户体验：沉浸感强。  
信息密度：浮层多时可读性下降。  
PyQt6 实现难度：较高，需要处理 WebEngine 上方浮层、透明背景、缩放和点击穿透。  
后续扩展：视觉表现好，但维护成本高。  
结论：可作为后期视觉增强。

最终推荐：采用方案三，并把地图嵌入路线详情。

建议实现：

```text
ExplorePage
└── QSplitter(horizontal)
    ├── RouteListPanel
    └── RouteDetailPanel
        ├── RouteSummary
        ├── QSplitter(vertical or tabs)
        │   ├── RouteMapWidget(QWebEngineView)
        │   └── PoiTimelineWidget
        └── ReviewPanel
```

地图技术建议：

- 使用 `QWebEngineView` 内嵌 Leaflet + OpenStreetMap。
- PyQt6 将 POI 列表转为 JSON 注入页面。
- Leaflet 根据 `latitude`、`longitude` 绘制 marker。
- 按 `sequence_order` 绘制 polyline。
- 通过 `QWebChannel` 实现地图 marker 与 PyQt6 详情面板联动。

## 6. PyQt6 窗口架构设计

### 方案一：多个 QDialog 弹窗

优点：

- 实现简单。
- 适合登录、确认、提示、轻量编辑。

缺点：

- 频繁弹窗会割裂体验。
- 状态共享复杂。
- 用户容易失去当前上下文。

结论：

CityPulse 只应在短任务中使用 `QDialog` 或 `QMessageBox`，例如确认取消收藏、提交成功、错误提示。路线详情、探索、我的足迹不应使用多弹窗。

### 方案三：QStackedWidget 单窗口切换

优点：

- 页面始终在同一个主窗口中。
- 切换自然，适合淡入动画。
- 易于保存当前用户、当前路线等状态。

缺点：

- 页面多时需要清晰导航。
- 如果把所有二级页面都塞进 stack，层级会变乱。

结论：

适合作为主窗口中央内容容器。一级页面进入 `QStackedWidget`，详情作为探索页内部状态或二级 stack。

### 方案四：左侧导航 + 中央内容区动态切换

优点：

- 是桌面软件最稳定的结构。
- 用户不容易迷路。
- 与当前 `MainWindow` 架构一致。
- 可根据角色隐藏管理员入口。

缺点：

- 需要控制导航数量。
- 需要设计选中态和页面切换动画。

结论：

这是 CityPulse 的最佳方案。左侧导航只保留“首页 / 探索 / 我的”，管理员额外显示“审核”。中央区域使用 `QStackedWidget` 动态切换页面，地图与详情在探索页内部联动。

## 7. UI 风格设计

整体风格：简洁、雅致、人文、有探索气息。

设计隐喻：电子城市手账。

核心视觉元素：

- 街道：轻量路径线、地图纹理。
- 脚步：POI 时间线、路线节点。
- 探索：今日推荐、未知地点、城市角落。
- 人文：路线故事、文化背景、用户评论。
- 慢生活：暖色、留白、克制动效。

配色建议沿用现有 QSS：

- 主色：暖棕 `#a7653d`
- 主背景：米白 `#f4eee3`
- 面板背景：纸白 `#fbf7ee`
- 辅助木色：`#d9b37b`
- 辅助绿：`#b7c0a2`
- 正文深咖：`#2f2a24`
- 次级文字：`#73685d`

组件风格：

- 主窗口背景使用米白，避免纯白和科技蓝。
- 左侧导航用安静的鼠尾草绿或浅木色，不做强对比后台侧栏。
- 路线列表优先做卡片化，但保持桌面端密度。
- 详情页使用分区和时间线，而不是大段纯文本。
- 按钮文案保持人文感，例如“开始探索”“收藏这条路线”“写下感受”“继续这段足迹”。

动效建议：

- 页面切换使用 200 到 300ms 淡入。
- 列表刷新显示状态栏提示，不用大面积 loading。
- 收藏成功后按钮状态即时变化。
- 输入框 focus 使用暖棕边框。

## 8. 推荐的 PyQt6 类结构

```text
MainWindow(QMainWindow)
├── NavigationPanel(QFrame)
│   ├── Home nav button
│   ├── Explore nav button
│   ├── My nav button
│   └── Audit nav button, admin only
├── PageStack(QStackedWidget)
│   ├── HomePage(QWidget)
│   │   ├── WelcomePanel(QFrame)
│   │   ├── TodayRoutePanel(QFrame)
│   │   └── HotRouteStrip(QWidget)
│   ├── ExplorePage(QWidget)
│   │   ├── ExploreFilterBar(QFrame)
│   │   ├── RouteListPanel(QWidget)
│   │   └── RouteDetailPanel(QWidget)
│   │       ├── RouteSummaryPanel(QFrame)
│   │       ├── RouteMapWidget(QWebEngineView)
│   │       ├── PoiTimelineWidget(QWidget)
│   │       └── ReviewPanel(QWidget)
│   ├── ProfilePage(QWidget)
│   │   ├── ProfileHeader(QFrame)
│   │   ├── MyCollectionsSection(QWidget)
│   │   ├── MyFootprintsSection(QWidget)
│   │   └── AccountSection(QWidget)
│   └── AuditPage(QWidget), admin only
│       ├── PendingRouteList(QWidget)
│       └── AuditDetailPanel(QWidget)
└── StatusBar(QStatusBar)
```

推荐组件：

- `QMainWindow`：承载主窗口、状态栏和后续菜单。
- `QStackedWidget`：管理首页、探索、我的、审核。
- `QFrame`：用于导航、卡片、详情分区。
- `QSplitter`：用于探索页的列表和详情左右布局，以及详情内地图和文字区域分割。
- `QTabWidget`：可在“我的”页面中组织“收藏 / 足迹 / 账号”，也可在详情中组织“故事 / POI / 评论”。
- `QScrollArea`：用于路线卡片列表和详情长文本。
- `QListWidget`：用于 POI 顺序、收藏路线、待审核路线。
- `QTableWidget`：可保留在审核或统计型列表中，但探索页建议逐步从表格转向卡片。
- `QWebEngineView`：接入 Leaflet 地图。
- `QGraphicsOpacityEffect` 和 `QPropertyAnimation`：页面淡入过渡。
- `QStatusBar`：展示“已收藏”“已刷新”“正在加载路线”等轻提示。

推荐信号流：

```text
NavigationPanel.page_requested(page_key)
    -> MainWindow.switch_page(page_key)

HomePage.route_selected(route_id)
    -> MainWindow.open_route(route_id)
    -> switch ExplorePage
    -> ExplorePage.open_route(route_id)

RouteListPanel.route_selected(route_id)
    -> ExplorePage.load_route_detail(route_id)

PoiTimelineWidget.poi_selected(poi_id)
    -> RouteMapWidget.highlight_poi(poi_id)

RouteMapWidget.poi_clicked(poi_id)
    -> RouteDetailPanel.show_poi(poi_id)

RouteDetailPanel.favorite_toggled(route_id)
    -> CollectionService
    -> RouteDetailPanel.refresh_state()
    -> ProfilePage.refresh_collections()

MyFootprintsSection.route_submitted(route_id)
    -> RouteService.submit_route_for_audit()
    -> StatusBar message

AuditPage.route_approved(route_id)
    -> RouteService.audit_route()
    -> AuditPage.refresh()
```

## 9. 后续开发落地顺序

建议按以下顺序演进，避免一次性重写过大：

1. 调整 `MainWindow` 导航为“首页 / 探索 / 我的”，管理员额外显示“审核”。
2. 将现有 `RouteListWidget` 改名或包装为 `ExplorePage`。
3. 新增 `HomePage`，先复用 `RouteService.list_routes()` 展示热门路线。
4. 新增 `ProfilePage`，把现有 `CollectionWidget` 收进去。
5. 在 `ProfilePage` 中新增“我的足迹”分区，先为 editor/admin 显示创建路线入口。
6. 将 `RouteDetailWidget` 从纯文本详情升级为分区布局。
7. 在路线详情中接入 `RouteMapWidget`，实现 POI marker 和路线 polyline。
8. 为 admin 新增 `AuditPage` 和待审核路线查询服务。

这样可以保持当前项目可运行，同时逐步把界面从“数据库演示客户端”提升为“城市漫游桌面应用”。
