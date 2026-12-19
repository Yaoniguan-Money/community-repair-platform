"""用户模块测试：注册、登录、登出与角色权限。"""
from django.test import TestCase
from django.urls import reverse

from .models import User


class UserModelTests(TestCase):
    """用户模型行为测试。"""

    def test_register_form_creates_normal_user(self):
        """注册表单成功创建普通用户，且无法通过表单注册为管理员。"""
        response = self.client.post(reverse('accounts:register'), {
            'username': 'newuser',
            'phone': '13800000003',
            'password1': 'Strong#Pass1',
            'password2': 'Strong#Pass1',
        })
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username='newuser')
        self.assertEqual(user.role, User.Role.USER)
        self.assertFalse(user.is_manager)

    def test_admin_role_grants_staff(self):
        """管理员角色自动获得后台登录权限。"""
        user = User.objects.create_user(username='boss', password='Admin@2026',
                                        role=User.Role.ADMIN)
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_manager)

    def test_demoted_admin_loses_staff(self):
        """管理员角色降回普通用户时同步收回后台登录权限。"""
        user = User.objects.create_user(username='exboss', password='Admin@2026',
                                        role=User.Role.ADMIN)
        user.role = User.Role.USER
        user.save()
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_manager)


class AuthFlowTests(TestCase):
    """注册 / 登录 / 登出页面流程测试。"""

    def setUp(self):
        self.credentials = {'username': 'tester', 'password': 'Strong#Pass1'}
        self.user = User.objects.create_user(**self.credentials)

    def test_login_logout_flow(self):
        """正确密码可登录，登出后回到登录页。"""
        response = self.client.post(reverse('accounts:login'), self.credentials)
        self.assertEqual(response.status_code, 302)
        self.client.post(reverse('accounts:logout'))
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 302)  # 未登录跳转登录页

    def test_wrong_password_rejected(self):
        """错误密码不允许登录。"""
        response = self.client.post(reverse('accounts:login'),
                                    {'username': 'tester', 'password': 'bad'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '用户名或密码不正确')

    def test_external_next_ignored(self):
        """登录后的 next 参数只允许站内地址，外站地址被忽略。"""
        response = self.client.post(
            reverse('accounts:login') + '?next=https://evil.example/',
            self.credentials)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('repairs:home'))
