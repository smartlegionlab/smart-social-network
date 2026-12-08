import json

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from smartpasslib.masters.smart_password_master import SmartPasswordMaster

from apps.smart_password_manager.forms.smart_password_form import SmartPasswordForm
from apps.smart_password_manager.forms.smart_password_update import SmartPasswordUpdateForm
from apps.smart_password_manager.models import SmartPassword
from apps.smart_password_manager.services import SmartPasswordService
from apps.smart_password_manager.templatetags.smart_pass_man_filters import obfuscate_public_key
from apps.users.models import User

SECRET = 'MyCatHippo2026'


class SmartPasswordTestMixin:
    def setUp(self):
        self.user = User.objects.create_user(
            email='vault@example.com',
            password='Str0ngPassw0rd!',
            first_name='Vault',
            last_name='Owner',
            is_email_verified=True,
        )
        self.other = User.objects.create_user(
            email='other-vault@example.com',
            password='Str0ngPassw0rd!',
            first_name='Other',
            last_name='User',
            is_email_verified=True,
        )
        self.public_key = SmartPasswordMaster.generate_public_key(secret=SECRET)

    def create_password(self, user=None, **kwargs):
        data = {
            'user': user or self.user,
            'description': 'GitHub',
            'public_key': self.public_key,
            'length': 16,
        }
        data.update(kwargs)
        return SmartPassword.objects.create(**data)


class SmartPasswordServiceTests(SmartPasswordTestMixin, TestCase):
    def test_create(self):
        password = SmartPasswordService.create_smart_password(self.user, 'GitHub', self.public_key, 16)
        self.assertEqual(password.description, 'GitHub')
        self.assertEqual(password.length, 16)
        self.assertEqual(password.public_key, self.public_key)

    def test_create_requires_description(self):
        with self.assertRaises(ValidationError):
            SmartPasswordService.create_smart_password(self.user, '  ', self.public_key, 16)

    def test_create_requires_public_key(self):
        with self.assertRaises(ValidationError):
            SmartPasswordService.create_smart_password(self.user, 'GitHub', '', 16)

    def test_create_rejects_short_length(self):
        with self.assertRaises(ValidationError):
            SmartPasswordService.create_smart_password(self.user, 'GitHub', self.public_key, 8)

    def test_create_rejects_long_length(self):
        with self.assertRaises(ValidationError):
            SmartPasswordService.create_smart_password(self.user, 'GitHub', self.public_key, 200)

    def test_create_rejects_duplicate(self):
        SmartPasswordService.create_smart_password(self.user, 'GitHub', self.public_key, 16)
        with self.assertRaises(ValidationError):
            SmartPasswordService.create_smart_password(self.user, 'GitHub copy', self.public_key, 16)

    def test_same_public_key_allowed_for_other_user(self):
        SmartPasswordService.create_smart_password(self.user, 'GitHub', self.public_key, 16)
        password = SmartPasswordService.create_smart_password(self.other, 'GitHub', self.public_key, 16)
        self.assertEqual(password.user, self.other)

    def test_list_only_own_passwords(self):
        self.create_password()
        self.create_password(user=self.other, description='Other')
        self.assertEqual(SmartPasswordService.get_user_smart_passwords(self.user).count(), 1)

    def test_generate_with_correct_secret(self):
        password = self.create_password()
        generated = SmartPasswordService.generate_password(password.pk, self.user, SECRET)
        self.assertEqual(generated, SmartPasswordMaster.generate_smart_password(secret=SECRET, length=16))

    def test_generate_with_wrong_secret(self):
        password = self.create_password()
        with self.assertRaises(ValidationError):
            SmartPasswordService.generate_password(password.pk, self.user, 'WrongSecret12345')

    def test_generate_foreign_password(self):
        password = self.create_password()
        with self.assertRaises(ValidationError):
            SmartPasswordService.generate_password(password.pk, self.other, SECRET)

    def test_delete(self):
        password = self.create_password()
        SmartPasswordService.delete_smart_password(password.pk, self.user)
        self.assertFalse(SmartPassword.objects.filter(pk=password.pk).exists())

    def test_delete_foreign_password(self):
        password = self.create_password()
        with self.assertRaises(ValidationError):
            SmartPasswordService.delete_smart_password(password.pk, self.other)
        self.assertTrue(SmartPassword.objects.filter(pk=password.pk).exists())


class SmartPasswordFormTests(TestCase):
    def test_form_rejects_short_secret(self):
        form = SmartPasswordForm(data={'description': 'Test', 'secret_phrase': 'short', 'length': 16})
        self.assertFalse(form.is_valid())
        self.assertIn('secret_phrase', form.errors)

    def test_form_accepts_valid_data(self):
        form = SmartPasswordForm(data={'description': 'Test', 'secret_phrase': SECRET, 'length': 16})
        self.assertTrue(form.is_valid(), form.errors)

    def test_update_form(self):
        form = SmartPasswordUpdateForm(data={'description': 'Renamed', 'length': 24})
        self.assertTrue(form.is_valid(), form.errors)


class SmartPasswordFilterTests(TestCase):
    def test_obfuscate_public_key(self):
        self.assertEqual(obfuscate_public_key('abcdefghijkl'), 'abcd****ijkl')
        self.assertEqual(obfuscate_public_key('short'), 'short')


