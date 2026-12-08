import io
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.articles.models import Article
from apps.chats.models.chat import Chat
from apps.chats.models.message import ChatMessage
from apps.friends.models import Friendship
from apps.notices.models import UserNotice
from apps.posts.models import Post, PostComment
from apps.user_files.models.doc import DocumentFile
from apps.user_images.models import UserImage
from apps.users.models import User
from apps.visits.models import ProfileVisit

MEDIA_ROOT = tempfile.mkdtemp()


def image_file(name='photo.png'):
    buffer = io.BytesIO()
    Image.new('RGB', (32, 32), (13, 110, 253)).save(buffer, format='PNG')
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type='image/png')


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class AuthenticatedPageTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            email='owner@example.com',
            password='Str0ngPassw0rd!',
            first_name='Owner',
            last_name='User',
            is_email_verified=True,
        )
        cls.other = User.objects.create_user(
            email='other@example.com',
            password='Str0ngPassw0rd!',
            first_name='Other',
            last_name='User',
            is_email_verified=True,
        )
        cls.admin = User.objects.create_superuser(
            email='admin@example.com',
            password='Str0ngPassw0rd!',
            first_name='Admin',
            last_name='User',
            is_email_verified=True,
        )
        cls.post = Post.objects.create(user=cls.owner, author=cls.owner, content='Hello wall')
        PostComment.objects.create(post=cls.post, author=cls.other, content='Nice post')
        cls.article = Article(title='Page Article', content='<p>Body</p>', status='published')
        cls.article.save()
        cls.image = UserImage.objects.create(
            title='Photo',
            image=image_file(),
            uploaded_by=cls.owner,
            is_visible=True,
        )
        cls.document = DocumentFile.objects.create(
            title='Doc',
            file=SimpleUploadedFile('doc.txt', b'hello'),
            uploaded_by=cls.owner,
            is_visible=True,
        )
        cls.chat = Chat.objects.create(name='Smoke chat', is_group=True)
        cls.chat.participants.add(cls.owner, cls.other)
        ChatMessage.objects.create(chat=cls.chat, sender=cls.other, content='Hi there')
        Friendship.objects.create(sender=cls.owner, receiver=cls.other, status='accepted')
        UserNotice.objects.create(recipient=cls.owner, sender=cls.other, message='Notice', notice_type='default')
        ProfileVisit.objects.create(visitor=cls.other, visited_user=cls.owner)

    def setUp(self):
        self.client.force_login(self.owner)

    def assertPages(self, names):
        for name, kwargs in names:
            with self.subTest(name=name):
                response = self.client.get(reverse(name, kwargs=kwargs))
                self.assertEqual(response.status_code, 200, f'{name} returned {response.status_code}')

    def test_user_pages(self):
        self.assertPages([
            ('users:current_user', {}),
            ('users:user_update', {}),
            ('users:users_search', {}),
            ('users:password_change', {}),
            ('users:two_factor_setup', {}),
            ('users:two_factor_manage', {}),
            ('users:user_detail', {'username': self.other.username}),
        ])

    def test_social_pages(self):
        self.assertPages([
            ('chats:active_chat_list', {}),
            ('chats:archived_chat_list', {}),
            ('chats:deleted_chat_list', {}),
            ('chats:chat_create', {}),
            ('chats:chat_detail', {'chat_id': self.chat.id}),
            ('friends:friend_list', {}),
            ('friends:incoming_request_list', {}),
            ('friends:outgoing_request_list', {}),
            ('friends:public_user_friends', {'username': self.other.username}),
            ('visits:guest_visits', {}),
            ('visits:my_visits', {}),
            ('notices:notice_list', {}),
            ('posts:post_comment_list', {'username': self.owner.username, 'post_id': self.post.id}),
        ])

    def test_content_pages(self):
        self.assertPages([
            ('articles:article_list', {}),
            ('articles:article_detail', {'slug': self.article.slug}),
            ('user_images:user_image_list', {}),
            ('user_images:public_image_list', {'username': self.owner.username}),
            ('user_images:image_detail', {'username': self.owner.username, 'image_id': self.image.id}),
            ('user_images:image_upload', {}),
            ('audio_files:audio_file_list', {}),
            ('files:doc_list', {}),
            ('files:user_doc_list', {'username': self.owner.username}),
            ('app_hub:app_list', {}),
            ('app_hub:smart_password_manager:smart_password_list', {}),
            ('reports:user_report', {'username': self.other.username}),
        ])

    def test_admin_pages(self):
        self.client.force_login(self.admin)
        self.assertPages([
            ('admin_panel:admin_panel', {}),
            ('admin_panel:admin_user_list', {}),
            ('admin_panel:admin_user_detail', {'pk': self.owner.pk}),
            ('admin_panel:admin_user_update', {'pk': self.owner.pk}),
            ('admin_panel:admin_user_create', {}),
            ('admin_panel:admin_import_users', {}),
            ('admin_panel:admin_user_auth_logs', {'pk': self.owner.pk}),
            ('admin_panel:user_reports', {}),
            ('admin_panel:reference_list', {}),
            ('admin_panel:city_list', {}),
            ('admin_panel:emoji_list', {}),
            ('admin_panel:site_config', {}),
            ('admin_panel:site_config_update', {}),
            ('admin_panel:system_info', {}),
            ('admin_panel:article_list', {}),
            ('admin_panel:article_create', {}),
        ])

    def test_admin_panel_forbidden_for_regular_user(self):
        response = self.client.get(reverse('admin_panel:admin_panel'))
        self.assertIn(response.status_code, (302, 403))

    def test_chat_detail_forbidden_for_stranger(self):
        stranger = User.objects.create_user(
            email='stranger@example.com',
            password='Str0ngPassw0rd!',
            first_name='Stranger',
            last_name='User',
            is_email_verified=True,
        )
        self.client.force_login(stranger)
        response = self.client.get(reverse('chats:chat_detail', kwargs={'chat_id': self.chat.id}))
        self.assertIn(response.status_code, (302, 403, 404))


class AnonymousAccessTests(TestCase):
    PROTECTED = [
        ('users:current_user', {}),
        ('chats:active_chat_list', {}),
        ('friends:friend_list', {}),
        ('visits:guest_visits', {}),
        ('notices:notice_list', {}),
        ('articles:article_list', {}),
        ('user_images:user_image_list', {}),
        ('audio_files:audio_file_list', {}),
        ('files:doc_list', {}),
        ('app_hub:app_list', {}),
        ('users:two_factor_setup', {}),
    ]

    def test_protected_pages_redirect_to_login(self):
        for name, kwargs in self.PROTECTED:
            with self.subTest(name=name):
                response = self.client.get(reverse(name, kwargs=kwargs))
                self.assertEqual(response.status_code, 302)
                self.assertIn('/login/', response['Location'])

    def test_public_auth_pages(self):
        for name in ['users:login', 'users:register', 'users:password_forgot']:
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)
