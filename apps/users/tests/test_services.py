from django.test import RequestFactory, TestCase

from apps.users.models import User
from apps.users.services.account_service import AccountService
from apps.users.services.auth_service import AuthService, STATUS_OK
from apps.users.services.two_factor_service import TwoFactorService


class AccountServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='service@example.com',
            password='Str0ngPassw0rd!',
            first_name='Service',
            last_name='User',
        )

    def test_search(self):
        found = AccountService.search('Serv')
        self.assertIn(self.user, found)

    def test_friends_are_empty(self):
        self.assertEqual(AccountService.friend_count(self.user), 0)

    def test_age_without_birth_date(self):
        self.assertIsNone(AccountService.age(self.user))


class AuthServiceHelpersTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='auth-service@example.com',
            password='Str0ngPassw0rd!',
            first_name='Auth',
            last_name='Service',
            is_email_verified=True,
        )
        self.factory = RequestFactory()

    def test_login_status_ok(self):
        request = self.factory.post('/login/')
        from django.contrib.sessions.middleware import SessionMiddleware
        SessionMiddleware(lambda r: None).process_request(request)
        status, user = AuthService.login_status(request, self.user.email, 'Str0ngPassw0rd!')
        self.assertEqual(status, STATUS_OK)
        self.assertEqual(user, self.user)

    def test_login_status_invalid(self):
        request = self.factory.post('/login/')
        from django.contrib.sessions.middleware import SessionMiddleware
        SessionMiddleware(lambda r: None).process_request(request)
        status, user = AuthService.login_status(request, self.user.email, 'wrong')
        self.assertIsNone(user)


class TwoFactorServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='totp-service@example.com',
            password='Str0ngPassw0rd!',
            first_name='Totp',
            last_name='Service',
        )

    def test_secret_and_uri(self):
        secret = TwoFactorService.ensure_secret(self.user)
        self.assertTrue(secret)
        uri = TwoFactorService.provisioning_uri(self.user)
        self.assertIn('otpauth://totp/', uri)

    def test_qr_base64(self):
        uri = TwoFactorService.provisioning_uri(self.user)
        payload = TwoFactorService.qr_base64(uri)
        self.assertTrue(payload.startswith('iVBOR'))
