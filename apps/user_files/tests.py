import io
import shutil
import tempfile

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.reports.models import UserReport
from apps.user_files.models.doc import DocumentFile
from apps.user_files.services import DocumentFileService
from apps.users.models import User

MEDIA_ROOT = tempfile.mkdtemp()


def image_file(name='proof.png'):
    buffer = io.BytesIO()
    Image.new('RGB', (16, 16), (248, 81, 73)).save(buffer, format='PNG')
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type='image/png')


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class DocumentTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        cache.clear()
        self.owner = User.objects.create_user(
            email='doc-owner@example.com',
            password='Str0ngPassw0rd!',
            first_name='Doc',
            last_name='Owner',
            is_email_verified=True,
        )
        self.viewer = User.objects.create_user(
            email='doc-viewer@example.com',
            password='Str0ngPassw0rd!',
            first_name='Doc',
            last_name='Viewer',
            is_email_verified=True,
        )
        self.document = DocumentFile.objects.create(
            title='Public doc',
            file=SimpleUploadedFile('doc.txt', b'hello'),
            uploaded_by=self.owner,
            is_visible=True,
        )

    def test_upload_document(self):
        document = DocumentFileService.upload_document(
            self.owner,
            {'title': 'Uploaded', 'description': 'Text', 'is_visible': 'on'},
            {'file': SimpleUploadedFile('new.txt', b'data')},
        )
        self.assertEqual(document.uploaded_by, self.owner)
        self.assertTrue(document.is_visible)

    def test_visible_documents_for_viewer(self):
        documents = DocumentFileService.get_user_documents(self.owner.id, self.viewer.id)
        self.assertEqual(documents.count(), 1)

    def test_private_documents_hidden(self):
        self.document.is_visible = False
        self.document.save(update_fields=['is_visible'])
        self.assertEqual(DocumentFileService.get_user_documents(self.owner.id, self.viewer.id).count(), 0)

    def test_owner_sees_private_documents(self):
        self.document.is_visible = False
        self.document.save(update_fields=['is_visible'])
        self.assertEqual(DocumentFileService.get_user_documents(self.owner.id, self.owner.id).count(), 1)

    def test_update_document(self):
        updated = DocumentFileService.update_document(
            self.document.id,
            self.owner,
            {'title': 'Renamed', 'description': 'New', 'is_visible': True},
        )
        self.assertEqual(updated.title, 'Renamed')

    def test_delete_document(self):
        self.assertTrue(DocumentFileService.delete_document(self.document.id, self.owner))
        self.assertFalse(DocumentFile.objects.filter(pk=self.document.pk).exists())

    def test_download_view(self):
        self.client.force_login(self.viewer)
        response = self.client.get(reverse('files:doc_download', kwargs={'doc_id': self.document.id}))
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment', response['Content-Disposition'])

    def test_download_private_document_denied(self):
        self.document.is_visible = False
        self.document.save(update_fields=['is_visible'])
        self.client.force_login(self.viewer)
        response = self.client.get(reverse('files:doc_download', kwargs={'doc_id': self.document.id}))
        self.assertEqual(response.status_code, 302)

    def test_doc_list_page(self):
        self.client.force_login(self.viewer)
        response = self.client.get(reverse('files:doc_list'))
        self.assertEqual(response.status_code, 200)


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class ReportTests(TestCase):
    def setUp(self):
        cache.clear()
        self.reporter = User.objects.create_user(
            email='report-author@example.com',
            password='Str0ngPassw0rd!',
            first_name='Report',
            last_name='Author',
            is_email_verified=True,
        )
        self.target = User.objects.create_user(
            email='report-target@example.com',
            password='Str0ngPassw0rd!',
            first_name='Report',
            last_name='Target',
            is_email_verified=True,
        )
        self.client.force_login(self.reporter)

    def test_report_page(self):
        response = self.client.get(reverse('reports:user_report', kwargs={'username': self.target.username}))
        self.assertEqual(response.status_code, 200)

    def test_submit_report(self):
        response = self.client.post(
            reverse('reports:user_report', kwargs={'username': self.target.username}),
            {
                'reason': 'spam',
                'description': 'Spam everywhere',
                'image': image_file(),
            },
        )
        self.assertRedirects(response, reverse('users:current_user'))
        report = UserReport.objects.get(reporter=self.reporter, reported_user=self.target)
        self.assertEqual(report.status, 'submitted')

    def test_cannot_report_self(self):
        response = self.client.get(
            reverse('reports:user_report', kwargs={'username': self.reporter.username})
        )
        self.assertRedirects(response, reverse('users:current_user'))

    def test_duplicate_active_report_blocked(self):
        UserReport.objects.create(
            reporter=self.reporter,
            reported_user=self.target,
            reason='spam',
            description='First',
            status='submitted',
        )
        response = self.client.get(
            reverse('reports:user_report', kwargs={'username': self.target.username})
        )
        self.assertRedirects(response, reverse('users:current_user'))

    def test_report_without_image_is_invalid(self):
        response = self.client.post(
            reverse('reports:user_report', kwargs={'username': self.target.username}),
            {'reason': 'spam', 'description': 'No proof'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(UserReport.objects.filter(reporter=self.reporter).exists())
