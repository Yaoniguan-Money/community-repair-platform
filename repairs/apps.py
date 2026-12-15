from django.apps import AppConfig


class RepairsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'repairs'

    def ready(self):
        # 注册图片文件清理信号
        from . import signals  # noqa: F401
