"""项目总路由：聚合用户系统与报修业务子路由。"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('', include('repairs.urls')),
]

# 开发环境由 Django 直接服务用户上传的媒体文件；生产环境改用云存储或 Web 服务器
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# 自定义后台站点标题
admin.site.site_header = '社区报修管理平台后台'
admin.site.site_title = '社区报修后台'
admin.site.index_title = '运营管理'
