"""用户模块数据模型：自定义用户，支持“普通用户 / 管理员”角色区分。"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """自定义用户模型。

    在 Django 内置用户基础上扩展：
    - role：业务角色（普通用户/管理员），与 is_staff（后台登录权限）联动；
    - phone：联系电话，方便报修场景联系报修人。
    """

    class Role(models.TextChoices):
        """系统内两种业务角色。"""

        USER = 'user', '普通用户'
        ADMIN = 'admin', '管理员'

    role = models.CharField(
        '角色',
        max_length=10,
        choices=Role.choices,
        default=Role.USER,
        db_index=True,
    )
    phone = models.CharField('联系电话', max_length=20, blank=True, default='')

    class Meta:
        verbose_name = '用户'
        verbose_name_plural = '用户'
        ordering = ['-date_joined']

    def save(self, *args, **kwargs):
        # 非超级用户的后台登录权限由业务角色决定：管理员角色自动拥有 is_staff，
        # 角色降回普通用户时同步收回，避免权限残留。
        if not self.is_superuser:
            self.is_staff = self.role == self.Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def is_manager(self) -> bool:
        """是否具备管理权限（管理员角色或超级用户）。"""
        return self.role == self.Role.ADMIN or self.is_superuser

    def __str__(self):
        return f'{self.username}（{self.get_role_display()}）'
