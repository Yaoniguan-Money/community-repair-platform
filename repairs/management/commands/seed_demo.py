"""演示数据填充命令：一键生成验收/答辩所需的账号与工单。

用法：python manage.py seed_demo
幂等：重复执行会先清空旧的演示数据，再重新生成。
"""
import random

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import User
from repairs.models import RepairComment, RepairRequest

CATEGORIES = [c[0] for c in RepairRequest.Category.choices]
LOCATIONS = ['1 栋 2 单元 301', '2 栋电梯厅', '小区东门', '3 栋地下车库',
             '中心广场', '5 栋 1 单元 502', '物业服务中心', '儿童活动区']
TITLES = [
    ('厨房水管漏水，地面积水严重', 'water_electric'),
    ('楼道声控灯不亮，夜间出行不便', 'water_electric'),
    ('单元门禁失灵，无法正常刷卡', 'door_window'),
    ('阳台窗框渗水，雨后发霉', 'door_window'),
    ('健身器材螺丝松动，存在安全隐患', 'facility'),
    ('电梯运行异响且偶发停层', 'elevator'),
    ('垃圾清运不及时，异味扰民', 'environment'),
    ('儿童滑梯立柱油漆剥落', 'facility'),
]
COMMENTS = [
    '已联系师傅上门查看，预计明天上午处理。',
    '问题已确认，正在等待配件到货。',
    '维修完成，请报修人确认使用是否恢复正常。',
    '感谢反馈，我们会持续跟进处理进展。',
]


class Command(BaseCommand):
    """seed_demo：生成 3 个演示账号与约 20 条工单数据。"""

    help = '生成演示账号与报修工单（会先清除旧演示数据）'

    def handle(self, *args, **options):
        # 1. 重置演示账号（保持幂等）
        User.objects.filter(username__in=['zhangsan', 'lisi', 'admin']).delete()
        admin = User.objects.create_superuser(
            username='admin', email='admin@demo.com', password='Admin@2026',
            role=User.Role.ADMIN, phone='13800000000')
        zhangsan = User.objects.create_user(
            username='zhangsan', email='zhangsan@demo.com', password='User@2026',
            phone='13800000001')
        lisi = User.objects.create_user(
            username='lisi', email='lisi@demo.com', password='User@2026',
            phone='13800000002')

        # 2. 生成工单：不同状态/类别/时间分布，便于图表展示
        RepairRequest.objects.all().delete()
        RepairComment.objects.all().delete()
        users = [zhangsan, lisi]
        now = timezone.now()
        created = 0
        for i, (title, category) in enumerate(TITLES * 3):
            status = random.choice(
                [RepairRequest.Status.PENDING] * 2
                + [RepairRequest.Status.PROCESSING]
                + [RepairRequest.Status.RESOLVED] * 2
                + [RepairRequest.Status.CLOSED])
            repair = RepairRequest.objects.create(
                title=f'{title}',
                category=category,
                location=random.choice(LOCATIONS),
                description=f'演示数据：{title}。请安排师傅尽快上门查看处理。',
                status=status,
                priority=random.choice(RepairRequest.Priority.values),
                reporter=users[i % 2],
                handler=admin if status != RepairRequest.Status.PENDING else None,
            )
            # created_at 为 auto_now_add 字段，创建后单独回填以拉开时间分布，
            # 让“近 7 天新增”趋势图表有真实起伏
            RepairRequest.objects.filter(pk=repair.pk).update(
                created_at=now - timezone.timedelta(
                    days=random.randint(0, 6), hours=random.randint(0, 23)),
            )
            if status != RepairRequest.Status.PENDING:
                RepairComment.objects.create(
                    repair=repair, author=admin,
                    content=random.choice(COMMENTS))
            created += 1

        self.stdout.write(self.style.SUCCESS(
            f'演示数据生成完毕：账号 admin/Admin@2026（管理员），'
            f'zhangsan、lisi/User@2026（普通用户），共 {created} 条工单。'))
