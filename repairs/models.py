"""核心业务数据模型：社区报修工单与处理进展。"""
import uuid
from pathlib import Path

from django.conf import settings
from django.db import models
from django.utils import timezone


def repair_image_path(instance, filename):
    """按年月归档，并使用 UUID 文件名，避免暴露用户原始文件名。"""
    suffix = Path(filename).suffix.lower() or '.jpg'
    return f'repairs/{timezone.now():%Y/%m}/{uuid.uuid4().hex}{suffix}'


class RepairRequest(models.Model):
    """社区报修工单：普通用户提交，管理员派单与跟进。"""

    class Category(models.TextChoices):
        """报修类别。"""

        WATER_ELECTRIC = 'water_electric', '水电维修'
        DOOR_WINDOW = 'door_window', '门窗维修'
        FACILITY = 'facility', '公共设施'
        ELEVATOR = 'elevator', '电梯故障'
        ENVIRONMENT = 'environment', '环境卫生'
        OTHER = 'other', '其他'

    class Status(models.TextChoices):
        """工单流转状态。"""

        PENDING = 'pending', '待处理'
        PROCESSING = 'processing', '处理中'
        RESOLVED = 'resolved', '已解决'
        CLOSED = 'closed', '已关闭'

    class Priority(models.TextChoices):
        """紧急程度，由管理员评估后调整。"""

        LOW = 'low', '低'
        MEDIUM = 'medium', '中'
        HIGH = 'high', '高'

    title = models.CharField('报修标题', max_length=100)
    category = models.CharField(
        '报修类别', max_length=20,
        choices=Category.choices, default=Category.OTHER, db_index=True,
    )
    location = models.CharField('报修地点', max_length=100,
                                help_text='例如：3 栋 2 单元 501')
    description = models.TextField('问题描述', max_length=2000)
    image = models.ImageField(
        '现场照片', upload_to=repair_image_path, blank=True, null=True,
        help_text='选填，支持 jpg/png，不超过 5MB',
    )
    status = models.CharField(
        '工单状态', max_length=20,
        choices=Status.choices, default=Status.PENDING, db_index=True,
    )
    priority = models.CharField(
        '紧急程度', max_length=10,
        choices=Priority.choices, default=Priority.MEDIUM, db_index=True,
    )
    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name='报修人',
        on_delete=models.CASCADE, related_name='repair_requests',
    )
    handler = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name='处理人',
        on_delete=models.SET_NULL, related_name='handled_requests',
        blank=True, null=True,
    )
    created_at = models.DateTimeField('提交时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    resolved_at = models.DateTimeField('解决时间', blank=True, null=True)

    class Meta:
        verbose_name = '报修工单'
        verbose_name_plural = '报修工单'
        ordering = ['-created_at']

    def __str__(self):
        return f'[{self.get_status_display()}] {self.title}'

    @property
    def can_edit(self) -> bool:
        """工单未被受理前报修人可自行修改。"""
        return self.status == self.Status.PENDING

    def save(self, *args, **kwargs):
        # 状态流转到“已解决”时自动记录解决时间，保持数据一致
        if self.status in (self.Status.RESOLVED, self.Status.CLOSED):
            self.resolved_at = self.resolved_at or timezone.now()
        else:
            self.resolved_at = None
        super().save(*args, **kwargs)


class RepairComment(models.Model):
    """工单进展留言：报修人与处理方在工单下沟通。"""

    repair = models.ForeignKey(
        RepairRequest, verbose_name='所属工单',
        on_delete=models.CASCADE, related_name='comments',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name='留言人',
        on_delete=models.CASCADE, related_name='repair_comments',
    )
    content = models.TextField('留言内容', max_length=500)
    created_at = models.DateTimeField('留言时间', auto_now_add=True)

    class Meta:
        verbose_name = '工单留言'
        verbose_name_plural = '工单留言'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.author.username} 评论《{self.repair.title}》'
