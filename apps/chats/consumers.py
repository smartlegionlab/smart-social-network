import json
import logging

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import AnonymousUser

from apps.chats.models.chat import Chat, ChatStatus
from apps.chats.services.message_service import MessageService

logger = logging.getLogger(__name__)


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope['user']
        self.chat_id = self.scope['url_route']['kwargs'].get('chat_id')
        self.group_name = f'chat_{self.chat_id}'

        if isinstance(self.user, AnonymousUser) or not self.user.is_authenticated:
            await self.close()
            return

        if not await self.is_participant():
            await self.close()
            return

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if getattr(self, 'group_name', None):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data=None, bytes_data=None):
        if not text_data:
            return

        try:
            payload = json.loads(text_data)
        except json.JSONDecodeError:
            return

        message_type = payload.get('type')

        if message_type == 'chat_message':
            await self.handle_create(payload.get('content', ''))
        elif message_type == 'edit_message':
            await self.handle_edit(payload.get('message_id'), payload.get('content', ''))
        elif message_type == 'delete_message':
            await self.handle_delete(payload.get('message_id'))
        elif message_type == 'typing':
            await self.handle_typing(bool(payload.get('is_typing')))

    async def handle_create(self, content):
        content = content.strip()
        if not content:
            return

        message = await self.create_message(content)
        if message is None:
            return

        await self.channel_layer.group_send(self.group_name, {
            'type': 'chat_message',
            'message_id': message['id'],
            'content': message['content'],
            'sender_id': message['sender_id'],
            'sender_name': message['sender_name'],
            'sender_avatar': message['sender_avatar'],
            'timestamp': message['timestamp'],
        })

    async def handle_edit(self, message_id, content):
        content = content.strip()
        if not message_id or not content:
            return

        message = await self.update_message(message_id, content)
        if message is None:
            return

        await self.channel_layer.group_send(self.group_name, {
            'type': 'edit_message',
            'message_id': message['id'],
            'content': message['content'],
            'edited_at': message['edited_at'],
        })

    async def handle_delete(self, message_id):
        if not message_id:
            return

        deleted = await self.remove_message(message_id)
        if not deleted:
            return

        await self.channel_layer.group_send(self.group_name, {
            'type': 'delete_message',
            'message_id': int(message_id),
        })

    async def handle_typing(self, is_typing):
        await self.channel_layer.group_send(self.group_name, {
            'type': 'typing',
            'user_id': self.user.id,
            'username': self.user.username,
            'is_typing': is_typing,
        })

    async def chat_message(self, event):
        await self.send(text_data=json.dumps(event))

    async def edit_message(self, event):
        await self.send(text_data=json.dumps(event))

    async def delete_message(self, event):
        await self.send(text_data=json.dumps(event))

    async def typing(self, event):
        await self.send(text_data=json.dumps(event))

    async def push_notification(self, event):
        await self.send(text_data=json.dumps(event.get('payload', {})))

    @database_sync_to_async
    def is_participant(self):
        return Chat.objects.filter(id=self.chat_id, participants=self.user).exists()

    @database_sync_to_async
    def create_message(self, content):
        chat = Chat.objects.filter(id=self.chat_id).first()
        if chat is None:
            return None

        try:
            message = MessageService.create_message(chat, self.user, content)
        except PermissionError:
            return None

        return serialize_message(message, self.user)

    @database_sync_to_async
    def update_message(self, message_id, content):
        try:
            message = MessageService.edit_message(message_id, self.user, content)
        except PermissionError:
            return None

        return {
            'id': message.id,
            'content': message.content,
            'edited_at': message.edited_at.isoformat() if message.edited_at else None,
        }

    @database_sync_to_async
    def remove_message(self, message_id):
        try:
            MessageService.delete_message(message_id, self.user)
        except PermissionError:
            return False
        return True

def serialize_message(message, sender):
    return {
        'id': message.id,
        'content': message.content,
        'sender_id': sender.id,
        'sender_name': sender.username,
        'sender_avatar': sender.get_avatar_url(),
        'timestamp': message.timestamp.isoformat(),
    }
