"""
Django 民生服务 Web 平台 - 开发环境配置
社区管理平台 / 社区报修子系统

安全说明：
- SECRET_KEY、DEBUG、ALLOWED_HOSTS 等敏感项通过 python-decouple 从 .env 读取，
  .env 已在 .gitignore 中排除，不会进入版本库。
- 生产环境请使用 config.production（见 config/production.py）。
"""

from pathlib import Path

from decouple import config, Csv
from django.contrib.messages import constants as message_constants

# 项目根目录：BASE_DIR / 'subdir'
BASE_DIR = Path(__file__).resolve().parent.parent

# ────────────────────────── 核心安全配置（从环境变量读取） ──────────────────────────
# 开发环境提供默认值以便直接 runserver；生产环境必须显式提供（见 production.py）
SECRET_KEY = config('SECRET_KEY', default='dev-insecure-key-please-replace-in-production')
DEBUG = config('DEBUG', default=True, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='127.0.0.1,localhost', cast=Csv())
# HTTPS 反向代理（Cloudflare Tunnel / Render 等）下的受信任来源
CSRF_TRUSTED_ORIGINS = config('CSRF_TRUSTED_ORIGINS', default='', cast=Csv())

# ────────────────────────── 应用注册 ──────────────────────────
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # 业务 App
    'accounts.apps.AccountsConfig',   # 用户系统：注册/登录/权限
    'repairs.apps.RepairsConfig',     # 核心业务：社区报修 CRUD
]

# ────────────────────────── 中间件 ──────────────────────────
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',          # 生产环境直接服务静态文件
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',           # CSRF 防护
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',  # 点击劫持防护
]

ROOT_URLCONF = 'config.urls'

# ────────────────────────── 模板 ──────────────────────────
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# ────────────────────────── 自定义用户模型 ──────────────────────────
AUTH_USER_MODEL = 'accounts.User'

# ────────────────────────── 数据库（开发用 SQLite） ──────────────────────────
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# ────────────────────────── 密码强度校验 ──────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ────────────────────────── 国际化 ──────────────────────────
LANGUAGE_CODE = 'zh-hans'
TIME_ZONE = 'Asia/Shanghai'
USE_I18N = True
USE_TZ = True

# Django 的 error 标签映射为 Bootstrap 的 danger 样式
MESSAGE_TAGS = {message_constants.ERROR: 'danger'}

# ────────────────────────── 静态与媒体文件 ──────────────────────────
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']        # 本地静态源目录
STATIC_ROOT = BASE_DIR / 'staticfiles'           # collectstatic 输出目录（生产）
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ────────────────────────── 登录/登出跳转 ──────────────────────────
LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/accounts/login/'
