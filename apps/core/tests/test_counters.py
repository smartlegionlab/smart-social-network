from channels.db import database_sync_to_async
from channels.layers import get_channel_layer
from channels.testing import WebsocketCommunicator
from django.contrib.auth.models import AnonymousUser
from django.test import TransactionTestCase

from apps.chats.models.chat import Chat
from apps.chats.models.message import ChatMessage
from apps.core.consumers import ActivityIndicatorConsumer
from apps.core.services.counters import COUNTER_KEYS, ActivityCounterService
from apps.friends.models import Friendship
from apps.notices.models import UserNotice
from apps.posts.models import Post
from apps.users.models import User
from apps.visits.models import ProfileVisit


class ActivityCounterServiceTests(TransactionTestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email='counters@example.com',
            password='Str0ngPassw0rd!',
            first_name='Counter',
            last_name='Owner',
            is_email_verified=True,
        )
        self.other = User.objects.create_user(
            email='counters-other@example.com',
            password='Str0ngPassw0rd!',
            first_name='Counter',
            last_name='Other',
            is_email_verified=True,
        )

    def test_empty_profile_has_zero_counters(self):
        counters = ActivityCounterService.collect(self.owner)
        self.assertEqual(counters.total, 0)
        for key in COUNTER_KEYS:
            self.assertEqual(getattr(counters, key), 0)

    def test_anonymous_user_has_zero_counters(self):
        counters = ActivityCounterService.collect(None)
        self.assertEqual(counters.total, 0)
        self.assertEqual(counters.as_dict()['latest_notifications'], [])

    def test_unread_notifications_are_counted(self):
        UserNotice.objects.create(recipient=self.owner, sender=self.other, notice_type='like', message='Liked')
        UserNotice.objects.create(recipient=self.owner, sender=self.other, notice_type='comment', message='Commented')
        read_notice = UserNotice.objects.create(
            recipient=self.owner,
            sender=self.other,
            notice_type='default',
            message='Old',
        )
        read_notice.is_read = True
        read_notice.save(update_fields=['is_read'])

        self.assertEqual(ActivityCounterService.count_notifications(self.owner), 2)

    def test_friend_requests_use_pending_status(self):
        third = User.objects.create_user(
            email='counters-third@example.com',
            password='Str0ngPassw0rd!',
            first_name='Counter',
            last_name='Third',
            is_email_verified=True,
        )
        Friendship.objects.create(sender=self.other, receiver=self.owner, status='pending')
        Friendship.objects.create(sender=self.owner, receiver=third, status='pending')
        Friendship.objects.create(sender=third, receiver=self.other, status='accepted')

        self.assertEqual(ActivityCounterService.count_friend_requests(self.owner), 1)

    def test_unread_visits_are_counted(self):
        ProfileVisit.objects.create(visitor=self.other, visited_user=self.owner, is_read=False)
        self.assertEqual(ActivityCounterService.count_new_views(self.owner), 1)

    def test_new_posts_exclude_own_posts(self):
        Post.objects.create(user=self.owner, author=self.other, content='On the wall')
        Post.objects.create(user=self.owner, author=self.owner, content='Own post')
        self.assertEqual(ActivityCounterService.count_new_posts(self.owner), 1)

    def test_unread_chats_are_counted(self):
        chat = Chat.objects.create(is_group=False)
        chat.participants.add(self.owner, self.other)
        ChatMessage.objects.create(chat=chat, sender=self.other, content='Hello')
        self.assertEqual(ActivityCounterService.count_unread_messages(self.owner), 1)

    def test_collect_returns_all_channels_and_latest(self):
        UserNotice.objects.create(recipient=self.owner, sender=self.other, notice_type='like', message='Liked')
        ProfileVisit.objects.create(visitor=self.other, visited_user=self.owner, is_read=False)
        Friendship.objects.create(sender=self.other, receiver=self.owner, status='pending')

        counters = ActivityCounterService.collect(self.owner)
        payload = counters.as_dict()

        self.assertEqual(payload['notifications'], 1)
        self.assertEqual(payload['new_views'], 1)
        self.assertEqual(payload['friend_requests'], 1)
        self.assertEqual(payload['messages'], 0)
        self.assertEqual(payload['new_posts'], 0)
        self.assertEqual(payload['total'], 3)
        self.assertEqual(len(payload['latest_notifications']), 1)
        self.assertEqual(payload['latest_notifications'][0]['sender_name'], 'Counter Other')

    def test_latest_notifications_are_limited(self):
        for index in range(ActivityCounterService.LATEST_LIMIT + 3):
            UserNotice.objects.create(
                recipient=self.owner,
                sender=self.other,
                notice_type='default',
                message=f'Notice {index}',
            )
        counters = ActivityCounterService.collect(self.owner)
        self.assertEqual(len(counters.latest_notifications), ActivityCounterService.LATEST_LIMIT)


class ActivityIndicatorConsumerTests(TransactionTestCase):
    async def test_anonymous_connection_is_rejected(self):
        communicator = WebsocketCommunicator(ActivityIndicatorConsumer.as_asgi(), '/ws/counters/')
        communicator.scope['user'] = AnonymousUser()
        communicator.scope['session'] = {}
        connected, _ = await communicator.connect()
        self.assertFalse(connected)
        await communicator.disconnect()

    async def test_connection_pushes_counters(self):
        user = await database_sync_to_async(User.objects.create_user)(
            email='ws-counters@example.com',
            password='Str0ngPassw0rd!',
            first_name='Socket',
            last_name='Counters',
            is_email_verified=True,
        )
        await database_sync_to_async(UserNotice.objects.create)(
            recipient=user,
            notice_type='default',
            message='One notice',
        )

        communicator = WebsocketCommunicator(ActivityIndicatorConsumer.as_asgi(), '/ws/counters/')
        communicator.scope['user'] = user
        connected, _ = await communicator.connect()
        self.assertTrue(connected)

        payload = await communicator.receive_json_from(timeout=5)
        self.assertEqual(payload['type'], 'counters')
        self.assertEqual(payload['counters']['notifications'], 1)
        self.assertEqual(payload['counters']['total'], 1)
        for key in COUNTER_KEYS + ('total', 'latest_notifications'):
            self.assertIn(key, payload['counters'])
        await communicator.disconnect()

    async def test_group_update_reaches_client(self):
        user = await database_sync_to_async(User.objects.create_user)(
            email='ws-counters-update@example.com',
            password='Str0ngPassw0rd!',
            first_name='Socket',
            last_name='Update',
            is_email_verified=True,
        )
        communicator = WebsocketCommunicator(ActivityIndicatorConsumer.as_asgi(), '/ws/counters/')
        communicator.scope['user'] = user
        connected, _ = await communicator.connect()
        self.assertTrue(connected)
        await communicator.receive_json_from(timeout=5)

        layer = get_channel_layer()
        await layer.group_send(
            f'counters_{user.id}',
            {'type': 'counter.update', 'counters': {'messages': 4, 'total': 4}},
        )
        payload = await communicator.receive_json_from(timeout=5)
        self.assertEqual(payload['counters']['messages'], 4)
        await communicator.disconnect()
