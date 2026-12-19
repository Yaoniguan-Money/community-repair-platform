# 社区帮 · 社区报修服务平台

> Django 民生服务课程设计 —— 面向社区居民的在线报修与物业派单管理平台

## 一、项目简介

「社区帮」是一个基于 **Django 4.2 LTS** 的民生服务 Web 平台，聚焦社区报修场景：
居民在线提交报修工单（支持现场照片上传），管理员查看、派单、跟进处理进展，
全过程状态可追踪、数据可统计、结果可导出。

**演示账号**（执行 `python manage.py seed_demo` 后自动生成）：

| 角色 | 用户名 | 密码 | 权限 |
|------|--------|------|------|
| 管理员 | `admin` | `Admin@2026` | 查看全部工单、派单、导出全部数据、Django 后台 |
| 普通用户 | `zhangsan` | `User@2026` | 管理自己的报修、查看公开工单、导出自己的数据 |
| 普通用户 | `lisi` | `User@2026` | 同上 |

## 二、功能清单

### 基础必做功能
- ✅ **虚拟环境 + Git 版本管理**：`venv/` + 全程规范提交，依赖清单 `requirements.txt`
- ✅ **Django 基础架构**：项目 `config` + 业务 App `accounts` / `repairs` 拆分，路由分层，函数视图 + ORM 模型
- ✅ **用户系统**：注册、登录、登出、个人中心；自定义 User 模型区分「普通用户 / 管理员」两种角色权限
- ✅ **核心业务 CRUD**：社区报修工单的提交、查看（搜索/筛选/分页）、修改、删除，附带工单留言沟通
- ✅ **前端美化**：Bootstrap 5 本地化集成（`static/vendor/`），自定义样式与响应式布局
- ✅ **安全配置**：SECRET_KEY 等敏感项经 `.env` 分离（python-decouple），CSRF/XSS/点击劫持/SQL 注入防护齐备
- ✅ **云端部署**：已部署到 Render（免费档），线上地址 <https://community-repair-platform.onrender.com>；`render.yaml` 为 Render 蓝图，Heroku 配置保留作备选

### 拓展功能（实现 3 个，超过 1 个的最低要求）
- ✅ **文件上传**：报修现场照片上传（Pillow 校验、5MB 大小限制、按年月归档存储）
- ✅ **数据图表**：数据看板（Chart.js）—— 工单状态环形图、类别柱状图、近 7 天新增趋势线图
- ✅ **数据导出 Excel**：openpyxl 生成带表头样式的 xlsx，管理员导出全部、用户仅导出自己的

### 权限设计
| 操作 | 普通用户 | 管理员 |
|------|:-------:|:------:|
| 提交报修 | ✅ | ✅ |
| 工单留言 | 仅本人工单 | 全部工单 |
| 查看工单列表 | 自己的（可切换查看全部公开工单） | 全部 |
| 修改/删除工单 | 仅自己的，且未被受理前 | 全部 |
| 派单（状态/优先级/处理人） | ❌ | ✅ |
| 数据看板 | 自己的数据 | 全平台数据 |
| Excel 导出 | 自己的数据 | 全部数据 |
| Django 后台 | ❌ | ✅ |

## 三、技术栈

| 类别 | 选型 | 说明 |
|------|------|------|
| 后端 | Django 4.2 LTS | MTV 架构，ORM 数据建模 |
| 数据库 | SQLite（开发/免费线上演示）/ PostgreSQL（生产） | 经 `dj-database-url` 无缝切换 |
| 前端 | Bootstrap 5.3 + 原生 JS | 本地静态文件，无外网 CDN 依赖 |
| 图表 | Chart.js 4.4 | 后端聚合数据 + 前端渲染 |
| 安全 | python-decouple + WhiteNoise | 密钥分离 + 静态文件压缩服务 |
| 生产 | Gunicorn | WSGI 应用服务器 |

## 四、快速开始

### 1. 创建虚拟环境并安装依赖
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 2. 配置环境变量
```bash
# 复制示例配置
copy .env.example .env   # Windows
cp .env.example .env     # macOS / Linux
```
编辑 `.env`，将 `SECRET_KEY` 替换为随机值：
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 3. 数据库迁移并生成演示数据
```bash
python manage.py migrate
python manage.py seed_demo    # 一键生成演示账号与 24 条工单
```

### 4. 启动开发服务器
```bash
python manage.py runserver
```
访问 <http://127.0.0.1:8000/> ，用上方演示账号登录体验。

### 5. 运行测试（可选）
```bash
python manage.py test        # 22 个单元测试，覆盖认证、CRUD、权限边界、图片生命周期与拓展功能
```

## 五、云端部署

**线上地址：<https://community-repair-platform.onrender.com>**（Render 免费档，部署分支 `deploy/render`）。

