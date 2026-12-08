from django.test import TestCase
from django.urls import reverse

from apps.users.models import User
from apps.visits.models import ProfileVisit
from apps.visits.services import VisitService


class VisitTestMixin:
    def setUp(self):
        self.visitor = User.objects.create_user(
            email='visitor@example.com',
            password='Str0ngPassw0rd!',
            first_name='Visit',
            last_name='Visitor',
            is_email_verified=True,
        )
        self.host = User.objects.create_user(
            email='host@example.com',
            password='Str0ngPassw0rd!',
            first_name='Visit',
            last_name='Host',
            is_email_verified=True,
        )

    def make_visit(self):
        return ProfileVisit.objects.create(visitor=self.visitor, visited_user=self.host)


class VisitServiceTests(VisitTestMixin, TestCase):
    def test_record_visit(self):
        visit, created = ProfileVisit.record_visit(self.visitor, self.host)
        self.assertTrue(created)
        self.assertFalse(visit.is_read)

    def test_repeated_visit_updates_timestamp(self):
        visit, _ = ProfileVisit.record_visit(self.visitor, self.host)
        visit.is_read = True
        visit.save(update_fields=['is_read'])

        same, created = ProfileVisit.record_visit(self.visitor, self.host)
        self.assertFalse(created)
        self.assertEqual(same.id, visit.id)
        self.assertFalse(same.is_read)

    def test_guest_visits(self):
        self.make_visit()
        self.assertEqual(VisitService.get_guest_visits(self.host).count(), 1)
        self.assertEqual(VisitService.get_guest_visits_count(self.host), 1)

    def test_user_visits(self):
        self.make_visit()
        self.assertEqual(VisitService.get_user_visits(self.visitor).count(), 1)
        self.assertEqual(VisitService.get_user_visits_count(self.visitor), 1)

    def test_mark_guest_visits_as_read(self):
        self.make_visit()
        VisitService.mark_guest_visits_as_read(self.host)
        self.assertEqual(VisitService.get_unread_guest_visits_count(self.host), 0)

    def test_remove_all_guest_visits(self):
        self.make_visit()
        VisitService.remove_all_guest_visits(self.host)
        self.assertEqual(VisitService.get_guest_visits_count(self.host), 0)
        self.assertEqual(VisitService.get_user_visits_count(self.visitor), 1)

    def test_remove_all_user_visits(self):
        self.make_visit()
        VisitService.remove_all_user_visits(self.visitor)
        self.assertEqual(VisitService.get_user_visits_count(self.visitor), 0)

    def test_delete_visit_by_visitor_hides_for_visitor(self):
        visit = self.make_visit()
        success, _, is_my_visit = VisitService.delete_visit(visit.id, self.visitor)
        self.assertTrue(success)
        self.assertTrue(is_my_visit)
        self.assertEqual(VisitService.get_user_visits_count(self.visitor), 0)
        self.assertEqual(VisitService.get_guest_visits_count(self.host), 1)

    def test_delete_visit_by_host(self):
        visit = self.make_visit()
        success, _, is_my_visit = VisitService.delete_visit(visit.id, self.host)
        self.assertTrue(success)
        self.assertFalse(is_my_visit)
        self.assertEqual(VisitService.get_guest_visits_count(self.host), 0)

    def test_delete_both_sides_removes_record(self):
        visit = self.make_visit()
        VisitService.delete_visit(visit.id, self.host)
        VisitService.delete_visit(visit.id, self.visitor)
        self.assertFalse(ProfileVisit.objects.filter(pk=visit.pk).exists())

    def test_delete_foreign_visit(self):
        stranger = User.objects.create_user(
            email='visit-stranger@example.com',
            password='Str0ngPassw0rd!',
            first_name='Visit',
            last_name='Stranger',
        )
        visit = self.make_visit()
        result = VisitService.delete_visit(visit.id, stranger)
        self.assertFalse(result[0])
        self.assertTrue(ProfileVisit.objects.filter(pk=visit.pk).exists())


class VisitViewTests(VisitTestMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.host)

    def test_guest_visits_page(self):
        self.make_visit()
        response = self.client.get(reverse('visits:guest_visits'))
        self.assertEqual(response.status_code, 200)

    def test_clear_guest_visits(self):
        self.make_visit()
        response = self.client.get(reverse('visits:clear_guests_visits'))
        self.assertRedirects(response, reverse('visits:guest_visits'))
        self.assertEqual(VisitService.get_guest_visits_count(self.host), 0)

    def test_clear_my_visits(self):
        self.make_visit()
        self.client.force_login(self.visitor)
        response = self.client.get(reverse('visits:clear_my_visits'))
        self.assertRedirects(response, reverse('visits:my_visits'))
        self.assertEqual(VisitService.get_user_visits_count(self.visitor), 0)

    def test_remove_visit(self):
        visit = self.make_visit()
        response = self.client.get(reverse('visits:remove_visit', kwargs={'visit_id': visit.id}))
        self.assertRedirects(response, reverse('visits:guest_visits'))
        self.assertEqual(VisitService.get_guest_visits_count(self.host), 0)
