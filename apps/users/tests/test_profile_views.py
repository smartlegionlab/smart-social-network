import io
import shutil
import tempfile

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.references.models.emoji import Emoji
from apps.users.models import User

MEDIA_ROOT = tempfile.mkdtemp()


def png_file(name='avatar.png', size=(64, 64)):
    buffer = io.BytesIO()
    Image.new('RGB', size, (13, 110, 253)).save(buffer, format='PNG')
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type='image/png')


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class ProfileViewTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = User.objects.create_user(
            email='profile@example.com',
            password='Str0ngPassw0rd!',
            first_name='Profile',
            last_name='Owner',
            is_email_verified=True,
        )
        self.other = User.objects.create_user(
            email='other@example.com',
            password='Str0ngPassw0rd!',
            first_name='Other',
            last_name='User',
            is_email_verified=True,
        )

    def test_own_profile(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('users:current_user'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['is_owner'])
        self.assertContains(response, 'Profile Owner')

    def test_own_profile_has_single_identity_block(self):
        cache.clear()
        Emoji.objects.create(code=':)', description='Smile')
        self.client.force_login(self.user)
        response = self.client.get(reverse('users:current_user'))
        content = response.content.decode()
        self.assertIn('app-composer', content)
        self.assertIn('data-emoji-picker', content)
        self.assertIn('emoji-picker-data', content)
        self.assertIn('uk-tab', content)
        self.assertIn('profile-tabs', content)
        self.assertNotIn('app-hero', content)
        self.assertIn('app-sidebar-profile', content)
        self.assertEqual(content.count('app-profile-card'), 1)

    def test_profile_by_username_redirects_owner(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('users:user_detail', kwargs={'username': self.user.username}))
        self.assertRedirects(response, reverse('users:current_user'))

    def test_other_profile(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('users:user_detail', kwargs={'username': self.other.username}))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context['is_owner'])
        content = response.content.decode()
        self.assertIn('app-composer', content)
        self.assertIn("wall", content.lower())

    def test_blocked_profile_hidden(self):
        self.other.is_active = False
        self.other.save(update_fields=['is_active'])
        self.client.force_login(self.user)
        response = self.client.get(reverse('users:user_detail', kwargs={'username': self.other.username}))
        self.assertRedirects(response, reverse('users:current_user'))

    def test_profile_requires_login(self):
        response = self.client.get(reverse('users:current_user'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response['Location'])

    def test_update_profile(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('users:user_update'), {
            'email': self.user.email,
            'first_name': 'Updated',
            'last_name': 'Owner',
            'gender': 'F',
            'about_me': 'New bio',
            'username': self.user.username,
            'phone': '',
            'city': '',
            'date_of_birth': '',
        })
        self.assertRedirects(response, reverse('users:current_user'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Updated')
        self.assertEqual(self.user.about_me, 'New bio')

    def test_search_page(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('users:users_search'), {'q': 'Other'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Other User')

    def test_search_ajax(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse('users:users_search'),
            {'q': 'Other'},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('html', response.json())
        self.assertIn('Other User', response.json()['html'])

    def test_search_ajax_without_query(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse('users:users_search'),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('Start typing', response.json()['html'])

    def test_delete_account(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('users:user_delete'))
        self.assertRedirects(response, reverse('users:login'))
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class AvatarTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='avatar@example.com',
            password='Str0ngPassw0rd!',
            first_name='Avatar',
            last_name='User',
            is_email_verified=True,
        )
        self.client.force_login(self.user)

    def test_upload_ajax(self):
        response = self.client.post(
            reverse('users:avatar_upload'),
            {'avatar': png_file()},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertIn('avatar_url', data)
        self.user.refresh_from_db()
        self.assertTrue(self.user.avatar)

    def test_upload_redirects_without_ajax(self):
        response = self.client.post(reverse('users:avatar_upload'), {'avatar': png_file()})
        self.assertRedirects(response, reverse('users:current_user'))
        self.user.refresh_from_db()
        self.assertTrue(self.user.avatar)

    def test_upload_rejects_wrong_type(self):
        file = SimpleUploadedFile('note.txt', b'plain text', content_type='text/plain')
        response = self.client.post(
            reverse('users:avatar_upload'),
            {'avatar': file},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()['status'], 'error')
        self.user.refresh_from_db()
        self.assertFalse(self.user.avatar)

    def test_upload_rejects_oversized_file(self):
        big = SimpleUploadedFile('big.png', b'0' * (5 * 1024 * 1024 + 1), content_type='image/png')
        response = self.client.post(
            reverse('users:avatar_upload'),
            {'avatar': big},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('5 MB', response.json()['message'])

    def test_upload_without_file(self):
        response = self.client.post(
            reverse('users:avatar_upload'),
            {},
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 400)

    def test_upload_requires_post(self):
        response = self.client.get(reverse('users:avatar_upload'))
        self.assertEqual(response.status_code, 405)

    def test_reset_avatar_ajax(self):
        self.client.post(reverse('users:avatar_upload'), {'avatar': png_file()})
        response = self.client.post(
            reverse('users:avatar_reset'),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'success')
        self.user.refresh_from_db()
        self.assertFalse(self.user.avatar)

    def test_reset_avatar_without_ajax(self):
        self.client.post(reverse('users:avatar_upload'), {'avatar': png_file()})
        response = self.client.post(reverse('users:avatar_reset'))
        self.assertRedirects(response, reverse('users:current_user'))

    def test_avatar_requires_login(self):
        self.client.logout()
        response = self.client.post(reverse('users:avatar_upload'), {'avatar': png_file()})
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response['Location'])
