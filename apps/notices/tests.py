import json

from django.test import TestCase
from django.urls import reverse

from apps.notices.models import UserNotice
from apps.notices.services import NoticeService
from apps.users.models import User


class NoticeTestMixin:
    def setUp(self):
        self.recipient = User.objects.create_user(
            email='notice-recipient@example.com',
            password='Str0ngPassw0rd!',
            first_name='Notice',
            last_name='Recipient',
            is_email_verified=True,
        )
        self.sender = User.objects.create_user(
            email='notice-sender@example.com',
            password='Str0ngPassw0rd!',
            first_name='Notice',
            last_name='Sender',
            is_email_verified=True,
        )

    def make_notice(self, **kwargs):
        data = {
            'recipient': self.recipient,
            'sender': self.sender,
            'message': 'Something happened',
            'notice_type': 'default',
        }
        data.update(kwargs)
        return UserNotice.objects.create(**data)


class NoticeServiceTests(NoticeTestMixin, TestCase):
    def test_create_notice(self):
        notice = NoticeService.create_notice(
            recipient=self.recipient,
            notice_type='new_message',
            message='Hello',
            sender=self.sender,
        )
        self.assertFalse(notice.is_read)

    def test_get_user_notices(self):
        self.make_notice()
        self.make_notice(recipient=self.sender)
        self.assertEqual(NoticeService.get_user_notices(self.recipient).count(), 1)

    def test_unread_count(self):
        self.make_notice()
        self.make_notice(is_read=True)
        self.assertEqual(NoticeService.get_unread_count(self.recipient), 1)

    def test_mark_as_read(self):
        notice = self.make_notice()
        self.assertTrue(NoticeService.mark_as_read(notice.id, self.recipient))
        notice.refresh_from_db()
        self.assertTrue(notice.is_read)

    def test_mark_foreign_notice(self):
        notice = self.make_notice()
        self.assertFalse(NoticeService.mark_as_read(notice.id, self.sender))

    def test_mark_all_as_read(self):
        self.make_notice()
        self.make_notice()
        self.assertEqual(NoticeService.mark_all_as_read(self.recipient), 2)
        self.assertEqual(NoticeService.get_unread_count(self.recipient), 0)

    def test_delete_notice(self):
        notice = self.make_notice()
        self.assertTrue(NoticeService.delete_notice(notice.id, self.recipient))
        self.assertFalse(UserNotice.objects.filter(pk=notice.pk).exists())

    def test_delete_foreign_notice(self):
        notice = self.make_notice()
        self.assertFalse(NoticeService.delete_notice(notice.id, self.sender))

    def test_delete_all_notices(self):
        self.make_notice()
        self.make_notice()
        self.assertEqual(NoticeService.delete_all_notices(self.recipient), 2)


class NoticeViewTests(NoticeTestMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.recipient)

    def test_read_view(self):
        notice = self.make_notice()
        response = self.client.post(
            reverse('notices:notice_read'),
            data=json.dumps({'notice_id': notice.id}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        notice.refresh_from_db()
        self.assertTrue(notice.is_read)

    def test_read_view_invalid_json(self):
        response = self.client.post(
            reverse('notices:notice_read'),
            data='{broken',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    def test_read_view_without_id(self):
        response = self.client.post(
            reverse('notices:notice_read'),
            data=json.dumps({}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    def test_read_view_foreign_notice(self):
        notice = self.make_notice(recipient=self.sender)
        response = self.client.post(
            reverse('notices:notice_read'),
            data=json.dumps({'notice_id': notice.id}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 404)

    def test_mass_read_view(self):
        self.make_notice()
        response = self.client.get(reverse('notices:notice_read_all'))
        self.assertRedirects(response, reverse('notices:notice_list'))
        self.assertEqual(NoticeService.get_unread_count(self.recipient), 0)

    def test_delete_view(self):
        notice = self.make_notice()
        response = self.client.get(reverse('notices:notice_delete', kwargs={'notice_id': notice.id}))
        self.assertRedirects(response, reverse('notices:notice_list'))
        self.assertFalse(UserNotice.objects.filter(pk=notice.pk).exists())

    def test_mass_delete_view(self):
        self.make_notice()
        response = self.client.get(reverse('notices:notice_delete_all'))
        self.assertRedirects(response, reverse('notices:notice_list'))
        self.assertEqual(UserNotice.objects.filter(recipient=self.recipient).count(), 0)
