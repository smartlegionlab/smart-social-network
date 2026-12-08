from datetime import timedelta

import pyotp
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.auth_logs.models import UserAuthLog
from apps.users.models import EmailVerificationToken, PasswordResetToken, User


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class PublicHeaderTests(TestCase):
    def test_login_page_offers_registration(self):
        response = self.client.get(reverse('users:login'))
        self.assertContains(response, 'Create account')

    def test_register_page_offers_sign_in(self):
        response = self.client.get(reverse('users:register'))
        self.assertContains(response, 'Sign in')


class RegistrationTests(TestCase):
    def setUp(self):
        cache.clear()
        mail.outbox = []

    def test_register_creates_unverified_user_and_sends_email(self):
        response = self.client.post(reverse('users:register'), {
            'email': 'reg@example.com',
            'first_name': 'Reg',
            'last_name': 'User',
            'password': 'Str0ngPassw0rd!',
            'password_confirm': 'Str0ngPassw0rd!',
        })
        self.assertRedirects(response, reverse('users:login'))
        user = User.objects.get(email='reg@example.com')
        self.assertFalse(user.is_email_verified)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Confirm your email', mail.outbox[0].subject)
        self.assertTrue(EmailVerificationToken.objects.filter(user=user).exists())

    def test_register_duplicate_email(self):
        User.objects.create_user(
            email='dup@example.com',
            password='Str0ngPassw0rd!',
            first_name='Dup',
            last_name='User',
        )
        response = self.client.post(reverse('users:register'), {
            'email': 'dup@example.com',
            'first_name': 'Dup',
            'last_name': 'User',
            'password': 'Str0ngPassw0rd!',
            'password_confirm': 'Str0ngPassw0rd!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('email', response.context['form'].errors)
        self.assertEqual(User.objects.filter(email='dup@example.com').count(), 1)

    def test_register_invalid_form_renders_page(self):
        response = self.client.post(reverse('users:register'), {'email': 'broken'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_register_page_for_authenticated_user(self):
        user = User.objects.create_user(
            email='auth@example.com',
            password='Str0ngPassw0rd!',
            first_name='Auth',
            last_name='User',
        )
        self.client.force_login(user)
        response = self.client.get(reverse('users:register'))
        self.assertRedirects(response, reverse('users:current_user'))


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class EmailVerificationTests(TestCase):
    def setUp(self):
        cache.clear()
        mail.outbox = []
        self.user = User.objects.create_user(
            email='verify@example.com',
            password='Str0ngPassw0rd!',
            first_name='Verify',
            last_name='User',
        )

    def test_verify_valid_token(self):
        token = EmailVerificationToken.create_token(self.user)
        response = self.client.get(reverse('users:verify_email', kwargs={'token': token.token}))
        self.assertRedirects(response, reverse('users:login'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_email_verified)
        self.assertFalse(EmailVerificationToken.objects.filter(pk=token.pk).exists())
        self.assertEqual(len(mail.outbox), 1)

    def test_verify_unknown_token(self):
        response = self.client.get(reverse('users:verify_email', kwargs={'token': 'missing'}))
        self.assertEqual(response.status_code, 404)

    def test_verify_expired_token(self):
        token = EmailVerificationToken.create_token(self.user)
        EmailVerificationToken.objects.filter(pk=token.pk).update(
            created_at=timezone.now() - timedelta(hours=48)
        )
        response = self.client.get(reverse('users:verify_email', kwargs={'token': token.token}))
        self.assertRedirects(response, reverse('users:resend_verification'), fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_email_verified)

    def test_verify_already_verified(self):
        self.user.is_email_verified = True
        self.user.save(update_fields=['is_email_verified'])
        token = EmailVerificationToken.create_token(self.user)
        response = self.client.get(reverse('users:verify_email', kwargs={'token': token.token}))
        self.assertRedirects(response, reverse('users:login'))

    def test_resend_verification(self):
        response = self.client.get(reverse('users:resend_verification'), {'email': self.user.email})
        self.assertRedirects(response, reverse('users:login'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(EmailVerificationToken.objects.filter(user=self.user).count(), 1)

    def test_resend_without_email(self):
        response = self.client.get(reverse('users:resend_verification'))
        self.assertRedirects(response, reverse('users:login'))

    def test_resend_unknown_email(self):
        response = self.client.get(reverse('users:resend_verification'), {'email': 'ghost@example.com'})
        self.assertRedirects(response, reverse('users:login'))
        self.assertEqual(len(mail.outbox), 0)

    def test_resend_rate_limit(self):
        cache.set(f'resend_verification_{self.user.email}', 3, 3600)
        self.client.get(reverse('users:resend_verification'), {'email': self.user.email})
        self.assertEqual(len(mail.outbox), 0)

    def test_resend_for_verified_user(self):
        self.user.is_email_verified = True
        self.user.save(update_fields=['is_email_verified'])
        self.client.get(reverse('users:resend_verification'), {'email': self.user.email})
        self.assertEqual(len(mail.outbox), 0)


class LoginTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email='login@example.com',
            password='Str0ngPassw0rd!',
            first_name='Login',
            last_name='User',
            is_email_verified=True,
        )

    def test_login_success(self):
        response = self.client.post(reverse('users:login'), {
            'email': self.user.email,
            'password': 'Str0ngPassw0rd!',
        })
        self.assertRedirects(response, reverse('users:current_user'))
        self.assertTrue(UserAuthLog.objects.filter(user=self.user).exists())
        self.assertEqual(int(self.client.session['_auth_user_id']), self.user.id)

    def test_login_wrong_password(self):
        response = self.client.post(reverse('users:login'), {
            'email': self.user.email,
            'password': 'wrong',
        })
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_unknown_user(self):
        response = self.client.post(reverse('users:login'), {
            'email': 'ghost@example.com',
            'password': 'Str0ngPassw0rd!',
        })
        self.assertEqual(response.status_code, 200)

    def test_login_unverified_user(self):
        self.user.is_email_verified = False
        self.user.save(update_fields=['is_email_verified'])
        response = self.client.post(reverse('users:login'), {
            'email': self.user.email,
            'password': 'Str0ngPassw0rd!',
        })
        self.assertRedirects(response, reverse('users:login'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_blocked_user(self):
        self.user.is_active = False
        self.user.save(update_fields=['is_active'])
        response = self.client.post(reverse('users:login'), {
            'email': self.user.email,
            'password': 'Str0ngPassw0rd!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_login_redirects_authenticated_user(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('users:login'))
        self.assertRedirects(response, reverse('users:current_user'))

    def test_logout(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('users:logout'))
        self.assertRedirects(response, reverse('users:login'))
        self.assertNotIn('_auth_user_id', self.client.session)


class TwoFactorLoginTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(
            email='2fa@example.com',
            password='Str0ngPassw0rd!',
            first_name='Two',
            last_name='Factor',
            is_email_verified=True,
        )
        self.secret = pyotp.random_base32()
        self.user.enable_2fa(self.secret)

    def test_login_redirects_to_verification(self):
        response = self.client.post(reverse('users:login'), {
            'email': self.user.email,
            'password': 'Str0ngPassw0rd!',
        })
        self.assertRedirects(response, reverse('users:two_factor_verify'))
        self.assertEqual(self.client.session['2fa_user_id'], self.user.id)

    def test_verify_without_session_redirects(self):
        response = self.client.get(reverse('users:two_factor_verify'))
        self.assertRedirects(response, reverse('users:login'))

    def test_verify_valid_code(self):
        session = self.client.session
        session['2fa_user_id'] = self.user.id
        session.save()
        response = self.client.post(reverse('users:two_factor_verify'), {
            'code': pyotp.TOTP(self.secret).now(),
        })
        self.assertRedirects(response, reverse('users:current_user'))
        self.assertEqual(int(self.client.session['_auth_user_id']), self.user.id)
        self.assertTrue(UserAuthLog.objects.filter(user=self.user).exists())

    def test_verify_valid_backup_code(self):
        codes = self.user.generate_backup_codes(3)
        session = self.client.session
        session['2fa_user_id'] = self.user.id
        session.save()
        response = self.client.post(reverse('users:two_factor_verify'), {'code': codes[0]})
        self.assertRedirects(response, reverse('users:current_user'))

    def test_verify_invalid_code_keeps_session(self):
        session = self.client.session
        session['2fa_user_id'] = self.user.id
        session.save()
        response = self.client.post(reverse('users:two_factor_verify'), {'code': '000000'})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(self.client.session['2fa_failed_attempts_%s' % self.user.id], 1)

    def test_too_many_attempts_resets_session(self):
        session = self.client.session
        session['2fa_user_id'] = self.user.id
        session.save()
        self.client.post(reverse('users:two_factor_verify'), {'code': '000000'})
        self.client.post(reverse('users:two_factor_verify'), {'code': '000000'})
        response = self.client.post(reverse('users:two_factor_verify'), {'code': '000000'})
        self.assertRedirects(response, reverse('users:login'))
        self.assertNotIn('2fa_user_id', self.client.session)


class TwoFactorSetupTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='setup@example.com',
            password='Str0ngPassw0rd!',
            first_name='Setup',
            last_name='User',
            is_email_verified=True,
        )
        self.client.force_login(self.user)

    def test_setup_page_generates_secret_and_qr(self):
        response = self.client.get(reverse('users:two_factor_setup'))
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.two_fa_secret)
        self.assertTrue(response.context['qr_code'])
        self.assertContains(response, 'Scan the QR code')

    def test_setup_invalid_code(self):
        self.client.get(reverse('users:two_factor_setup'))
        response = self.client.post(reverse('users:two_factor_setup'), {'verification_code': '000000'})
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_2fa_enabled)

    def test_setup_valid_code_enables_2fa(self):
        self.client.get(reverse('users:two_factor_setup'))
        self.user.refresh_from_db()
        code = pyotp.TOTP(self.user.two_fa_secret).now()
        response = self.client.post(reverse('users:two_factor_setup'), {'verification_code': code})
        self.assertRedirects(response, reverse('users:two_factor_backup_codes'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_2fa_enabled)
        self.assertEqual(len(self.user.backup_codes), 10)

    def test_setup_when_already_enabled(self):
        self.user.enable_2fa(pyotp.random_base32())
        response = self.client.get(reverse('users:two_factor_setup'))
        self.assertRedirects(response, reverse('users:two_factor_manage'))

    def test_backup_codes_shown_once(self):
        session = self.client.session
        session['backup_codes'] = ['AAAAAAAA', 'BBBBBBBB']
        session['backup_codes_shown'] = False
        session.save()
        first = self.client.get(reverse('users:two_factor_backup_codes'))
        self.assertEqual(first.status_code, 200)
        second = self.client.get(reverse('users:two_factor_backup_codes'))
        self.assertRedirects(second, reverse('users:two_factor_manage'))

    def test_manage_page(self):
        self.user.enable_2fa(pyotp.random_base32())
        self.user.generate_backup_codes(4)
        response = self.client.get(reverse('users:two_factor_manage'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['codes_left'], 4)
        self.assertTrue(response.context['is_2fa_enabled'])

    def test_regenerate_backup_codes(self):
        self.user.enable_2fa(pyotp.random_base32())
        self.client.post(reverse('users:two_factor_manage'), {'regenerate_backup_codes': '1'})
        self.user.refresh_from_db()
        self.assertEqual(len(self.user.backup_codes), 10)

    def test_disable_with_wrong_password(self):
        self.user.enable_2fa(pyotp.random_base32())
        response = self.client.post(reverse('users:two_factor_disable'), {'password': 'wrong'})
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_2fa_enabled)

    def test_disable_with_correct_password(self):
        self.user.enable_2fa(pyotp.random_base32())
        response = self.client.post(reverse('users:two_factor_disable'), {'password': 'Str0ngPassw0rd!'})
        self.assertRedirects(response, reverse('users:user_update'))
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_2fa_enabled)
        self.assertEqual(self.user.backup_codes, [])

    def test_disable_when_not_enabled(self):
        response = self.client.get(reverse('users:two_factor_disable'))
        self.assertRedirects(response, reverse('users:two_factor_manage'))


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class PasswordRecoveryTests(TestCase):
    def setUp(self):
        cache.clear()
        mail.outbox = []
        self.user = User.objects.create_user(
            email='recover@example.com',
            password='Str0ngPassw0rd!',
            first_name='Recover',
            last_name='User',
            is_email_verified=True,
        )

    def test_forgot_sends_email(self):
        response = self.client.post(reverse('users:password_forgot'), {'email': self.user.email})
        self.assertRedirects(response, reverse('users:login'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertTrue(PasswordResetToken.objects.filter(user=self.user).exists())

    def test_forgot_unknown_email_does_not_reveal(self):
        response = self.client.post(reverse('users:password_forgot'), {'email': 'ghost@example.com'})
        self.assertRedirects(response, reverse('users:login'))
        self.assertEqual(len(mail.outbox), 0)

    def test_forgot_rate_limit(self):
        cache.set(f'password_reset_attempts_{self.user.email}', 3, 3600)
        self.client.post(reverse('users:password_forgot'), {'email': self.user.email})
        self.assertEqual(len(mail.outbox), 0)

    def test_password_forgot_for_authenticated_user(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('users:password_forgot'))
        self.assertRedirects(response, reverse('users:current_user'))

    def test_reset_with_valid_token(self):
        token = PasswordResetToken.create_token(self.user)
        response = self.client.post(reverse('users:password_reset', kwargs={'token': token.token}), {
            'new_password1': 'BrandNewPass1!',
            'new_password2': 'BrandNewPass1!',
        })
        self.assertRedirects(response, reverse('users:login'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('BrandNewPass1!'))
        self.assertFalse(PasswordResetToken.objects.filter(pk=token.pk).exists())

    def test_reset_with_mismatched_passwords(self):
        token = PasswordResetToken.create_token(self.user)
        response = self.client.post(reverse('users:password_reset', kwargs={'token': token.token}), {
            'new_password1': 'BrandNewPass1!',
            'new_password2': 'DifferentPass1!',
        })
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('Str0ngPassw0rd!'))

    def test_reset_with_expired_token(self):
        token = PasswordResetToken.create_token(self.user)
        PasswordResetToken.objects.filter(pk=token.pk).update(
            created_at=timezone.now() - timedelta(hours=48)
        )
        response = self.client.get(reverse('users:password_reset', kwargs={'token': token.token}))
        self.assertRedirects(response, reverse('users:password_forgot'))

    def test_reset_with_used_token(self):
        token = PasswordResetToken.create_token(self.user)
        PasswordResetToken.objects.filter(pk=token.pk).update(is_used=True)
        response = self.client.get(reverse('users:password_reset', kwargs={'token': token.token}))
        self.assertRedirects(response, reverse('users:login'))

    def test_reset_unknown_token(self):
        response = self.client.get(reverse('users:password_reset', kwargs={'token': 'missing'}))
        self.assertEqual(response.status_code, 404)


class PasswordChangeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='change@example.com',
            password='Str0ngPassw0rd!',
            first_name='Change',
            last_name='User',
            is_email_verified=True,
        )
        self.client.force_login(self.user)

    def test_change_password(self):
        response = self.client.post(reverse('users:password_change'), {
            'old_password': 'Str0ngPassw0rd!',
            'new_password1': 'AnotherPass1!',
            'new_password2': 'AnotherPass1!',
        })
        self.assertRedirects(response, reverse('users:current_user'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('AnotherPass1!'))

    def test_change_password_wrong_old(self):
        response = self.client.post(reverse('users:password_change'), {
            'old_password': 'wrong',
            'new_password1': 'AnotherPass1!',
            'new_password2': 'AnotherPass1!',
        })
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('Str0ngPassw0rd!'))

    def test_change_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('users:password_change'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response['Location'])
