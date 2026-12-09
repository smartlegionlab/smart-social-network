import os
import re

from django.conf import settings
from django.template.loader import get_template
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from apps.references.models.city import City
from apps.users.models import User

BASE_CSS = os.path.join(settings.BASE_DIR, 'static', 'css', 'base.css')
NOTIFICATION_CENTER_JS = os.path.join(
    settings.BASE_DIR, 'apps', 'core', 'static', 'core', 'notification_center.js'
)


class NotificationCenterMarkupTests(SimpleTestCase):
    def test_panel_template_is_split_into_parts(self):
        template = get_template('core/notification_panel.html')
        with open(template.origin.name, encoding='utf-8') as handle:
            source = handle.read()
        self.assertIn('app-bell-shell', source)
        self.assertIn('data-notification-center', source)
        self.assertIn('data-notification-panel', source)
        self.assertIn('data-notification-list', source)
        self.assertIn('uk-dropdown', source)
        self.assertNotIn('<li', source)

    def test_navigation_embeds_bell_in_mobile_and_desktop_header(self):
        template = get_template('nav.html')
        with open(template.origin.name, encoding='utf-8') as handle:
            source = handle.read()
        self.assertEqual(source.count('core/notification_panel.html'), 2)
        self.assertIn('app-navbar-mobile', source)
        self.assertIn('uk-hidden@l', source)
        self.assertIn('app-bell-nav-item', source)
        self.assertNotIn('notification_icon', source)

    def test_badges_use_uikit_classes(self):
        template = get_template('nav.html')
        with open(template.origin.name, encoding='utf-8') as handle:
            source = handle.read()
        badges = re.findall(r'<span class="(uk-badge app-icon-badge)" id="[^"]+" hidden></span>', source)
        self.assertTrue(badges, 'indicator badges must be uk-badge elements hidden by default')
        self.assertNotIn('app-counter-dot', source)
        self.assertEqual(source.count('app-icon-badge'), 4)

    def test_base_template_loads_notification_center_only(self):
        template = get_template('base.html')
        with open(template.origin.name, encoding='utf-8') as handle:
            source = handle.read()
        self.assertIn('core/notification_center.js', source)
        self.assertNotIn('indicator_websocket.js', source)
        self.assertNotIn('notifications_websocket.js', source)

    def test_notification_center_script_exists(self):
        self.assertTrue(os.path.exists(NOTIFICATION_CENTER_JS))
        with open(NOTIFICATION_CENTER_JS, encoding='utf-8') as handle:
            source = handle.read()
        self.assertIn('/ws/counters/', source)
        self.assertIn('data-notification-total', source)
        self.assertIn('latest_notifications', source)

    def test_removed_indicator_scripts(self):
        removed = [
            os.path.join(settings.BASE_DIR, 'apps', 'core', 'static', 'core', 'indicator_websocket.js'),
            os.path.join(settings.BASE_DIR, 'apps', 'core', 'static', 'core', 'notifications_websocket.js'),
        ]
        for path in removed:
            self.assertFalse(os.path.exists(path), f'{path} should be removed')


class LayoutGuardStyleTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with open(BASE_CSS, encoding='utf-8') as handle:
            cls.css = handle.read()

    def test_presence_dot_is_scoped(self):
        self.assertNotRegex(self.css, r'\n\.app-presence-dot\s*\{\s*\n\s*position:\s*absolute')
        self.assertIn('.app-avatar-wrap > .app-presence-dot', self.css)

    def test_selectize_is_themed_for_dark_mode(self):
        self.assertIn('.selectize-control.single .selectize-input', self.css)
        self.assertIn('.selectize-dropdown', self.css)

    def test_city_picker_styles(self):
        self.assertIn('.app-city-picker-field.uk-input', self.css)
        self.assertIn('.app-city-picker-list', self.css)
        self.assertIn('.app-city-picker-native', self.css)

    def test_buttons_keep_comfortable_height(self):
        self.assertRegex(self.css, r'\.uk-button \{\s*[^}]*min-height: 40px')
        self.assertRegex(self.css, r'\.uk-button-small \{\s*[^}]*min-height: 34px')

    def test_buttons_center_content_with_flexbox(self):
        block = self.css.split('.uk-button {', 1)[1].split('}', 1)[0]
        self.assertIn('display: inline-flex', block)
        self.assertIn('align-items: center', block)
        self.assertIn('justify-content: center', block)
        self.assertIn('line-height: 1.2', block)
        self.assertNotIn('line-height: 40px', block)

    def test_no_line_height_override_breaks_buttons(self):
        self.assertNotRegex(self.css, r'\.uk-button \{\s*[^}]*line-height: (?:1\.35|40px)')

    def test_small_buttons_keep_centered_line_height(self):
        block = self.css.split('.uk-button-small {', 1)[1].split('}', 1)[0]
        self.assertIn('line-height: 1.2', block)
        self.assertNotIn('line-height: 34px', block)

    def test_danger_button_is_soft_not_solid(self):
        self.assertRegex(self.css, r'\.uk-button-danger \{\s*[^}]*background: rgba\(248, 81, 73, 0\.12\)')

    def test_badge_adapts_to_button(self):
        self.assertIn('.uk-button .uk-badge', self.css)
        self.assertIn('.uk-button-primary .uk-badge', self.css)
        self.assertIn('.uk-button-danger .uk-badge', self.css)

    def test_mobile_header_has_bell(self):
        self.assertIn('.app-navbar-mobile', self.css)
        self.assertIn('@media (min-width: 1200px)', self.css)

    def test_global_overflow_guards(self):
        self.assertIn('.app-body {\n    overflow-x: hidden;\n}', self.css)
        for selector in ['.app-main', '.app-widget', '.uk-card', '.uk-card-body']:
            self.assertRegex(self.css, re.escape(selector) + r',')

    def test_info_rows_wrap(self):
        self.assertIn('.app-info-row {\n    display: flex;\n    flex-wrap: wrap;', self.css)
        self.assertIn('.app-danger-row {', self.css)
        self.assertIn('.app-danger-action', self.css)

    def test_bell_panel_is_bounded(self):
        self.assertIn('.app-bell-panel.uk-dropdown {', self.css)
        self.assertIn('max-width: calc(100vw - 24px);', self.css)


class SettingsPageMarkupTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='settings@example.com',
            password='Str0ngPassw0rd!',
            first_name='Settings',
            last_name='Owner',
            is_email_verified=True,
        )
        City.objects.create(name='Testville', region='Test region')
        self.client.force_login(self.user)

    def test_city_picker_markup(self):
        response = self.client.get(reverse('users:user_update'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn('data-city-picker', content)
        self.assertIn('data-city-field', content)
        self.assertIn('data-city-list', content)
        self.assertIn('data-city-native', content)
        self.assertIn('core/city_picker.js', content)
        self.assertIn('id="id_city"', content)
        self.assertIn('Testville', content)
        self.assertNotIn('selectize.min.js', content)
        self.assertNotIn('vendors/selectize/selectize.css', content)

    def test_city_picker_keeps_selected_city(self):
        city = City.objects.get(name='Testville')
        self.user.city = city
        self.user.save(update_fields=['city'])
        response = self.client.get(reverse('users:user_update'))
        self.assertEqual(response.context['current_city'], str(city.pk))
        self.assertIn('selected', response.content.decode())

    def test_city_can_be_saved_from_picker(self):
        city = City.objects.get(name='Testville')
        response = self.client.post(reverse('users:user_update'), {
            'email': self.user.email,
            'first_name': self.user.first_name,
            'last_name': self.user.last_name,
            'gender': 'F',
            'about_me': '',
            'username': self.user.username,
            'phone': '',
            'city': str(city.pk),
            'date_of_birth': '',
        })
        self.assertRedirects(response, reverse('users:current_user'))
        self.user.refresh_from_db()
        self.assertEqual(self.user.city_id, city.pk)

    def test_delete_block_uses_danger_row(self):
        response = self.client.get(reverse('users:user_update'))
        content = response.content.decode()
        self.assertIn('app-danger-row', content)
        self.assertIn('app-danger-text', content)
        self.assertIn('app-danger-action', content)
        self.assertNotIn('uk-card-body uk-flex', content)
        self.assertIn('Delete account', content)
        self.assertIn('All data is removed permanently. This action cannot be undone.', content)

    def test_form_uses_uikit_grid(self):
        response = self.client.get(reverse('users:user_update'))
        content = response.content.decode()
        self.assertIn('uk-child-width-1-1 uk-child-width-1-2@s', content)
        self.assertIn('uk-input', content)

    def test_admin_user_form_uses_same_selectize_options(self):
        template = get_template('admin_panel/users/admin_user_form.html')
        with open(template.origin.name, encoding='utf-8') as handle:
            source = handle.read()
        self.assertIn('dropdownParent', source)
        self.assertIn('allowEmptyOption', source)
