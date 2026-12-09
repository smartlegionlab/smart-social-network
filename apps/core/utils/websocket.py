from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

from apps.core.services.counters import ActivityCounterService


def send_websocket_notification(notification):
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    sender = notification.sender
    async_to_sync(channel_layer.group_send)(
        f'notifications_{notification.recipient_id}',
        {
            'type': 'send.notification',
            'notification': {
                'id': notification.id,
                'type': notification.notice_type,
                'title': notification.get_notice_type_display(),
                'message': notification.message,
                'sender': {
                    'id': sender.id if sender else None,
                    'name': sender.full_name if sender else 'System',
                    'avatar': sender.get_avatar_url() if sender else None,
                },
                'time_since': notification.time_since,
                'is_read': notification.is_read,
            },
        },
    )


def send_group_message(group_name, message_type):
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    async_to_sync(channel_layer.group_send)(
        group_name,
        {
            'type': message_type,
        },
    )


def push_counters(user_id):
    channel_layer = get_channel_layer()
    if channel_layer is None:
        return
    from apps.users.models import User

    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return
    counters = ActivityCounterService.collect(user).as_dict()
    async_to_sync(channel_layer.group_send)(
        f'counters_{user_id}',
        {'type': 'counter.update', 'counters': counters},
    )
