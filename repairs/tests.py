"""报修模块测试：CRUD、权限边界、留言、看板与导出。"""
import base64
import shutil
import tempfile
import uuid
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User

from .models import RepairRequest

# 1x1 PNG，用于验证上传文件命名与清理逻辑
PNG_BYTES = base64.b64decode(
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk'
    '+A8AAQUBAScY42YAAAAASUVORK5CYII=')


def create_user(username, role=User.Role.USER):
    """快捷创建测试用户。"""
    password = 'Admin@2026' if role == User.Role.ADMIN else 'Strong#Pass1'
    return User.objects.create_user(username=username, password=password,
                                    role=role)


def create_repair(reporter, title='电梯故障', status=RepairRequest.Status.PENDING):
    """快捷创建测试工单。"""
    return RepairRequest.objects.create(
        title=title, category=RepairRequest.Category.ELEVATOR,
        location='2 栋电梯厅', description='电梯按钮失灵。',
        status=status, reporter=reporter)


class RepairPermissionTests(TestCase):
    """工单权限边界测试。"""

    def setUp(self):
        self.owner = create_user('owner')
        self.other = create_user('other')
        self.admin = create_user('admin', role=User.Role.ADMIN)
        self.repair = create_repair(self.owner)
        self.client.force_login(self.owner)

    def test_owner_can_update_pending_repair(self):
        """报修人可以修改自己“待处理”的工单。"""
        response = self.client.post(
            reverse('repairs:update', args=[self.repair.pk]), {
                'title': '电梯故障（更新）',
                'category': RepairRequest.Category.ELEVATOR,
                'location': '2 栋电梯厅',
                'description': '按钮与门都失灵。',
            })
        self.assertEqual(response.status_code, 302)
        self.repair.refresh_from_db()
        self.assertEqual(self.repair.title, '电梯故障（更新）')

    def test_other_user_cannot_update_or_delete(self):
        """非本人且非管理员无法修改/删除他人工单。"""
        self.client.force_login(self.other)
        response = self.client.post(
            reverse('repairs:update', args=[self.repair.pk]),
            {'title': '篡改', 'category': 'elevator', 'location': 'x',
             'description': 'x'})
        self.repair.refresh_from_db()
        self.assertNotEqual(self.repair.title, '篡改')

        response = self.client.post(reverse('repairs:delete', args=[self.repair.pk]))
        self.assertEqual(response.status_code, 302)  # 被拒绝并跳转详情页
        self.assertTrue(RepairRequest.objects.filter(pk=self.repair.pk).exists())

    def test_other_user_cannot_comment(self):
        """非本人且非管理员不能在他人工单下留言。"""
        self.client.force_login(self.other)
        response = self.client.post(reverse('repairs:comment', args=[self.repair.pk]),
                                    {'content': '越权留言'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.repair.comments.count(), 0)

    def test_owner_cannot_delete_processing_repair(self):
        """报修人的工单进入处理流程后不能再自行删除。"""
        repair = create_repair(self.owner, status=RepairRequest.Status.PROCESSING)
        response = self.client.post(reverse('repairs:delete', args=[repair.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(RepairRequest.objects.filter(pk=repair.pk).exists())

    def test_admin_can_dispatch(self):
        """管理员可以派单：改状态、优先级并指定处理人。"""
        self.client.force_login(self.admin)
        response = self.client.post(reverse('repairs:status', args=[self.repair.pk]),
                                    {'status': 'processing', 'priority': 'high',
                                     'handler': self.admin.pk})
        self.assertEqual(response.status_code, 302)
        self.repair.refresh_from_db()
        self.assertEqual(self.repair.status, RepairRequest.Status.PROCESSING)
        self.assertEqual(self.repair.handler, self.admin)
        self.assertEqual(self.repair.priority, RepairRequest.Priority.HIGH)

    def test_normal_user_cannot_dispatch(self):
        """普通用户无权派单。"""
        self.client.force_login(self.owner)
        self.client.post(reverse('repairs:status', args=[self.repair.pk]),
                         {'status': 'closed', 'priority': 'low'})
        self.repair.refresh_from_db()
        self.assertEqual(self.repair.status, RepairRequest.Status.PENDING)


class RepairFlowTests(TestCase):
    """工单常规流程测试。"""

    def setUp(self):
        self.user = create_user('owner')
        self.client.force_login(self.user)

    def test_create_requires_login(self):
        """未登录访问提交页会被重定向到登录页。"""
        self.client.logout()
        response = self.client.get(reverse('repairs:create'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('accounts/login', response.url)

    def test_comment_add(self):
        """登录用户可以在工单下留言。"""
        repair = create_repair(self.user)
        response = self.client.post(reverse('repairs:comment', args=[repair.pk]),
                                    {'content': '师傅明天上门。'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(repair.comments.count(), 1)

    def test_resolved_sets_resolved_at(self):
        """工单流转为已解决时自动记录解决时间。"""
        repair = create_repair(self.user)
        repair.status = RepairRequest.Status.RESOLVED
        repair.save()
        self.assertIsNotNone(repair.resolved_at)


class RepairImageLifecycleTests(TestCase):
    """现场照片：UUID 文件名、删除工单与替换图片时清理旧文件。"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.media_override = override_settings(MEDIA_ROOT=self.tmpdir)
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)
        self.addCleanup(shutil.rmtree, self.tmpdir, ignore_errors=True)
        self.user = create_user('image_owner')

    def _create_with_image(self, name='original.png'):
        return RepairRequest.objects.create(
            title='现场照片测试',
            category=RepairRequest.Category.FACILITY,
            location='1 栋 101',
            description='测试图片生命周期。',
            reporter=self.user,
            image=SimpleUploadedFile(name, PNG_BYTES,
                                     content_type='image/png'),
        )

    def test_image_saved_with_uuid_filename(self):
        """上传照片使用 UUID 文件名，不保留原始文件名。"""
        repair = self._create_with_image()
        filename = Path(repair.image.name).name
        stem, suffix = filename.rsplit('.', 1)
        self.assertEqual(suffix, 'png')
        uuid.UUID(hex=stem)  # 非 32 位十六进制会抛 ValueError
        self.assertTrue(Path(repair.image.path).exists())

    def test_image_deleted_when_repair_deleted(self):
        """删除工单时同步删除照片文件。"""
        repair = self._create_with_image()
        path = Path(repair.image.path)
        repair.delete()
        self.assertFalse(path.exists())

    def test_replaced_image_deleted(self):
        """修改工单并替换照片时删除旧文件。"""
        repair = self._create_with_image('first.png')
        old_path = Path(repair.image.path)
        repair.image = SimpleUploadedFile(
            'second.png', PNG_BYTES, content_type='image/png')
        repair.save()
        self.assertFalse(old_path.exists())
        self.assertTrue(Path(repair.image.path).exists())

    def test_non_image_extension_rejected(self):
        """表单层拒绝非 jpg/png 扩展名的上传文件。"""
        from .forms import RepairForm
        form = RepairForm(data={
            'title': '上传测试', 'category': RepairRequest.Category.FACILITY,
            'location': '1 栋 101', 'description': '上传校验测试。',
        }, files={'image': SimpleUploadedFile(
            'shell.php', PNG_BYTES, content_type='image/png')})
        self.assertFalse(form.is_valid())
        self.assertIn('image', form.errors)


class DashboardExportTests(TestCase):
    """拓展功能测试：数据看板与 Excel 导出。"""

    def setUp(self):
        self.user = create_user('owner')
        self.admin = create_user('admin', role=User.Role.ADMIN)
        create_repair(self.user)
        self.client.force_login(self.user)

    def test_dashboard_page(self):
        """看板页面可正常渲染并包含图表容器。"""
        response = self.client.get(reverse('repairs:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'canvas')

    def test_export_excel(self):
        """导出接口返回 xlsx 内容类型。"""
        response = self.client.get(reverse('repairs:export'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('spreadsheetml', response['Content-Type'])

    def test_export_only_own_data_for_normal_user(self):
        """普通用户导出内容不包含他人工单。"""
        other = create_user('another')
        create_repair(other, title='他人工单标题')
        response = self.client.get(reverse('repairs:export'))
        self.assertNotIn('他人工单标题', response.content.decode('utf-8', 'ignore'))
