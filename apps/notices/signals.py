from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.core.utils.websocket import push_counters, send_websocket_notification
from apps.notices.models import UserNotice


@receiver(post_save, sender=UserNotice)
def send_notification(sender, instance, created, **kwargs):
    if created:
        send_websocket_notification(instance)
        push_counters(instance.recipient_id)
