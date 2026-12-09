from django.core.exceptions import PermissionDenied
from django.test import TestCase
from django.urls import reverse

from apps.chats.models.chat import Chat, ChatStatus
from apps.chats.models.message import ChatMessage
from apps.chats.services.chat_list_service import ChatListService
from apps.chats.services.chat_service import ChatService
from apps.chats.services.message_service import MessageService
from apps.chats.services.status_service import StatusService
from apps.users.models import User


class ChatTestMixin:
    def setUp(self):
        self.first = User.objects.create_user(
            email='chat-first@example.com',
            password='Str0ngPassw0rd!',
            first_name='Chat',
            last_name='First',
            is_email_verified=True,
        )
        self.second = User.objects.create_user(
            email='chat-second@example.com',
            password='Str0ngPassw0rd!',
            first_name='Chat',
            last_name='Second',
            is_email_verified=True,
        )
        self.third = User.objects.create_user(
            email='chat-third@example.com',
            password='Str0ngPassw0rd!',
            first_name='Chat',
            last_name='Third',
            is_email_verified=True,
        )
        self.chat = Chat.objects.create(is_group=False)
        self.chat.participants.add(self.first, self.second)


class ChatServiceTests(ChatTestMixin, TestCase):
    def test_get_or_create_private_chat_creates_once(self):
        chat = ChatService.get_or_create_private_chat(self.first, self.third)
        self.assertFalse(chat.is_group)
        self.assertEqual(chat.participants.count(), 2)
        self.assertEqual(ChatStatus.objects.filter(chat=chat).count(), 2)

        same = ChatService.get_or_create_private_chat(self.first, self.third)
        self.assertEqual(chat.id, same.id)
        self.assertEqual(ChatStatus.objects.filter(chat=chat).count(), 2)

    def test_get_or_create_private_chat_reuses_existing(self):
        same = ChatService.get_or_create_private_chat(self.first, self.second)
        self.assertEqual(same.id, self.chat.id)

    def test_create_group_chat(self):
        chat = ChatService.create_group_chat(
            creator=self.first,
            participants=[self.first, self.second, self.third],
            name='Team',
        )
        self.assertTrue(chat.is_group)
        self.assertEqual(chat.name, 'Team')
        self.assertEqual(chat.participants.count(), 3)

    def test_get_user_chats(self):
        ChatStatus.objects.create(chat=self.chat, user=self.first, is_visible=True)
        chats = ChatService.get_user_chats(self.first)
        self.assertEqual(chats.count(), 1)

    def test_archived_chats(self):
        ChatStatus.objects.create(chat=self.chat, user=self.first, is_visible=True, is_archived=True)
        self.assertEqual(ChatService.get_archived_chats(self.first).count(), 1)

    def test_deleted_chats(self):
        ChatStatus.objects.create(chat=self.chat, user=self.first, is_visible=False, is_deleted=True)
        self.assertEqual(ChatService.get_deleted_chats(self.first).count(), 1)


class MessageServiceTests(ChatTestMixin, TestCase):
    def test_create_message(self):
        message = MessageService.create_message(self.chat, self.first, 'Hello')
        self.assertEqual(message.content, 'Hello')
        self.assertFalse(message.is_read)

    def test_create_message_for_non_participant(self):
        with self.assertRaises(PermissionDenied):
            MessageService.create_message(self.chat, self.third, 'Intrusion')

    def test_mark_messages_as_read(self):
        MessageService.create_message(self.chat, self.first, 'Hello')
        MessageService.mark_messages_as_read(self.chat, self.second)
        self.assertTrue(ChatMessage.objects.get(chat=self.chat).is_read)

    def test_edit_message(self):
        message = MessageService.create_message(self.chat, self.first, 'Old')
        edited = MessageService.edit_message(message.id, self.first, 'New')
        self.assertEqual(edited.content, 'New')
        self.assertIsNotNone(edited.edited_at)

    def test_edit_foreign_message(self):
        message = MessageService.create_message(self.chat, self.first, 'Old')
        with self.assertRaises(PermissionDenied):
            MessageService.edit_message(message.id, self.second, 'Hacked')

    def test_delete_message(self):
        message = MessageService.create_message(self.chat, self.first, 'Bye')
        MessageService.delete_message(message.id, self.first)
        message.refresh_from_db()
        self.assertTrue(message.is_deleted)

    def test_delete_foreign_message(self):
        message = MessageService.create_message(self.chat, self.first, 'Bye')
        with self.assertRaises(PermissionDenied):
            MessageService.delete_message(message.id, self.second)


class StatusServiceTests(ChatTestMixin, TestCase):
    def test_toggle_archive(self):
        StatusService.get_or_create_status(self.chat, self.first)
        StatusService.toggle_archive(self.chat, self.first)
        self.assertTrue(ChatStatus.objects.get(chat=self.chat, user=self.first).is_archived)

    def test_toggle_mute(self):
        StatusService.get_or_create_status(self.chat, self.first)
        StatusService.toggle_mute(self.chat, self.first)
        self.assertTrue(ChatStatus.objects.get(chat=self.chat, user=self.first).is_muted)

    def test_delete_and_restore(self):
        status, _ = StatusService.get_or_create_status(self.chat, self.first)
        StatusService.delete_chat_for_user(self.chat, self.first)
        status.refresh_from_db()
        self.assertTrue(status.is_deleted)
        self.assertTrue(status.is_muted)

        StatusService.restore_chat(self.chat, self.first)
        status.refresh_from_db()
        self.assertFalse(status.is_deleted)
        self.assertFalse(status.is_muted)


