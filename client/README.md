# Client Module

`client/` 是 CityPulse 的 PyQt6 桌面客户端，负责登录、路线浏览、路线详情展示、路线发布、个人中心和管理员审核界面。

## 目录结构

```text
client/
├─ main.py                       # GUI 入口
├─ style_loader.py               # 加载 QSS 样式
├─ filter_presets.py             # 筛选与预设逻辑
├─ api/
│  └─ local_api.py               # 本地 API 适配层，直连 backend services
├─ map/
│  └─ static_amap_provider.py    # 地图静态配置/提供器
├─ resources/
│  ├─ auth/                      # 登录页插图、纹理等静态资源
│  ├─ avatars/                   # 本地头像资源
│  └─ map/
│     └─ amap_map.html           # WebEngine 内嵌高德地图页面
├─ styles/
│  └─ app.qss                    # 全局样式
└─ widgets/
   ├─ login_window.py            # 登录/注册窗口
   ├─ main_window.py             # 主窗口与多页切换
   ├─ home_page.py               # 首页
   ├─ explore_page.py            # 探索/地图页
   ├─ publish_route_page.py      # 路线发布页
   ├─ profile_page.py            # 我的页面
   ├─ audit_page.py              # 管理员审核页
   ├─ amap_web_view.py           # 高德地图 WebEngine 封装
   └─ ...                        # 其余 UI 组件
```

## 页面职责

| 页面/组件 | 作用 |
| --- | --- |
| `login_window.py` | 登录、注册、记住密码、keyring 集成 |
| `main_window.py` | 侧边栏导航、懒加载页面、管理员审核入口 |
| `home_page.py` | 首页路线卡片、推荐内容 |
| `explore_page.py` | 地图探索、路线详情联动 |
| `publish_route_page.py` | 创建路线、组织 POI、提交审核 |
| `profile_page.py` | 我的收藏、我创建的路线 |
| `audit_page.py` | 管理员审核待发布路线 |

## 地图机制

客户端支持两种地图模式：

### 1. 高德 Web 地图

前提：

- 安装 `PyQt6-WebEngine`
- `backend/.env` 中配置 `AMAP_WEB_KEY`

地图页面由 `client/resources/map/amap_map.html` 提供，`client/widgets/amap_web_view.py` 负责：

- 注入配置
- 建立 `QWebChannel`
- 与前端 JS 双向通信
- 同步点位、路线、选中态

### 2. 本地回退模式

当以下任一条件不满足时自动启用：

- `PyQt6-WebEngine` 无法导入
- `QWebChannel` 不可用
- `AMAP_WEB_KEY` 为空
- HTML 资源缺失

这种设计保证了课程演示时“地图不可用不等于系统不可用”。

## 启动方式

在仓库根目录执行：

```powershell
$env:PYTHONPATH = "$PWD\backend;$PWD"
python .\client\main.py
```

## 演示账号

如已执行 `scripts/update_demo_passwords.py`，可使用：

- `alice / citypulse123`
- `admin / citypulse123`

## 当前实现特点

- UI 使用 QSS 统一风格，而不是散落在各组件里写内联样式。
- 页面懒加载，降低首屏创建成本。
- 地图相关逻辑被独立封装为 `AMapWebView`，没有污染各业务页面。

## 当前风险

- 部分界面文案存在乱码迹象，说明源码编码或历史拷贝过程有问题，建议统一为 UTF-8 并逐页校正。
- 客户端与 backend 包耦合较深，未来若改为 Web API，需要重写 `api/local_api.py` 这一层。
