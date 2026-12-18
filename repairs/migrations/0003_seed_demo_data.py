"""空库初始化：首次迁移时生成演示账号与工单。

免费演示实例的数据库由构建产物提供，重建后是空库。把这个动作放进迁移，
保证任何一次全新部署都自带可用账号，且已有数据时不会被覆盖。
"""
import sys

from django.core.management import call_command
from django.db import migrations


def seed_demo_data(apps, schema_editor):
    # 测试库是空库，测试用例自己创建所需用户；这里不预先写入演示账号
    if 'test' in sys.argv:
        return
    User = apps.get_model('accounts', 'User')
    if User.objects.exists():
        return
    call_command('seed_demo', verbosity=0)


class Migration(migrations.Migration):

    dependencies = [
        ('repairs', '0002_alter_repairrequest_image'),
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_demo_data, migrations.RunPython.noop),
    ]
