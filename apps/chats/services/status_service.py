from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.utils import timezone

from apps.chats.models.chat import ChatStatus
from apps.chats.models.message import ChatMessage, ChatMessageStatus


class StatusService:
    @classmethod
    def get_or_create_status(cls, chat, user, **defaults):
        if not defaults:
            defaults = {
                'is_deleted': False,
                'is_archived': False,
                'is_muted': False
            }
        return ChatStatus.objects.get_or_create(
            chat=chat,
            user=user,
            defaults=defaults
        )

    @classmethod
    def get_status(cls, chat, user):
        try:
            return ChatStatus.objects.get(
                chat=chat,
                user=user
            )
        except ObjectDoesNotExist:
            raise ObjectDoesNotExist("Chat status not found")

    @classmethod
    def toggle_archive(cls, chat, user):
        with transaction.atomic():
            status, _ = cls.get_or_create_status(chat, user)
            status.is_archived = not status.is_archived
            status.archived_at = timezone.now() if status.is_archived else None
            status.is_muted = True if status.is_archived else False
            status.save()
            return status

    @classmethod
    def toggle_mute(cls, chat, user):
        with transaction.atomic():
            status, _ = cls.get_or_create_status(chat, user)
            status.is_muted = not status.is_muted
            status.save()
            return status

    @classmethod
    def delete_chat_for_user(cls, chat, user):
        with transaction.atomic():
            status, _ = cls.get_or_create_status(chat, user)
            if status.is_deleted:
                return status

            status.is_deleted = True
            status.is_archived = False
            status.is_muted = True
            status.archived_at = None
            status.deleted_at = timezone.now()
            status.save()
            return status

    @classmethod
    def restore_chat(cls, chat, user):
        with transaction.atomic():
            status = cls.get_status(chat, user)
            status.is_deleted = False
            status.is_archived = False
            status.is_muted = False
            status.deleted_at = None
            status.archived_at = None
            status.save()
            return status

    @classmethod
    def update_or_create_status(cls, chat, user, **defaults):
        status, created = ChatStatus.objects.update_or_create(
            chat=chat,
            user=user,
            defaults=defaults
        )
        return status

    @classmethod
    @transaction.atomic
    def clear_chat(cls, chat, user):
        message_ids = list(
            ChatMessage.objects.filter(chat=chat, is_deleted=False).values_list('id', flat=True)
        )
        if not message_ids:
            chat.user_statuses.filter(user=user).update(cleared_at=timezone.now())
            return 0

        ChatMessageStatus.objects.filter(message_id__in=message_ids, user=user).update(
            is_cleared=True,
            is_deleted_for_me=False,
        )
        existing = set(
            ChatMessageStatus.objects.filter(
                message_id__in=message_ids, user=user
            ).values_list('message_id', flat=True)
        )
        new_statuses = [
            ChatMessageStatus(message_id=message_id, user=user, is_cleared=True, is_deleted_for_me=False)
            for message_id in message_ids
            if message_id not in existing
        ]
        if new_statuses:
            ChatMessageStatus.objects.bulk_create(new_statuses, batch_size=1000)

        chat.user_statuses.filter(user=user).update(cleared_at=timezone.now())
        return len(new_statuses)

    @classmethod
    @transaction.atomic
    def delete_chat(cls, chat, user):
        status, _ = cls.get_or_create_status(chat, user)
        if status.is_deleted:
            return False, False

        cls.delete_chat_for_user(chat, user)
        remaining = ChatStatus.objects.filter(chat=chat, is_deleted=False, is_visible=True).count()
        if remaining == 0:
            chat.delete()
            return True, True
        return True, False
