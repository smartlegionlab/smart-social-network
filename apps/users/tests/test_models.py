from datetime import timedelta

import pyotp
from django.test import TestCase
from django.utils import timezone

from apps.users.models import EmailVerificationToken, PasswordResetToken, User


class UserModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='user@example.com',
            password='Str0ngPassw0rd!',
            first_name='John',
            last_name='Doe',
        )

    def test_new_user_defaults(self):
        self.assertFalse(self.user.is_email_verified)
        self.assertFalse(self.user.is_2fa_enabled)
        self.assertEqual(self.user.backup_codes, [])
        self.assertIsNone(self.user.two_fa_secret)

    def test_username_is_generated(self):
        self.assertEqual(self.user.username, f'user{self.user.id}')

    def test_full_name(self):
        self.assertEqual(self.user.full_name, 'John Doe')

    def test_default_avatar(self):
        self.assertIn('default_avatar.png', self.user.get_avatar_url())

    def test_enable_and_disable_2fa(self):
        secret = pyotp.random_base32()
        self.user.enable_2fa(secret)
        self.assertTrue(self.user.is_2fa_enabled)
        self.assertEqual(self.user.two_fa_secret, secret)

        self.user.disable_2fa()
        self.assertFalse(self.user.is_2fa_enabled)
        self.assertIsNone(self.user.two_fa_secret)
        self.assertEqual(self.user.backup_codes, [])

    def test_verify_totp(self):
        secret = pyotp.random_base32()
        self.user.enable_2fa(secret)
        totp = pyotp.TOTP(secret)
        self.assertTrue(self.user.verify_totp(totp.now()))
        self.assertFalse(self.user.verify_totp('000000'))

    def test_verify_totp_without_secret(self):
        self.assertFalse(self.user.verify_totp('123456'))

    def test_backup_codes_are_hashed_and_single_use(self):
        codes = self.user.generate_backup_codes(5)
        self.assertEqual(len(codes), 5)
        self.assertEqual(len(set(codes)), 5)
        self.assertEqual(len(self.user.backup_codes), 5)
        self.assertNotIn(codes[0], self.user.backup_codes)

        self.assertTrue(self.user.verify_backup_code(codes[0]))
        self.assertEqual(len(self.user.backup_codes), 4)
        self.assertFalse(self.user.verify_backup_code(codes[0]))

    def test_verify_unknown_backup_code(self):
        self.user.generate_backup_codes(2)
        self.assertFalse(self.user.verify_backup_code('WRONGCOD'))

    def test_switch_activity(self):
        self.assertTrue(self.user.is_active)
        self.user.switch_activity()
        self.assertFalse(self.user.is_active)


class EmailVerificationTokenTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='verify@example.com',
            password='Str0ngPassw0rd!',
            first_name='Jane',
            last_name='Doe',
        )

    def test_create_token(self):
        token = EmailVerificationToken.create_token(self.user)
        self.assertTrue(token.is_valid())
        self.assertFalse(token.is_used)

    def test_create_token_replaces_previous(self):
        first = EmailVerificationToken.create_token(self.user)
        second = EmailVerificationToken.create_token(self.user)
        self.assertNotEqual(first.token, second.token)
        self.assertEqual(EmailVerificationToken.objects.filter(user=self.user).count(), 1)

    def test_expired_token(self):
        token = EmailVerificationToken.create_token(self.user)
        EmailVerificationToken.objects.filter(pk=token.pk).update(
            created_at=timezone.now() - timedelta(hours=25)
        )
        token.refresh_from_db()
        self.assertFalse(token.is_valid())

    def test_use_token_deletes_it(self):
        token = EmailVerificationToken.create_token(self.user)
        token.use_token()
        self.assertFalse(EmailVerificationToken.objects.filter(pk=token.pk).exists())

    def test_cleanup_expired(self):
        token = EmailVerificationToken.create_token(self.user)
        EmailVerificationToken.objects.filter(pk=token.pk).update(
            created_at=timezone.now() - timedelta(hours=30)
        )
        self.assertEqual(EmailVerificationToken.cleanup_expired(), 1)


class PasswordResetTokenTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='reset@example.com',
            password='Str0ngPassw0rd!',
            first_name='Jane',
            last_name='Doe',
        )

    def test_create_and_use(self):
        token = PasswordResetToken.create_token(self.user)
        self.assertTrue(token.is_valid())
        token.use_token()
        self.assertFalse(PasswordResetToken.objects.filter(pk=token.pk).exists())

    def test_used_token_is_invalid(self):
        token = PasswordResetToken.create_token(self.user)
        PasswordResetToken.objects.filter(pk=token.pk).update(is_used=True)
        token.refresh_from_db()
        self.assertFalse(token.is_valid())

    def test_expired_token(self):
        token = PasswordResetToken.create_token(self.user)
        PasswordResetToken.objects.filter(pk=token.pk).update(
            created_at=timezone.now() - timedelta(hours=48)
        )
        token.refresh_from_db()
        self.assertFalse(token.is_valid())

    def test_cleanup_expired(self):
        token = PasswordResetToken.create_token(self.user)
        PasswordResetToken.objects.filter(pk=token.pk).update(
            created_at=timezone.now() - timedelta(hours=48)
        )
        self.assertEqual(PasswordResetToken.cleanup_expired(), 1)
