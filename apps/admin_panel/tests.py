from django.test import TestCase
from django.urls import reverse

from apps.admin_panel.services.users.import_export.users_export import UserExportService
from apps.core.models.site_config import SiteConfig
from apps.references.models.city import City
from apps.references.models.emoji import Emoji
from apps.users.models import User


class AdminAccessTests(TestCase):
    def setUp(self):
        self.superuser = User.objects.create_superuser(
            email='root@example.com',
            password='Str0ngPassw0rd!',
            first_name='Root',
            last_name='Admin',
            is_email_verified=True,
        )
        self.regular = User.objects.create_user(
            email='regular@example.com',
            password='Str0ngPassw0rd!',
            first_name='Regular',
            last_name='User',
            is_email_verified=True,
        )

    def test_anonymous_redirected(self):
        response = self.client.get(reverse('admin_panel:admin_panel'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login/', response['Location'])

    def test_regular_user_forbidden(self):
        self.client.force_login(self.regular)
        response = self.client.get(reverse('admin_panel:admin_panel'))
        self.assertEqual(response.status_code, 403)

    def test_superuser_allowed(self):
        self.client.force_login(self.superuser)
        response = self.client.get(reverse('admin_panel:admin_panel'))
        self.assertEqual(response.status_code, 200)

    def test_django_admin_redirects_anonymous(self):
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 302)

    def test_django_admin_forbidden_for_regular_user(self):
        self.client.force_login(self.regular)
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 403)


class AdminUserManagementTests(TestCase):
    def setUp(self):
        self.superuser = User.objects.create_superuser(
            email='root2@example.com',
            password='Str0ngPassw0rd!',
            first_name='Root',
            last_name='Admin',
            is_email_verified=True,
        )
        self.target = User.objects.create_user(
            email='target@example.com',
            password='Str0ngPassw0rd!',
            first_name='Target',
            last_name='User',
            is_email_verified=True,
        )
        self.client.force_login(self.superuser)

    def test_block_and_unblock(self):
        url = reverse('admin_panel:admin_user_block', kwargs={'pk': self.target.pk})
        self.client.get(url)
        self.target.refresh_from_db()
        self.assertFalse(self.target.is_active)

        self.client.get(url)
        self.target.refresh_from_db()
        self.assertTrue(self.target.is_active)

    def test_delete_user(self):
        response = self.client.get(reverse('admin_panel:admin_user_delete', kwargs={'pk': self.target.pk}))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(User.objects.filter(pk=self.target.pk).exists())

    def test_export_csv(self):
        response = self.client.get(reverse('admin_panel:admin_export_users', kwargs={'export_format': 'csv'}))
        self.assertEqual(response.status_code, 200)
        self.assertIn('text/csv', response['Content-Type'])

    def test_export_json(self):
        response = self.client.get(reverse('admin_panel:admin_export_users', kwargs={'export_format': 'json'}))
        self.assertEqual(response.status_code, 200)
        self.assertIn('application/json', response['Content-Type'])

    def test_export_service_formats(self):
        csv_content = UserExportService.export_to_csv(User.objects.all())
        json_content = UserExportService.export_to_json(User.objects.all())
        self.assertIn(self.target.email, csv_content.content.decode())
        self.assertIn(self.target.email, json_content.content.decode())


class AdminTableMarkupTests(TestCase):
    def setUp(self):
        self.superuser = User.objects.create_superuser(
            email='root4@example.com',
            password='Str0ngPassw0rd!',
            first_name='Root',
            last_name='Admin',
            is_email_verified=True,
        )
        self.client.force_login(self.superuser)

    def test_user_list_uses_compact_table(self):
        response = self.client.get(reverse('admin_panel:admin_user_list'))
        content = response.content.decode()
        self.assertIn('app-table-freeze', content)
        self.assertIn('app-table-actions', content)
        self.assertNotIn('uk-grid-small uk-child-width-auto" uk-grid>\' + \'</div>', content)

    def test_user_form_is_grid_layout(self):
        response = self.client.get(reverse('admin_panel:admin_user_create'))
        self.assertContains(response, 'app-form-grid')

    def test_tables_have_no_uiikit_divider_jump(self):
        for name in ['admin_panel:admin_user_list', 'admin_panel:user_reports']:
            response = self.client.get(reverse(name))
            self.assertNotIn('uk-table-divider', response.content.decode())


class AdminReferenceTests(TestCase):
    def setUp(self):
        self.superuser = User.objects.create_superuser(
            email='root3@example.com',
            password='Str0ngPassw0rd!',
            first_name='Root',
            last_name='Admin',
            is_email_verified=True,
        )
        self.client.force_login(self.superuser)

    def test_create_city(self):
        response = self.client.post(reverse('admin_panel:city_create'), {'name': 'Test City', 'region': 'Region'})
        self.assertRedirects(response, reverse('admin_panel:city_list'))
        self.assertTrue(City.objects.filter(name='Test City').exists())

    def test_update_city(self):
        city = City.objects.create(name='Old', region='Region')
        response = self.client.post(
            reverse('admin_panel:city_edit', kwargs={'pk': city.pk}),
            {'name': 'New', 'region': 'Region'},
        )
        self.assertRedirects(response, reverse('admin_panel:city_list'))
        city.refresh_from_db()
        self.assertEqual(city.name, 'New')

    def test_delete_city(self):
        city = City.objects.create(name='Delete me', region='Region')
        response = self.client.get(reverse('admin_panel:city_delete', kwargs={'pk': city.pk}))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(City.objects.filter(pk=city.pk).exists())

    def test_create_emoji(self):
        response = self.client.post(
            reverse('admin_panel:emoji_create'),
            {'code': ':)', 'description': 'Smile'},
        )
        self.assertRedirects(response, reverse('admin_panel:emoji_list'))
        self.assertTrue(Emoji.objects.filter(code=':)').exists())

    def test_delete_emoji(self):
        emoji = Emoji.objects.create(code=':(', description='Sad')
        response = self.client.get(reverse('admin_panel:emoji_delete', kwargs={'pk': emoji.pk}))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Emoji.objects.filter(pk=emoji.pk).exists())

    def test_site_config_update(self):
        response = self.client.post(reverse('admin_panel:site_config_update'), {
            'name': 'Custom Name',
            'description': 'Custom description',
            'email': 'contact@example.com',
            'phone': '',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(SiteConfig.load().name, 'Custom Name')
