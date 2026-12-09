from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.chats.models.chat import ChatStatus
from apps.chats.models.message import ChatMessage
from apps.core.utils.websocket import send_group_message


@receiver(post_save, sender=ChatMessage)
def message_created_handler(sender, instance, created, **kwargs):
    if created:
        chat = instance.chat
        chat.save()
        participant_ids = list(
            chat.participants.exclude(id=instance.sender.id).values_list('id', flat=True)
        )
        if not participant_ids:
            return

        ChatStatus.objects.filter(chat=chat, user_id__in=participant_ids).update(is_visible=True)
        ChatStatus.objects.bulk_create(
            [ChatStatus(chat=chat, user_id=participant_id, is_visible=True) for participant_id in participant_ids],
            ignore_conflicts=True,
        )

        notified_ids = ChatStatus.objects.filter(
            chat=chat,
            user_id__in=participant_ids,
            is_muted=False,
        ).values_list('user_id', flat=True)

        for participant_id in set(notified_ids):
            send_group_message(f'counters_{participant_id}', 'refresh_indicators')
