import json
import logging

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from apps.core.services.counters import ActivityCounterService

logger = logging.getLogger(__name__)


class ActivityIndicatorConsumer(AsyncWebsocketConsumer):
    group_name = None

    async def connect(self):
        user = self.scope['user']
        if not user.is_authenticated:
            await self.close()
            return
        self.user = user
        self.group_name = f'counters_{user.id}'
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.push_counters()

    async def disconnect(self, close_code):
        if not getattr(self, 'group_name', None):
            return
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        await self.push_counters()

    async def refresh_indicators(self, event):
        await self.push_counters()

    async def counter_update(self, event):
        await self.send_counters(event.get('counters'))

    async def push_counters(self):
        await self.send_counters(await self.collect_counters())

    async def send_counters(self, counters):
        await self.send(text_data=json.dumps({'type': 'counters', 'counters': counters or {}}))

    @database_sync_to_async
    def collect_counters(self):
        return ActivityCounterService.collect(self.user).as_dict()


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
        return None

    async def send_notification(self, event):
        await self.send(text_data=json.dumps(event['notification']))
