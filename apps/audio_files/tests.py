import shutil
import tempfile

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.audio_files.models import AudioFile, AudioFileLike
from apps.audio_files.services import AudioFileService
from apps.users.models import User

MEDIA_ROOT = tempfile.mkdtemp()


def audio_file(name='track.mp3'):
    return SimpleUploadedFile(name, b'ID3' + b'0' * 128, content_type='audio/mpeg')


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class AudioTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user(
            email='audio-owner@example.com',
            password='Str0ngPassw0rd!',
            first_name='Audio',
            last_name='Owner',
            is_email_verified=True,
        )
        self.listener = User.objects.create_user(
            email='audio-listener@example.com',
            password='Str0ngPassw0rd!',
            first_name='Audio',
            last_name='Listener',
            is_email_verified=True,
        )
        self.track = AudioFile.objects.create(
            title='Track',
            file=audio_file(),
            uploaded_by=self.owner,
        )
        self.track.users.add(self.owner)
        self.client.force_login(self.listener)

    def test_upload_audio(self):
        result = AudioFileService.upload_audio_file(
            {'title': 'New track'},
            {'file': SimpleUploadedFile('new.mp3', b'ID3' + b'9' * 256, content_type='audio/mpeg')},
            self.owner,
        )
        uploaded = result['audio_file']
        self.assertEqual(result['action'], 'created')
        self.assertEqual(uploaded.uploaded_by, self.owner)
        self.assertTrue(uploaded.file_hash)

    def test_upload_same_file_adds_user(self):
        payload = b'ID3' + b'1' * 128
        AudioFileService.upload_audio_file(
            {'title': 'Original'},
            {'file': SimpleUploadedFile('one.mp3', payload, content_type='audio/mpeg')},
            self.owner,
        )
        result = AudioFileService.upload_audio_file(
            {'title': 'Duplicate'},
            {'file': SimpleUploadedFile('two.mp3', payload, content_type='audio/mpeg')},
            self.listener,
        )
        self.assertEqual(result['action'], 'added_to_existing')
        self.assertTrue(result['audio_file'].users.filter(id=self.listener.id).exists())

    def test_add_user_to_audio(self):
        AudioFileService.add_user_to_audio_file(self.track.id, self.listener)
        self.assertTrue(self.track.users.filter(id=self.listener.id).exists())

    def test_remove_user_from_audio(self):
        AudioFileService.add_user_to_audio_file(self.track.id, self.listener)
        AudioFileService.remove_user_from_audio_file(self.track.id, self.listener)
        self.assertFalse(self.track.users.filter(id=self.listener.id).exists())
        self.assertTrue(AudioFile.objects.filter(pk=self.track.pk).exists())

    def test_track_deleted_when_last_user_removed(self):
        AudioFileService.remove_user_from_audio_file(self.track.id, self.owner)
        self.assertFalse(AudioFile.objects.filter(pk=self.track.pk).exists())

    def test_toggle_like(self):
        first = AudioFileService.toggle_like(self.track.id, self.listener)
        self.assertTrue(first['liked'])
        self.assertEqual(first['likes_count'], 1)
        self.assertTrue(AudioFileLike.objects.filter(audio=self.track, user=self.listener).exists())

        second = AudioFileService.toggle_like(self.track.id, self.listener)
        self.assertFalse(second['liked'])
        self.assertEqual(second['likes_count'], 0)

    def test_toggle_like_missing_track(self):
        with self.assertRaises(ValueError):
            AudioFileService.toggle_like(999999, self.listener)

    def test_like_view(self):
        response = self.client.post(reverse('audio_files:audio_file_like_toggle'), {'audio_id': self.track.id})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['liked'])

    def test_like_view_without_id(self):
        response = self.client.post(reverse('audio_files:audio_file_like_toggle'), {})
        self.assertEqual(response.status_code, 400)

    def test_delete_view(self):
        self.track.users.add(self.listener)
        response = self.client.delete(reverse('audio_files:audio_file_delete', kwargs={'audio_id': self.track.id}))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.track.users.filter(id=self.listener.id).exists())

    def test_list_page(self):
        response = self.client.get(reverse('audio_files:audio_file_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Track')