class SmartPasswordApiTests(SmartPasswordTestMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def test_create_via_api(self):
        response = self.client.post(
            reverse('app_hub:smart_password_manager:api_create'),
            data=json.dumps({
                'description': 'API entry',
                'length': 20,
                'public_key': self.public_key,
            }),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])
        self.assertTrue(SmartPassword.objects.filter(description='API entry').exists())

    def test_create_with_invalid_json(self):
        response = self.client.post(
            reverse('app_hub:smart_password_manager:api_create'),
            data='{broken',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    def test_create_with_missing_fields(self):
        response = self.client.post(
            reverse('app_hub:smart_password_manager:api_create'),
            data=json.dumps({'description': ''}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('error', response.json())

    def test_create_requires_login(self):
        self.client.logout()
        response = self.client.post(
            reverse('app_hub:smart_password_manager:api_create'),
            data=json.dumps({'description': 'x', 'length': 16, 'public_key': self.public_key}),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 302)

    def test_export(self):
        self.create_password()
        self.create_password(user=self.other, description='Other')
        response = self.client.get(reverse('app_hub:smart_password_manager:api_export'))
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('_metadata', data)
        self.assertEqual(data['_metadata']['count'], 1)
        self.assertIn(self.public_key, data)

    def test_import(self):
        second_key = SmartPasswordMaster.generate_public_key(secret='AnotherSecret2026')
        payload = {
            '_metadata': {'app_name': 'test'},
            second_key: {'public_key': second_key, 'description': 'Imported', 'length': 18},
        }
        response = self.client.post(
            reverse('app_hub:smart_password_manager:api_import'),
            data=json.dumps(payload),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        result = response.json()
        self.assertEqual(result['added'], 1)
        self.assertTrue(SmartPassword.objects.filter(description='Imported', user=self.user).exists())

    def test_import_skips_duplicates(self):
        self.create_password()
        payload = {
            self.public_key: {'public_key': self.public_key, 'description': 'Duplicate', 'length': 16},
        }
        response = self.client.post(
            reverse('app_hub:smart_password_manager:api_import'),
            data=json.dumps(payload),
            content_type='application/json',
        )
        self.assertEqual(response.json()['skipped'], 1)

    def test_import_counts_invalid(self):
        payload = {
            'broken': {'public_key': 'broken', 'description': '', 'length': 16},
            'other': {'public_key': 'other', 'description': 'Bad length', 'length': 4},
            'plain': 'not-a-dict',
        }
        response = self.client.post(
            reverse('app_hub:smart_password_manager:api_import'),
            data=json.dumps(payload),
            content_type='application/json',
        )
        self.assertEqual(response.json()['invalid'], 3)
        self.assertEqual(response.json()['added'], 0)

    def test_import_invalid_json(self):
        response = self.client.post(
            reverse('app_hub:smart_password_manager:api_import'),
            data='{broken',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)


class SmartPasswordViewTests(SmartPasswordTestMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def test_list_page(self):
        self.create_password()
        response = self.client.get(reverse('app_hub:smart_password_manager:smart_password_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'GitHub')

    def test_list_page_empty(self):
        response = self.client.get(reverse('app_hub:smart_password_manager:smart_password_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No smart passwords yet')

    def test_create_page(self):
        response = self.client.get(reverse('app_hub:smart_password_manager:smart_password_create'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'smartpasslib.js')

    def test_generate_page(self):
        password = self.create_password()
        response = self.client.get(
            reverse('app_hub:smart_password_manager:smart_password_generate', kwargs={'smart_pass_id': password.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, password.description)

    def test_generate_foreign_password_returns_404(self):
        password = self.create_password()
        self.client.force_login(self.other)
        response = self.client.get(
            reverse('app_hub:smart_password_manager:smart_password_generate', kwargs={'smart_pass_id': password.pk})
        )
        self.assertEqual(response.status_code, 404)

    def test_update_page(self):
        password = self.create_password()
        response = self.client.get(
            reverse('app_hub:smart_password_manager:smart_password_update', kwargs={'smart_pass_id': password.pk})
        )
        self.assertEqual(response.status_code, 200)

    def test_update_submit(self):
        password = self.create_password()
        response = self.client.post(
            reverse('app_hub:smart_password_manager:smart_password_update', kwargs={'smart_pass_id': password.pk}),
            {'description': 'Renamed', 'length': 24},
        )
        self.assertRedirects(response, reverse('app_hub:smart_password_manager:smart_password_list'))
        password.refresh_from_db()
        self.assertEqual(password.description, 'Renamed')
        self.assertEqual(password.length, 24)

    def test_update_foreign_password_returns_404(self):
        password = self.create_password()
        self.client.force_login(self.other)
        response = self.client.get(
            reverse('app_hub:smart_password_manager:smart_password_update', kwargs={'smart_pass_id': password.pk})
        )
        self.assertEqual(response.status_code, 404)

    def test_delete(self):
        password = self.create_password()
        response = self.client.get(
            reverse('app_hub:smart_password_manager:smart_password_delete', kwargs={'smart_pass_id': password.pk})
        )
        self.assertRedirects(response, reverse('app_hub:smart_password_manager:smart_password_list'))
        self.assertFalse(SmartPassword.objects.filter(pk=password.pk).exists())

    def test_delete_foreign_password_keeps_record(self):
        password = self.create_password()
        self.client.force_login(self.other)
        self.client.get(
            reverse('app_hub:smart_password_manager:smart_password_delete', kwargs={'smart_pass_id': password.pk})
        )
        self.assertTrue(SmartPassword.objects.filter(pk=password.pk).exists())

    def test_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse('app_hub:smart_password_manager:smart_password_list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response['Location'])
