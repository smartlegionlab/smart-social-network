from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Q

from apps.chats.models.chat import Chat, ChatStatus
from apps.chats.models.message import ChatMessage
from apps.notices.models import UserNotice


class ChatService:

    @classmethod
    def get_or_create_private_chat(cls, initiating_user, other_user):
        with transaction.atomic():
            existing_chat = Chat.objects.filter(
                is_group=False, participants=initiating_user
            ).filter(participants=other_user).first()

            if existing_chat:
                ChatStatus.objects.update_or_create(
                    chat=existing_chat,
                    user=initiating_user,
                    defaults={'is_visible': True},
                )
                return existing_chat

            chat = Chat.objects.create(is_group=False)
            chat.participants.add(initiating_user, other_user)
            ChatStatus.objects.create(chat=chat, user=initiating_user, is_visible=True, is_initiator=True)
            ChatStatus.objects.create(chat=chat, user=other_user, is_visible=False, is_initiator=False)
            return chat

    @classmethod
    @transaction.atomic
    def create_group_chat(cls, creator, participants, name=None):
        participants = list(participants)
        unique_ids = sorted({participant.id for participant in participants if participant != creator})
        if not unique_ids:
            return None

        chat = Chat.objects.create(is_group=True, name=name)
        chat.participants.set(participants)

        for participant in participants:
            ChatStatus.objects.get_or_create(
                chat=chat,
                user=participant,
                defaults={'is_visible': True, 'is_initiator': participant == creator},
            )

        for participant in participants:
            if participant != creator:
                cls.create_notification(
                    participant,
                    creator,
                    f'{creator.full_name} added you to the chat {chat.name}',
                )

        return chat

    @staticmethod
    def create_notification(recipient, sender, message, notice_type='new_group_chat'):
        UserNotice.objects.create(recipient=recipient, sender=sender, notice_type=notice_type, message=message)

    @classmethod
    def get_user_chats(cls, user):
        return Chat.objects.filter(
            participants=user,
            user_statuses__user=user,
            user_statuses__is_visible=True,
            user_statuses__is_deleted=False,
            user_statuses__is_archived=False,
        ).annotate(
            unread_count=Count('messages', filter=Q(messages__is_read=False) & ~Q(messages__sender=user)),
            last_message_time=Exists(ChatMessage.objects.filter(chat=OuterRef('pk'))),
        ).order_by('-updated_at')

    @classmethod
    def get_deleted_chats(cls, user):
        return Chat.objects.filter(
            participants=user,
            user_statuses__user=user,
            user_statuses__is_deleted=True,
        ).prefetch_related('participants')

    @classmethod
    def get_archived_chats(cls, user):
        return Chat.objects.filter(
            participants=user,
            user_statuses__user=user,
            user_statuses__is_archived=True,
            user_statuses__is_deleted=False,
        ).prefetch_related('participants')

    @classmethod
    def create_chat_from_form(cls, creator, participant_ids, name=''):
        from apps.users.models import User

        participants = list(User.objects.filter(id__in=participant_ids).exclude(id=creator.id))
        if not participants:
            return None, 'Please select at least one participant'

        if len(participants) == 1:
            return cls.get_or_create_private_chat(creator, participants[0]), None

        chat = cls.create_group_chat(
            creator=creator,
            participants=[creator] + participants,
            name=name or f'Group chat #{Chat.objects.count() + 1}',
        )
        return chat, None
