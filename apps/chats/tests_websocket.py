from channels.db import database_sync_to_async
from channels.testing import WebsocketCommunicator
from django.test import TransactionTestCase

from apps.chats.consumers import ChatConsumer
from apps.chats.models.chat import Chat
from apps.chats.models.message import ChatMessage
from apps.users.models import User


class ChatConsumerTests(TransactionTestCase):
    reset_sequences = True

    def setUp(self):
        self.first = User.objects.create_user(
            email='ws-first@example.com',
            password='Str0ngPassw0rd!',
            first_name='Socket',
            last_name='First',
            is_email_verified=True,
        )
        self.second = User.objects.create_user(
            email='ws-second@example.com',
            password='Str0ngPassw0rd!',
            first_name='Socket',
            last_name='Second',
            is_email_verified=True,
        )
        self.chat = Chat.objects.create(is_group=False)
        self.chat.participants.add(self.first, self.second)

    def communicator(self, user):
        communicator = WebsocketCommunicator(ChatConsumer.as_asgi(), f'/ws/chat/{self.chat.id}/')
        communicator.scope['url_route'] = {'kwargs': {'chat_id': str(self.chat.id)}}
        communicator.scope['user'] = user
        return communicator

    async def test_stranger_rejected(self):
        stranger = await database_sync_to_async(User.objects.create_user)(
            email='ws-stranger@example.com',
            password='Str0ngPassw0rd!',
            first_name='Socket',
            last_name='Stranger',
        )
        communicator = WebsocketCommunicator(ChatConsumer.as_asgi(), f'/ws/chat/{self.chat.id}/')
        communicator.scope['url_route'] = {'kwargs': {'chat_id': str(self.chat.id)}}
        communicator.scope['user'] = stranger
        connected, _ = await communicator.connect()
        self.assertFalse(connected)
        await communicator.disconnect()

    async def test_message_broadcast(self):
        first = self.communicator(self.first)
        connected, _ = await first.connect()
        self.assertTrue(connected)

        second = self.communicator(self.second)
        connected, _ = await second.connect()
        self.assertTrue(connected)

        await first.send_json_to({'type': 'chat_message', 'content': 'Hello socket'})

        first_payload = await first.receive_json_from(timeout=5)
        second_payload = await second.receive_json_from(timeout=5)

        self.assertEqual(first_payload['type'], 'chat_message')
        self.assertEqual(first_payload['content'], 'Hello socket')
        self.assertEqual(second_payload['content'], 'Hello socket')
        self.assertEqual(second_payload['sender_id'], self.first.id)

        count = await database_sync_to_async(ChatMessage.objects.filter(chat=self.chat).count)()
        self.assertEqual(count, 1)

        await first.disconnect()
        await second.disconnect()

    async def test_typing_event(self):
        first = self.communicator(self.first)
        await first.connect()

        second = self.communicator(self.second)
        await second.connect()

        await first.send_json_to({'type': 'typing', 'is_typing': True})
        payload = await second.receive_json_from(timeout=5)
        self.assertEqual(payload['type'], 'typing')
        self.assertTrue(payload['is_typing'])
        self.assertEqual(payload['user_id'], self.first.id)

        await first.disconnect()
        await second.disconnect()

    async def test_edit_and_delete(self):
        message = await database_sync_to_async(ChatMessage.objects.create)(
            chat=self.chat, sender=self.first, content='Original'
        )

        first = self.communicator(self.first)
        await first.connect()

        await first.send_json_to({'type': 'edit_message', 'message_id': message.id, 'content': 'Edited'})
        payload = await first.receive_json_from(timeout=5)
        self.assertEqual(payload['type'], 'edit_message')
        self.assertEqual(payload['content'], 'Edited')

        await first.send_json_to({'type': 'delete_message', 'message_id': message.id})
        payload = await first.receive_json_from(timeout=5)
        self.assertEqual(payload['type'], 'delete_message')

        await database_sync_to_async(message.refresh_from_db)()
        self.assertTrue(message.is_deleted)

        await first.disconnect()

    async def test_empty_message_ignored(self):
        first = self.communicator(self.first)
        await first.connect()

        await first.send_json_to({'type': 'chat_message', 'content': '   '})
        received = await first.receive_nothing(timeout=0.3)
        self.assertTrue(received)

        count = await database_sync_to_async(ChatMessage.objects.filter(chat=self.chat).count)()
        self.assertEqual(count, 0)

        await first.disconnect()


class IndicatorConsumerTests(TransactionTestCase):
    def test_anonymous_connection_closed_without_errors(self):
        from apps.core.consumers import NotificationConsumer

        async def run():
            communicator = WebsocketCommunicator(NotificationConsumer.as_asgi(), '/ws/notifications/')
            from django.contrib.auth.models import AnonymousUser
            communicator.scope['user'] = AnonymousUser()
            connected, _ = await communicator.connect()
            return connected

        import asyncio
        self.assertFalse(asyncio.run(run()))

    def test_authenticated_connection_accepted(self):
        from apps.core.consumers import NotificationConsumer

        user = User.objects.create_user(
            email='ws-notify@example.com',
            password='Str0ngPassw0rd!',
            first_name='Socket',
            last_name='Notify',
        )

        async def run():
            communicator = WebsocketCommunicator(NotificationConsumer.as_asgi(), '/ws/notifications/')
            communicator.scope['user'] = user
            connected, _ = await communicator.connect()
            await communicator.disconnect()
            return connected

        import asyncio
        self.assertTrue(asyncio.run(run()))
