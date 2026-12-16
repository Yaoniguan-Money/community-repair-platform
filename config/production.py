"""
Django 民生服务 Web 平台 - 生产环境配置

继承开发配置并覆盖以下内容：
- DEBUG=False
- 通过 DATABASE_URL 连接 PostgreSQL（dj-database-url）
- HTTPS 相关安全响应头（HSTS / Cookie Secure / SSL 重定向）
- 静态文件压缩存储（whitenoise）

使用方式（Heroku / Render）：
    DJANGO_SETTINGS_MODULE=config.production
    并在环境变量中提供 SECRET_KEY、DATABASE_URL、ALLOWED_HOSTS
"""

from decouple import config, Csv
import dj_database_url

from .settings import *  # noqa: F401,F403  继承开发配置

# ────────────────────────── 生产安全开关 ──────────────────────────
DEBUG = False

# 生产环境 SECRET_KEY 必须由环境变量提供，不使用默认值
SECRET_KEY = config('SECRET_KEY')
ALLOWED_HOSTS = config('ALLOWED_HOSTS', cast=Csv())

# ────────────────────────── 数据库：PostgreSQL ──────────────────────────
# 正式生产走 PostgreSQL 并强制 SSL；DATABASE_URL 指向 sqlite:/// 时走单文件数据库，
# 供没有数据库实例的免费演示环境使用，重启后数据回到构建时状态。
_database_url = config('DATABASE_URL', default='')

if _database_url.startswith('sqlite'):
    DATABASES = {'default': dj_database_url.parse(_database_url)}
else:
    DATABASES = {
        'default': dj_database_url.config(
            conn_max_age=600,      # 连接复用 600 秒，降低每请求建连开销
            ssl_require=True,      # 强制 SSL，防止传输层窃听
        )
    }

# ────────────────────────── 静态文件压缩 ──────────────────────────
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# ────────────────────────── HTTPS 与安全响应头 ──────────────────────────
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = True              # HTTP 自动跳转 HTTPS
SESSION_COOKIE_SECURE = True            # Cookie 仅 HTTPS 传输
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000          # HSTS 一年
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True      # 防 MIME 嗅探
SECURE_REFERRER_POLICY = 'same-origin'
