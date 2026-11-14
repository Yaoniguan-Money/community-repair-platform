"""报修模块路由。"""
from django.urls import path

from . import views

app_name = 'repairs'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('repairs/', views.repair_list, name='list'),
    path('repairs/new/', views.repair_create, name='create'),
    path('repairs/<int:pk>/', views.repair_detail, name='detail'),
    path('repairs/<int:pk>/update/', views.repair_update, name='update'),
    path('repairs/<int:pk>/delete/', views.repair_delete, name='delete'),
    path('repairs/<int:pk>/status/', views.repair_status, name='status'),
    path('repairs/<int:pk>/comment/', views.comment_add, name='comment'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('export/', views.export_excel, name='export'),
]
