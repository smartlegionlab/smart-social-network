import glob
import os
import re

from django.conf import settings
from django.template.loader import get_template
from django.test import SimpleTestCase

TEMPLATE_DIRS = [
    os.path.join(settings.BASE_DIR, 'templates'),
    os.path.join(settings.BASE_DIR, 'apps'),
]


def iter_templates():
    for directory in TEMPLATE_DIRS:
        pattern = os.path.join(directory, '**', 'templates', '**', '*.html')
        for path in glob.glob(pattern, recursive=True):
            yield path


class TemplateCompilationTests(SimpleTestCase):
    def test_all_templates_compile(self):
        failed = []
        for path in iter_templates():
            name = path.split('templates/')[-1]
            try:
                get_template(name)
            except Exception as error:
                failed.append(f'{name}: {error}')
        self.assertEqual(failed, [], '\n'.join(failed))

    def test_no_bootstrap_artifacts(self):
        pattern = re.compile(r'data-bs-|class="[^"]*\bbootstrap\b|bi bi-|bootstrap\.min\.(css|js)')
        offenders = []
        for path in iter_templates():
            text = open(path, encoding='utf-8').read()
            if pattern.search(text):
                offenders.append(os.path.relpath(path, settings.BASE_DIR))
        self.assertEqual(offenders, [])

    def test_no_html_comments(self):
        offenders = []
        for path in iter_templates():
            text = open(path, encoding='utf-8').read()
            if '<!--' in text:
                offenders.append(os.path.relpath(path, settings.BASE_DIR))
        self.assertEqual(offenders, [])

    def test_base_template_uses_uikit(self):
        template = get_template('base.html')
        origin = template.origin.name
        with open(origin, encoding='utf-8') as handle:
            source = handle.read()
        self.assertIn('vendors/uikit/css/uikit.min.css', source)
        self.assertIn('vendors/uikit/js/uikit.min.js', source)
        self.assertNotIn('bootstrap', source.lower())

    def test_email_templates_render(self):
        for name in ['emails/verification.html', 'emails/welcome.html', 'emails/password_reset.html', 'emails/notification.html']:
            template = get_template(name)
            html = template.render({
                'site_name': 'Smart Social Network',
                'username': 'User',
                'verification_url': 'https://example.com/confirm',
                'reset_url': 'https://example.com/reset',
                'title': 'Title',
                'message': 'Message',
                'action_url': 'https://example.com',
            })
            self.assertIn('Smart', html)
