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

    def test_all_used_icons_are_registered(self):
        icon_sources = [
            os.path.join(settings.BASE_DIR, 'static', 'vendors', 'uikit', 'js', 'uikit-icons-social.min.js'),
            os.path.join(settings.BASE_DIR, 'static', 'vendors', 'uikit', 'js', 'uikit-icons.min.js'),
            os.path.join(settings.BASE_DIR, 'static', 'js', 'app-icons.js'),
        ]
        available = set()
        for path in icon_sources:
            text = open(path, encoding='utf-8').read()
            available.update(re.findall(r'([a-z0-9-]+):\s*[\'"]<svg', text))
            available.update(re.findall(r'[\'"]?([a-z0-9-]+)[\'"]?:\s*[\'"]<svg', text))

        used = set()
        for path in iter_templates():
            text = open(path, encoding='utf-8').read()
            used.update(re.findall(r'icon:\s*([a-z0-9-]+)', text))

        missing = sorted(used - available)
        self.assertEqual(missing, [])

    def test_no_telegram_references(self):
        offenders = []
        for path in iter_templates():
            text = open(path, encoding='utf-8').read().lower()
            if 'telegram' in text:
                offenders.append(os.path.relpath(path, settings.BASE_DIR))

        for root in ('apps', 'smart_social_network', 'templates'):
            for dirpath, _, filenames in os.walk(os.path.join(settings.BASE_DIR, root)):
                if 'migrations' in dirpath or '__pycache__' in dirpath or 'tests' in dirpath:
                    continue
                for name in filenames:
                    if not name.endswith('.py') or name.startswith('test'):
                        continue
                    full = os.path.join(dirpath, name)
                    text = open(full, encoding='utf-8').read().lower()
                    if 'telegram' in text:
                        offenders.append(os.path.relpath(full, settings.BASE_DIR))

        self.assertEqual(sorted(set(offenders)), [])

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