### 方案 A：Render（当前采用）
1. 将本项目推送到 GitHub 仓库；
2. 在 [Render](https://render.com) 新建 **Web Service** 并连接仓库，分支选 `deploy/render`；
3. 构建命令：`pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`（已配 `seed_demo` 的自动播种迁移，无需手动填充数据）
4. 启动命令：`gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --timeout 60`
5. 环境变量：`SECRET_KEY`（Render 生成）、`DJANGO_SETTINGS_MODULE=config.production`、`ALLOWED_HOSTS=.onrender.com`、`PYTHON_VERSION=3.11.9`、`DATABASE_URL=sqlite:///db.sqlite3`（免费档无持久库时使用；改回 Render PostgreSQL 时填写平台注入连接串即可）。
> Render 免费 Web Service 闲置 15 分钟休眠，首次访问约需 50 秒唤醒。SQLite 方案下重新部署会回到构建时的演示数据（24 条工单），上传照片在实例重启后不保留；长期演示请改用永久 PostgreSQL 与对象存储。

### 方案 B：Heroku（备选）
```bash
heroku login
heroku create your-app-name
heroku config:set SECRET_KEY=你的随机密钥
heroku config:set DJANGO_SETTINGS_MODULE=config.production
heroku config:set ALLOWED_HOSTS=.herokuapp.com
heroku addons:create heroku-postgresql:essential-0
git push heroku main
heroku run python manage.py migrate
heroku open
```
> Heroku 已取消免费额度：Eco dyno + Essential-0 Postgres 约 $10/月，需绑定支付方式。
> `seed_demo` 会创建演示账号并重置演示工单；如需自己的管理员账号，再执行 `heroku run python manage.py createsuperuser`。

### 方案 C：Cloudflare Tunnel（临时公网演示）
适合答辩或临时验收，不需要改动 Django 的运行方式：
```bash
# 终端 1：保持本地服务运行
python manage.py runserver 127.0.0.1:8000

# 终端 2：启动 Cloudflare 快速隧道
cloudflared tunnel --url http://127.0.0.1:8000
```
`.env` 中补充：
```ini
ALLOWED_HOSTS=127.0.0.1,localhost,.trycloudflare.com
CSRF_TRUSTED_ORIGINS=https://*.trycloudflare.com
```
把 cloudflared 输出的 `https://xxx.trycloudflare.com` 作为访问链接。
> 快速隧道地址随进程变化，且只有本机服务和 cloudflared 持续运行时才能访问；长期稳定链接需要 Cloudflare 账号 + 命名隧道 + 自有域名。

## 六、目录结构

```
期末大作页/
├── accounts/                  # 用户系统 App：注册/登录/权限区分
│   ├── models.py              #   自定义 User（role 角色 + phone）
│   ├── forms.py               #   注册 / 登录 / 资料表单
│   ├── views.py               #   注册、登录、登出、个人中心
│   └── tests.py               #   认证与角色权限测试
├── repairs/                   # 核心业务 App：社区报修 CRUD
│   ├── models.py              #   RepairRequest 工单 + RepairComment 留言
│   ├── forms.py               #   工单 / 派单 / 留言表单
│   ├── views.py               #   CRUD、派单、看板、Excel 导出
│   ├── admin.py               #   后台管理定制
│   ├── management/commands/
│   │   └── seed_demo.py       #   一键演示数据命令
│   └── tests.py               #   权限边界与拓展功能测试
├── config/                    # 项目配置
│   ├── settings.py            #   开发环境配置（敏感项走 .env）
│   ├── production.py          #   生产环境配置（HTTPS/HSTS/PostgreSQL）
│   └── urls.py                #   总路由
├── templates/                 # 全局模板（Bootstrap 5）
├── static/                    # 静态资源（本地化 vendor + 自定义样式）
├── docs/                      # 课程提交文档
│   ├── 数据库设计说明.md
│   ├── 用户隐私与安全风险评估报告.md
│   ├── 合规开发说明.md
│   ├── 项目复盘总结.md
│   ├── 线上部署说明.md
│   ├── 附件3-个人版学生评分表+学生提交报告-蔡梓钒.docx
│   ├── screenshots/           # 成果演示截图、线上部署截图与 Git 提交日志截图
│   └── demo/                  # 演示视频
├── .env.example               # 环境变量示例（真实 .env 不入库）
├── requirements.txt           # 依赖清单
├── Procfile                   # Heroku 启动命令
├── runtime.txt                # Python 版本声明
├── app.json                   # Heroku 一键部署清单
└── render.yaml                # Render 蓝图（线上部署配置）
```

## 七、安全要点（详见 docs/安全报告）

- **密码安全**：Django PBKDF2-SHA256 加密存储，密码强度校验器强制弱口令拦截
- **密钥管理**：SECRET_KEY 走 `.env` 环境变量，`.gitignore` 排除，代码仓库零泄漏
- **攻击防护**：CSRF Token 全表单覆盖、ORM 参数化查询防注入、模板自动转义防 XSS、
  `X-Frame-Options` 防点击劫持、生产环境全站 HTTPS + HSTS
- **权限收敛**：注册接口固定普通用户角色，管理员只能由后台授予；删除操作强制 POST

## 八、成果演示

### 提交报告（基于附件3模板）
- `docs/附件3-个人版学生评分表+学生提交报告-蔡梓钒.docx`：按学校《附件3-个人版学生评分表+学生提交报告》模板填写的期末考核大作业报告，含评分表个人信息、封面、目录、项目正文与附录截图。

### 演示视频
- `docs/demo/社区帮-演示视频.mp4`：约 1 分 41 秒，完整演示平台核心业务流程。

### 功能截图与证明材料
`docs/screenshots/` 目录收录 10 张功能演示截图（首页、注册、登录、提交报修（含照片上传）、
工单详情、报修大厅、数据看板、个人中心、管理员派单、管理员全量图表），另附：
- `11-线上首页.png`：Render 线上部署访问截图；
- `12-Git提交日志.png`：Git 提交日志截图。

## 九、开源许可

仅用于课程教学演示，采用 MIT License。
