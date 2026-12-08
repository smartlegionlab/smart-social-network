from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.friends.models import Friendship, FriendshipStatus
from apps.friends.services import FriendshipService
from apps.users.models import User


class FriendshipTestMixin:
    def setUp(self):
        self.sender = User.objects.create_user(
            email='friend-sender@example.com',
            password='Str0ngPassw0rd!',
            first_name='Friend',
            last_name='Sender',
            is_email_verified=True,
        )
        self.receiver = User.objects.create_user(
            email='friend-receiver@example.com',
            password='Str0ngPassw0rd!',
            first_name='Friend',
            last_name='Receiver',
            is_email_verified=True,
        )


class FriendshipServiceTests(FriendshipTestMixin, TestCase):
    def test_send_request(self):
        friendship = FriendshipService.send_request(self.sender, self.receiver)
        self.assertEqual(friendship.status, FriendshipStatus.PENDING)
        self.assertEqual(self.receiver.notices.count(), 0)

    def test_cannot_send_to_self(self):
        with self.assertRaises(ValidationError):
            FriendshipService.send_request(self.sender, self.sender)

    def test_duplicate_request(self):
        FriendshipService.send_request(self.sender, self.receiver)
        with self.assertRaises(ValidationError):
            FriendshipService.send_request(self.sender, self.receiver)

    def test_mutual_request_becomes_friendship(self):
        FriendshipService.send_request(self.sender, self.receiver)
        friendship = FriendshipService.send_request(self.receiver, self.sender)
        self.assertEqual(friendship.status, FriendshipStatus.ACCEPTED)

    def test_accept_request(self):
        friendship = FriendshipService.send_request(self.sender, self.receiver)
        FriendshipService.accept_request(friendship, self.receiver)
        friendship.refresh_from_db()
        self.assertEqual(friendship.status, FriendshipStatus.ACCEPTED)

    def test_accept_by_wrong_user(self):
        friendship = FriendshipService.send_request(self.sender, self.receiver)
        with self.assertRaises(ValidationError):
            FriendshipService.accept_request(friendship, self.sender)

    def test_reject_request(self):
        friendship = FriendshipService.send_request(self.sender, self.receiver)
        FriendshipService.reject_request(friendship, self.receiver)
        self.assertFalse(Friendship.objects.filter(pk=friendship.pk).exists())

    def test_cancel_request(self):
        friendship = FriendshipService.send_request(self.sender, self.receiver)
        FriendshipService.cancel_request(friendship, self.sender)
        self.assertFalse(Friendship.objects.filter(pk=friendship.pk).exists())

    def test_remove_friend(self):
        friendship = FriendshipService.send_request(self.sender, self.receiver)
        FriendshipService.accept_request(friendship, self.receiver)
        FriendshipService.remove_friend(friendship, self.receiver)
        self.assertFalse(Friendship.objects.filter(pk=friendship.pk).exists())

    def test_get_friends(self):
        friendship = FriendshipService.send_request(self.sender, self.receiver)
        FriendshipService.accept_request(friendship, self.receiver)
        self.assertEqual(list(FriendshipService.get_friends(self.sender)), [self.receiver])
        self.assertEqual(FriendshipService.get_friends_count(self.sender), 1)

    def test_incoming_and_outgoing(self):
        friendship = FriendshipService.send_request(self.sender, self.receiver)
        self.assertEqual(list(FriendshipService.get_incoming_requests(self.receiver)), [friendship])
        self.assertEqual(list(FriendshipService.get_outgoing_requests(self.sender)), [friendship])
        self.assertEqual(FriendshipService.get_incoming_requests_count(self.receiver), 1)
        self.assertEqual(FriendshipService.get_outgoing_requests_count(self.sender), 1)

    def test_get_friendship(self):
        friendship = FriendshipService.send_request(self.sender, self.receiver)
        self.assertEqual(FriendshipService.get_friendship(self.receiver, self.sender), friendship)


class FriendshipViewTests(FriendshipTestMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.sender)

    def test_send_request_view(self):
        response = self.client.get(reverse('friends:friend_request_send', kwargs={'user_id': self.receiver.id}))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Friendship.objects.filter(sender=self.sender, receiver=self.receiver).exists())

    def test_accept_view(self):
        friendship = FriendshipService.send_request(self.sender, self.receiver)
        self.client.force_login(self.receiver)
        response = self.client.get(reverse('friends:friend_request_accept', kwargs={'friendship_id': friendship.id}))
        self.assertEqual(response.status_code, 302)
        friendship.refresh_from_db()
        self.assertEqual(friendship.status, FriendshipStatus.ACCEPTED)

    def test_reject_view(self):
        friendship = FriendshipService.send_request(self.sender, self.receiver)
        self.client.force_login(self.receiver)
        self.client.get(reverse('friends:friend_request_reject', kwargs={'friendship_id': friendship.id}))
        self.assertFalse(Friendship.objects.filter(pk=friendship.pk).exists())

    def test_cancel_view(self):
        friendship = FriendshipService.send_request(self.sender, self.receiver)
        self.client.get(reverse('friends:friend_request_cancel', kwargs={'friendship_id': friendship.id}))
        self.assertFalse(Friendship.objects.filter(pk=friendship.pk).exists())

    def test_remove_friend_view(self):
        friendship = FriendshipService.send_request(self.sender, self.receiver)
        FriendshipService.accept_request(friendship, self.receiver)
        self.client.get(reverse('friends:friend_delete', kwargs={'user_id': self.receiver.id}))
        self.assertFalse(Friendship.objects.filter(pk=friendship.pk).exists())
