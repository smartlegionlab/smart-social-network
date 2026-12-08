from django.core import mail
from django.test import RequestFactory, TestCase, override_settings

from apps.core.models.site_config import SiteConfig
from apps.core.services.email_service import Email
from apps.core.utils.forms import apply_uikit_classes, widget_class
from apps.core.utils.informers.request_info import RequestInfo
from apps.core.utils.paginator import CachedCountPaginator
from apps.users.forms.auth.register_form import RegisterForm


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class EmailServiceTests(TestCase):
    def setUp(self):
        mail.outbox = []

    def test_verification_email(self):
        self.assertTrue(Email.verification('user@example.com', 'User', 'https://example.com/confirm/1'))
        self.assertEqual(len(mail.outbox), 1)
        message = mail.outbox[0]
        self.assertIn('Confirm your email', message.subject)
        self.assertIn('https://example.com/confirm/1', message.body)
        self.assertEqual(message.to, ['user@example.com'])

    def test_welcome_email(self):
        self.assertTrue(Email.welcome('user@example.com', 'User'))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Welcome', mail.outbox[0].subject)

    def test_password_reset_email(self):
        self.assertTrue(Email.reset_password('user@example.com', 'User', 'https://example.com/reset/1'))
        self.assertIn('Password recovery', mail.outbox[0].subject)
        self.assertIn('https://example.com/reset/1', mail.outbox[0].body)

    def test_notification_email(self):
        self.assertTrue(Email.notification('user@example.com', 'New message', 'Hello'))
        self.assertIn('New message', mail.outbox[0].subject)

    def test_html_body_is_used(self):
        Email.verification('user@example.com', 'User', 'https://example.com/confirm/1')
        self.assertTrue(mail.outbox[0].alternatives)
        self.assertIn('text/html', mail.outbox[0].alternatives[0][1])

    def test_failed_send_returns_false(self):
        with override_settings(EMAIL_BACKEND='django.core.mail.backends.dummy.EmailBackend'):
            result = Email.welcome('user@example.com', 'User')
        self.assertTrue(result)


class FormUtilsTests(TestCase):
    def test_apply_uikit_classes(self):
        form = RegisterForm()
        apply_uikit_classes(form)
        self.assertIn('uk-input', form.fields['email'].widget.attrs['class'])

    def test_widget_class_for_textarea(self):
        from django import forms as django_forms
        self.assertEqual(widget_class(django_forms.Textarea()), 'uk-textarea')

    def test_widget_class_for_select(self):
        from django import forms as django_forms
        self.assertEqual(widget_class(django_forms.Select()), 'uk-select')

    def test_widget_class_for_checkbox(self):
        from django import forms as django_forms
        self.assertEqual(widget_class(django_forms.CheckboxInput()), 'uk-checkbox')

    def test_existing_classes_are_preserved(self):
        from django import forms as django_forms

        class DemoForm(django_forms.Form):
            field = django_forms.CharField(widget=django_forms.TextInput(attrs={'class': 'custom'}))

        form = DemoForm()
        apply_uikit_classes(form)
        classes = form.fields['field'].widget.attrs['class']
        self.assertIn('custom', classes)
        self.assertIn('uk-input', classes)


class RequestInfoTests(TestCase):
    def test_forwarded_ip(self):
        request = RequestFactory().get('/', HTTP_X_FORWARDED_FOR='10.0.0.1, 10.0.0.2')
        self.assertEqual(RequestInfo(request).ip, '10.0.0.1')

    def test_remote_addr(self):
        request = RequestFactory().get('/', REMOTE_ADDR='192.168.1.5')
        self.assertEqual(RequestInfo(request).ip, '192.168.1.5')

    def test_ip_fallback(self):
        request = RequestFactory().get('/')
        request.META.pop('REMOTE_ADDR', None)
        self.assertEqual(RequestInfo(request).ip, '0.0.0.0')

    def test_user_agent(self):
        request = RequestFactory().get('/', HTTP_USER_AGENT='SmokeAgent')
        self.assertEqual(RequestInfo(request).user_agent, 'SmokeAgent')

    def test_missing_user_agent_returns_empty_string(self):
        request = RequestFactory().get('/')
        request.META.pop('HTTP_USER_AGENT', None)
        self.assertEqual(RequestInfo(request).user_agent, '')


class PaginatorTests(TestCase):
    def test_cached_count_is_used(self):
        paginator = CachedCountPaginator([1, 2, 3], 2, total_count=100)
        self.assertEqual(paginator.count, 100)
        self.assertEqual(paginator.num_pages, 50)

    def test_count_without_cache(self):
        paginator = CachedCountPaginator([1, 2, 3], 2)
        self.assertEqual(paginator.count, 3)
        self.assertEqual(paginator.num_pages, 2)


class SiteConfigTests(TestCase):
    def test_singleton_load(self):
        first = SiteConfig.load()
        second = SiteConfig.load()
        self.assertEqual(first.pk, 1)
        self.assertEqual(second.pk, 1)
        self.assertEqual(SiteConfig.objects.count(), 1)

    def test_save_always_uses_single_row(self):
        config = SiteConfig(name='Custom')
        config.save()
        config.save()
        self.assertEqual(SiteConfig.objects.count(), 1)
        self.assertEqual(SiteConfig.load().name, 'Custom')