class ChatViewTests(ChatTestMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.first)

    def test_start_private_chat(self):
        response = self.client.get(reverse('chats:start_private_chat', kwargs={'user_id': self.second.id}))
        self.assertEqual(response.status_code, 302)
        chat = Chat.objects.filter(is_group=False, participants=self.first).filter(participants=self.second).first()
        self.assertIsNotNone(chat)
        self.assertEqual(response['Location'], reverse('chats:chat_detail', kwargs={'chat_id': chat.id}))

    def test_start_chat_with_self(self):
        response = self.client.get(reverse('chats:start_private_chat', kwargs={'user_id': self.first.id}))
        self.assertRedirects(response, reverse('chats:active_chat_list'))

    def test_create_group_chat_view(self):
        response = self.client.post(reverse('chats:chat_create'), {
            'participants': [self.second.id, self.third.id],
            'name': 'Group',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Chat.objects.filter(name='Group', is_group=True).exists())

    def test_create_chat_without_participants(self):
        response = self.client.post(reverse('chats:chat_create'), {'name': 'Empty'})
        self.assertRedirects(response, reverse('chats:chat_create'))

    def test_message_edit_view(self):
        message = MessageService.create_message(self.chat, self.first, 'Old')
        response = self.client.post(reverse('chats:edit_message'), {
            'message_id': message.id,
            'content': 'New',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['content'], 'New')

    def test_message_edit_view_requires_content(self):
        message = MessageService.create_message(self.chat, self.first, 'Old')
        response = self.client.post(reverse('chats:edit_message'), {'message_id': message.id})
        self.assertEqual(response.status_code, 400)

    def test_message_delete_view(self):
        message = MessageService.create_message(self.chat, self.first, 'Bye')
        response = self.client.post(reverse('chats:delete_message'), {'message_id': message.id})
        self.assertEqual(response.status_code, 200)
        message.refresh_from_db()
        self.assertTrue(message.is_deleted)

    def test_toggle_archive_view(self):
        ChatStatus.objects.create(chat=self.chat, user=self.first, is_visible=True)
        response = self.client.get(reverse('chats:toggle_archive', kwargs={'chat_id': self.chat.id}))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(ChatStatus.objects.get(chat=self.chat, user=self.first).is_archived)

    def test_toggle_mute_view(self):
        ChatStatus.objects.create(chat=self.chat, user=self.first, is_visible=True)
        response = self.client.get(reverse('chats:toggle_mute', kwargs={'chat_id': self.chat.id}))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(ChatStatus.objects.get(chat=self.chat, user=self.first).is_muted)


class ChatListServiceTests(ChatTestMixin, TestCase):
    def test_counts(self):
        ChatStatus.objects.create(chat=self.chat, user=self.first, is_visible=True)
        counts = ChatListService.get_counts(self.first)
        self.assertEqual(counts['active'], 1)
        self.assertEqual(counts['archived'], 0)
        self.assertEqual(counts['deleted'], 0)

    def test_page_and_counts(self):
        ChatStatus.objects.create(chat=self.chat, user=self.first, is_visible=True)
        page_obj, counts = ChatListService.get_page(self.first, kind='active', page_number=1)
        self.assertEqual(len(list(page_obj)), 1)
        self.assertEqual(counts['active'], 1)

    def test_archived_kind(self):
        ChatStatus.objects.create(chat=self.chat, user=self.first, is_visible=True, is_archived=True)
        page_obj, _ = ChatListService.get_page(self.first, kind='archived', page_number=1)
        self.assertEqual(len(list(page_obj)), 1)

    def test_clear_chat_and_delete_chat(self):
        ChatStatus.objects.create(chat=self.chat, user=self.first, is_visible=True)
        ChatStatus.objects.create(chat=self.chat, user=self.second, is_visible=True)
        MessageService.create_message(self.chat, self.second, 'hello')
        StatusService.clear_chat(self.chat, self.first)
        deleted, removed = StatusService.delete_chat(self.chat, self.first)
        self.assertTrue(deleted)
        self.assertFalse(removed)
        self.assertTrue(ChatStatus.objects.filter(chat=self.chat, user=self.first, is_deleted=True).exists())

    def test_delete_chat_removes_empty_chat(self):
        ChatStatus.objects.create(chat=self.chat, user=self.first, is_visible=True)
        deleted, removed = StatusService.delete_chat(self.chat, self.first)
        self.assertTrue(deleted)
        self.assertTrue(removed)
        self.assertFalse(Chat.objects.filter(pk=self.chat.pk).exists())

    def test_create_chat_from_form(self):
        chat, error = ChatService.create_chat_from_form(self.first, [self.second.id])
        self.assertIsNone(error)
        self.assertFalse(chat.is_group)

    def test_create_chat_from_form_without_participants(self):
        chat, error = ChatService.create_chat_from_form(self.first, [])
        self.assertIsNone(chat)
        self.assertIn('select', error.lower())

    def test_group_chat_from_form(self):
        chat, error = ChatService.create_chat_from_form(self.first, [self.second.id, self.third.id], name='Team')
        self.assertIsNone(error)
        self.assertTrue(chat.is_group)
        self.assertEqual(chat.participants.count(), 3)
