import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from django.utils import timezone

from apps.chats.models.chat import Chat
from apps.chats.models.message import ChatMessage, ChatMessageStatus
from apps.visits.models import ProfileVisit

logger = logging.getLogger(__name__)

class ActivityIndicatorConsumer(AsyncWebsocketConsumer):
    group_name = None

    async def connect(self):
        if self.scope['user'].is_authenticated:
            self.group_name = f'counters_{self.scope["user"].id}'
            await self.channel_layer.group_add(self.group_name, self.channel_name)
            await self.accept()
            logger.info(f'User {self.scope["user"].id} connected to {self.group_name}')
            await self.send_initial_status()
        else:
            await self.close()
            logger.warning('Unauthenticated user tried to connect.')

    async def disconnect(self, close_code):
        if not getattr(self, 'group_name', None):
            return
        await self.channel_layer.group_discard(self.group_name, self.channel_name)
        logger.info('User %s disconnected from %s', self.scope['user'].id, self.group_name)

    async def send_initial_status(self):
        flags = {
            'has_unread_messages': await self.check_unread_messages(),
            'has_new_views': await self.check_new_views(),
            'has_friend_requests': await self.check_friend_requests(),
            'has_new_posts': await self.check_new_posts(),
            'has_notifications': await self.check_notifications()
        }
        await self.send(text_data=json.dumps(flags))

    @database_sync_to_async
    def check_unread_messages(self):
        return Chat.objects.for_user(self.scope["user"]).filter(unread_count__gt=0).exists()

    @database_sync_to_async
    def check_new_views(self):
        return ProfileVisit.objects.filter(visited_user=self.scope["user"], is_read=False).exists()

    @database_sync_to_async
    def check_friend_requests(self):
        return self.scope["user"].incoming_requests.exists()

    @database_sync_to_async
    def check_new_posts(self):
        return self.scope['user'].posts.filter(is_read=False).exclude(author_id=self.scope['user'].id).exists()

    @database_sync_to_async
    def check_notifications(self):
        return self.scope['user'].notices.new().exists()

    async def refresh_indicators(self, event):
        await self.send_initial_status()

class NotificationConsumer(AsyncWebsocketConsumer):
    group_name = None

    async def connect(self):
        user = self.scope['user']
        if not user.is_authenticated:
            await self.close()
            return

        self.group_name = f'notifications_{user.id}'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if not self.group_name:
            return
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        pass

    async def send_notification(self, event):
        await self.send(text_data=json.dumps(event["notification"]))
