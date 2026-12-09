from django.db.models import BooleanField, Case, Exists, OuterRef, Prefetch, Q, Value, When

from apps.chats.models.chat import Chat, ChatStatus
from apps.chats.models.message import ChatMessage
from apps.users.models import User


class ChatListService:

    @staticmethod
    def _status_filter(user, kind):
        mapping = {
            'active': {'user_statuses__is_archived': False, 'user_statuses__is_deleted': False},
            'archived': {'user_statuses__is_archived': True, 'user_statuses__is_deleted': False},
            'deleted': {'user_statuses__is_deleted': True},
        }
        filters = {
            'participants': user,
            'user_statuses__user': user,
            'user_statuses__is_visible': True,
        }
        filters.update(mapping[kind])
        return filters

    @staticmethod
    def get_chats(user, kind='active'):
        return Chat.objects.filter(**ChatListService._status_filter(user, kind)).prefetch_related(
            Prefetch('participants', queryset=User.objects.all(), to_attr='prefetched_participants'),
            Prefetch(
                'messages',
                queryset=ChatMessage.objects.select_related('sender').filter(is_deleted=False).exclude(
                    statuses__user=user,
                    statuses__is_cleared=True,
                ).order_by('-timestamp')[:1],
                to_attr='last_message',
            ),
        ).annotate(
            is_muted=Exists(ChatStatus.objects.filter(chat=OuterRef('pk'), user=user, is_muted=True)),
            is_archived=Exists(ChatStatus.objects.filter(chat=OuterRef('pk'), user=user, is_archived=True)),
            has_visible_messages=Exists(
                ChatMessage.objects.filter(chat=OuterRef('pk'), is_deleted=False).exclude(
                    Q(statuses__user=user) & Q(statuses__is_cleared=True)
                )
            ),
            has_unread_messages=Exists(
                ChatMessage.objects.filter(chat=OuterRef('pk'), is_deleted=False, is_read=False).exclude(
                    sender=user
                ).exclude(statuses__user=user, statuses__is_cleared=True)
            ),
        ).order_by(
            Case(
                When(has_unread_messages=True, then=Value(0)),
                When(has_unread_messages=False, then=Value(1)),
                output_field=BooleanField(),
            ),
            '-updated_at',
        )

    @staticmethod
    def get_counts(user):
        base = Chat.objects.filter(participants=user, user_statuses__user=user)
        return {
            'active': base.filter(
                user_statuses__is_archived=False,
                user_statuses__is_deleted=False,
                user_statuses__is_visible=True,
            ).count(),
            'archived': base.filter(
                user_statuses__is_archived=True,
                user_statuses__is_deleted=False,
            ).count(),
            'deleted': base.filter(user_statuses__is_deleted=True).count(),
        }

    @staticmethod
    def get_page(user, kind='active', per_page=50, page_number=1):
        queryset = ChatListService.get_chats(user, kind)
        counts = ChatListService.get_counts(user)
        paginator = ChatListService._paginator(queryset, per_page, counts[kind])
        return paginator.get_page(page_number), counts

    @staticmethod
    def _paginator(queryset, per_page, total_count):
        from django.core.paginator import Paginator

        class _CountCachedPaginator(Paginator):
            @property
            def count(self):
                return total_count

        return _CountCachedPaginator(queryset, per_page)
