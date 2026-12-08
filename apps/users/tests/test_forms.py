from django.test import TestCase

from apps.users.forms.auth.login_form import LoginForm
from apps.users.forms.auth.password_forms import PasswordForgotForm, ResetPasswordForm
from apps.users.forms.auth.register_form import RegisterForm
from apps.users.forms.user_form import UserEditForm
from apps.users.models import User


class RegisterFormTests(TestCase):
    def payload(self, **overrides):
        data = {
            'email': 'new@example.com',
            'first_name': 'New',
            'last_name': 'User',
            'password': 'Str0ngPassw0rd!',
            'password_confirm': 'Str0ngPassw0rd!',
        }
        data.update(overrides)
        return data

    def test_valid_form(self):
        form = RegisterForm(data=self.payload())
        self.assertTrue(form.is_valid(), form.errors)

    def test_duplicate_email(self):
        User.objects.create_user(
            email='taken@example.com',
            password='Str0ngPassw0rd!',
            first_name='Old',
            last_name='User',
        )
        form = RegisterForm(data=self.payload(email='taken@example.com'))
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_password_mismatch(self):
        form = RegisterForm(data=self.payload(password_confirm='AnotherPass1!'))
        self.assertFalse(form.is_valid())

    def test_short_password(self):
        form = RegisterForm(data=self.payload(password='short', password_confirm='short'))
        self.assertFalse(form.is_valid())

    def test_widgets_have_uikit_classes(self):
        form = RegisterForm()
        self.assertIn('uk-input', form.fields['email'].widget.attrs['class'])
        self.assertIn('uk-input', form.fields['password'].widget.attrs['class'])


class LoginFormTests(TestCase):
    def test_valid(self):
        form = LoginForm(data={'email': 'a@example.com', 'password': 'secret'})
        self.assertTrue(form.is_valid(), form.errors)

    def test_invalid_email(self):
        form = LoginForm(data={'email': 'not-an-email', 'password': 'secret'})
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_required_fields(self):
        form = LoginForm(data={})
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)
        self.assertIn('password', form.errors)


class PasswordFormsTests(TestCase):
    def test_forgot_form_requires_valid_email(self):
        self.assertTrue(PasswordForgotForm(data={'email': 'a@example.com'}).is_valid())
        self.assertFalse(PasswordForgotForm(data={'email': 'broken'}).is_valid())

    def test_reset_form_valid(self):
        form = ResetPasswordForm(data={'new_password1': 'LongEnough1!', 'new_password2': 'LongEnough1!'})
        self.assertTrue(form.is_valid(), form.errors)

    def test_reset_form_mismatch(self):
        form = ResetPasswordForm(data={'new_password1': 'LongEnough1!', 'new_password2': 'OtherPass1!'})
        self.assertFalse(form.is_valid())

    def test_reset_form_short_password(self):
        form = ResetPasswordForm(data={'new_password1': 'short', 'new_password2': 'short'})
        self.assertFalse(form.is_valid())


class UserEditFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='edit@example.com',
            password='Str0ngPassw0rd!',
            first_name='Edit',
            last_name='User',
        )

    def test_update_profile(self):
        form = UserEditForm(data={
            'email': 'edit@example.com',
            'first_name': 'Edited',
            'last_name': 'User',
            'gender': 'M',
            'about_me': 'Hello',
            'username': self.user.username,
            'phone': '',
            'telegram_chat_id': '',
            'city': '',
            'date_of_birth': '',
        }, instance=self.user)
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.first_name, 'Edited')
        self.assertEqual(user.about_me, 'Hello')

    def test_phone_validation(self):
        form = UserEditForm(data={
            'email': 'edit@example.com',
            'first_name': 'Edit',
            'last_name': 'User',
            'gender': 'O',
            'username': self.user.username,
            'phone': '123',
            'telegram_chat_id': '',
            'city': '',
            'date_of_birth': '',
        }, instance=self.user)
        self.assertFalse(form.is_valid())
        self.assertIn('phone', form.errors)

    def test_two_factor_is_managed_by_totp_flow(self):
        form = UserEditForm(instance=self.user)
        self.assertNotIn('is_2fa_enabled', form.fields)
