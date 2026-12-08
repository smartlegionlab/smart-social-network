import io
import shutil
import tempfile

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.user_images.models import UserImage, UserImageComment
from apps.user_images.services import UserImageService
from apps.users.models import User

MEDIA_ROOT = tempfile.mkdtemp()


def image_file(name='photo.png'):
    buffer = io.BytesIO()
    Image.new('RGB', (32, 32), (13, 110, 253)).save(buffer, format='PNG')
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type='image/png')


class ImageTestMixin:
    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user(
            email='image-owner@example.com',
            password='Str0ngPassw0rd!',
            first_name='Image',
            last_name='Owner',
            is_email_verified=True,
        )
        self.viewer = User.objects.create_user(
            email='image-viewer@example.com',
            password='Str0ngPassw0rd!',
            first_name='Image',
            last_name='Viewer',
            is_email_verified=True,
        )
        self.image = UserImage.objects.create(
            title='Photo',
            image=image_file(),
            uploaded_by=self.owner,
            is_visible=True,
        )


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class ImageServiceTests(ImageTestMixin, TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)

    def test_get_user_images(self):
        images = UserImageService.get_user_images(self.owner.id, self.viewer)
        self.assertEqual(images.count(), 1)

    def test_private_image_hidden_from_others(self):
        self.image.is_visible = False
        self.image.save(update_fields=['is_visible'])
        images = UserImageService.get_user_images(self.owner.id, self.viewer)
        self.assertEqual(images.count(), 0)

    def test_private_image_visible_to_owner(self):
        self.image.is_visible = False
        self.image.save(update_fields=['is_visible'])
        images = UserImageService.get_user_images(self.owner.id, self.owner, is_current_user=True)
        self.assertEqual(images.count(), 1)

    def test_toggle_image_like(self):
        first = UserImageService.toggle_image_like(self.image.id, self.viewer)
        self.assertTrue(first['liked'])
        self.assertEqual(first['likes_count'], 1)
        second = UserImageService.toggle_image_like(self.image.id, self.viewer)
        self.assertFalse(second['liked'])

    def test_toggle_missing_image_like(self):
        with self.assertRaises(ValidationError):
            UserImageService.toggle_image_like(999999, self.viewer)

    def test_comment_flow(self):
        comment = UserImageService.create_comment(self.image.id, self.viewer, {'content': 'Nice'})
        self.assertEqual(comment.author, self.viewer)

        updated = UserImageService.update_comment(comment.id, self.viewer, {'content': 'Edited'})
        self.assertEqual(updated.content, 'Edited')

        with self.assertRaises(ValidationError):
            UserImageService.update_comment(comment.id, self.owner, {'content': 'Nope'})

        liked = UserImageService.toggle_comment_like(comment.id, self.owner)
        self.assertTrue(liked['liked'])

        self.assertTrue(UserImageService.delete_comment(comment.id, self.viewer))

    def test_update_image(self):
        updated = UserImageService.update_image(
            self.image.id, self.owner, title='New title', description='New description'
        )
        self.assertEqual(updated.title, 'New title')
        self.assertEqual(updated.description, 'New description')

    def test_update_foreign_image(self):
        with self.assertRaises(ValidationError):
            UserImageService.update_image(self.image.id, self.viewer, title='Hacked')

    def test_toggle_visibility(self):
        new_state = UserImageService.toggle_image_visibility(self.image.id, self.owner)
        self.assertFalse(new_state)
        self.image.refresh_from_db()
        self.assertFalse(self.image.is_visible)

    def test_toggle_visibility_foreign_image(self):
        with self.assertRaises(ValidationError):
            UserImageService.toggle_image_visibility(self.image.id, self.viewer)

    def test_delete_image(self):
        self.assertTrue(UserImageService.delete_image(self.image.id, self.owner))
        self.assertFalse(UserImage.objects.filter(pk=self.image.pk).exists())

    def test_delete_foreign_image(self):
        with self.assertRaises(ValidationError):
            UserImageService.delete_image(self.image.id, self.viewer)

    def test_upload_image(self):
        uploaded = UserImageService.upload_image(
            self.owner,
            {'title': 'Uploaded', 'description': 'Text', 'is_visible': 'on'},
            {'image': image_file('uploaded.png')},
        )
        self.assertEqual(uploaded.uploaded_by, self.owner)
        self.assertEqual(uploaded.title, 'Uploaded')


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class ImageViewTests(ImageTestMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.viewer)

    def test_gallery_uses_uikit_lightbox(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse('user_images:user_image_list'))
        content = response.content.decode()
        self.assertIn('uk-lightbox', content)
        self.assertIn('app-gallery-card', content)
        self.assertNotIn('glightbox', content)

    def test_like_toggle_view(self):
        response = self.client.post(reverse('user_images:image_like_toggle'), {'image_id': self.image.id})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['liked'])

    def test_visibility_toggle_view(self):
        self.client.force_login(self.owner)
        response = self.client.post(
            reverse('user_images:image_visibility_toggle'),
            {'image_id': self.image.id},
        )
        self.assertEqual(response.status_code, 200)
        self.image.refresh_from_db()
        self.assertFalse(self.image.is_visible)

    def test_comment_create_view(self):
        response = self.client.post(
            reverse('user_images:image_comment_create', kwargs={'image_id': self.image.id}),
            {'content': 'From view'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['success'])

    def test_comment_update_view(self):
        comment = UserImageComment.objects.create(image=self.image, author=self.viewer, content='Old')
        response = self.client.post(
            reverse('user_images:image_comment_update', kwargs={'comment_id': comment.id}),
            {'content': 'New'},
        )
        self.assertEqual(response.status_code, 200)
        comment.refresh_from_db()
        self.assertEqual(comment.content, 'New')

    def test_comment_delete_view(self):
        comment = UserImageComment.objects.create(image=self.image, author=self.viewer, content='Bye')
        response = self.client.post(
            reverse('user_images:image_comment_delete', kwargs={'comment_id': comment.id}),
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(UserImageComment.objects.filter(pk=comment.pk).exists())
