from dataclasses import dataclass, field

from django.db import DatabaseError
from django.db.models import Q

from apps.chats.models.chat import Chat
from apps.friends.models import Friendship, FriendshipStatus
from apps.notices.models import UserNotice
from apps.posts.models import Post
from apps.visits.models import ProfileVisit


COUNTER_KEYS = (
    'messages',
    'notifications',
    'friend_requests',
    'new_posts',
    'new_views',
)


def _safe_count(queryset):
    if queryset is None:
        return 0
    try:
        return queryset.count()
    except DatabaseError:
        return 0


@dataclass
class ActivityCounters:
    messages: int = 0
    notifications: int = 0
    friend_requests: int = 0
    new_posts: int = 0
    new_views: int = 0
    latest_notifications: list = field(default_factory=list)

    @property
    def total(self):
        return sum(getattr(self, key) for key in COUNTER_KEYS)

    def as_dict(self):
        payload = {key: getattr(self, key) for key in COUNTER_KEYS}
        payload['total'] = self.total
        payload['latest_notifications'] = self.latest_notifications
        return payload


class ActivityCounterService:
    LATEST_LIMIT = 5

    @classmethod
    def collect(cls, user):
        if user is None or not getattr(user, 'is_authenticated', False):
            return ActivityCounters()
        return ActivityCounters(
            messages=cls.count_unread_messages(user),
            notifications=cls.count_notifications(user),
            friend_requests=cls.count_friend_requests(user),
            new_posts=cls.count_new_posts(user),
            new_views=cls.count_new_views(user),
            latest_notifications=cls.latest_notifications(user),
        )

    @staticmethod
    def count_unread_messages(user):
        return _safe_count(Chat.objects.for_user(user).filter(unread_count__gt=0))

    @staticmethod
    def count_notifications(user):
        return _safe_count(UserNotice.objects.filter(recipient=user, is_read=False))

    @staticmethod
    def count_friend_requests(user):
        return _safe_count(Friendship.objects.filter(receiver=user, status=FriendshipStatus.PENDING))

    @staticmethod
    def count_new_posts(user):
        return _safe_count(
            Post.objects.filter(user=user, is_read=False).exclude(
                Q(author=user) | Q(author__isnull=True)
            )
        )

    @staticmethod
    def count_new_views(user):
        return _safe_count(ProfileVisit.objects.filter(visited_user=user, is_read=False))

    @classmethod
    def latest_notifications(cls, user):
        items = (
            UserNotice.objects.filter(recipient=user, is_read=False)
            .select_related('sender')
            .order_by('-created_at')[:cls.LATEST_LIMIT]
        )
        result = []
        for notice in items:
            sender = notice.sender
            result.append({
                'id': notice.id,
                'type': notice.notice_type,
                'title': notice.get_notice_type_display(),
                'message': notice.message,
                'sender_name': sender.full_name if sender else 'System',
                'sender_avatar': sender.get_avatar_url() if sender else None,
                'created_at': notice.created_at.isoformat(),
                'time_since': notice.time_since,
            })
        return result
