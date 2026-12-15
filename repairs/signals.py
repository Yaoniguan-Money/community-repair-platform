"""工单现场照片的文件生命周期清理。

数据库记录删除或图片被替换时，同步删除存储层中的旧文件，
避免留下无法再被访问、却仍占用磁盘的隐私数据。
"""
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver

from .models import RepairRequest


@receiver(post_delete, sender=RepairRequest)
def delete_image_after_repair_delete(sender, instance, **kwargs):
    """工单删除（含用户级联删除）后清理现场照片文件。"""
    if instance.image:
        instance.image.delete(save=False)


@receiver(pre_save, sender=RepairRequest)
def delete_replaced_image(sender, instance, **kwargs):
    """工单修改并替换照片时，删除被替换的旧文件。"""
    if not instance.pk:
        return
    old = sender.objects.filter(pk=instance.pk).only('image').first()
    if old and old.image and old.image.name != instance.image.name:
        old.image.delete(save=False)
