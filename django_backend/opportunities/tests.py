from datetime import datetime, time, timedelta

from django.contrib.admin.sites import AdminSite
from django.core import mail
from django.core.exceptions import ValidationError
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .admin import OpportunityAdmin
from .models import (
    Audience,
    Opportunity,
    OpportunityStatusHistory,
    SavedOpportunity,
    Source,
)
from accounts.models import User


class OpportunityVisibilityTests(TestCase):
    def setUp(self):
        self.verified_source = Source.objects.create(
            name="Rwanda Public Source",
            website="https://example.rw",
            is_approved=True,
        )
        student_opportunity = Opportunity.objects.create(
            title="Rwanda Student Scholarship",
            kind=Opportunity.Kind.SCHOLARSHIP,
            summary="Support for eligible students.",
            eligibility="For current university students.",
            application_instructions="Apply through the organization website.",
            source=self.verified_source,
            source_url="https://example.rw/scholarship",
            status=Opportunity.Status.PUBLISHED,
            country="Rwanda",
            deadline=timezone.now() + timedelta(days=14),
        )
        student_opportunity.audiences.add(Audience.objects.get(slug="students"))
        Opportunity.objects.create(
            title="Unreviewed Fellowship",
            kind=Opportunity.Kind.FELLOWSHIP,
            summary="Not yet approved.",
            source=self.verified_source,
            source_url="https://example.rw/fellowship",
            status=Opportunity.Status.REVIEW,
        )
        unapproved_source = Source.objects.create(
            name="Unverified Source",
            website="https://unverified.example",
        )
        unverified_opportunity = Opportunity.objects.create(
            title="Unverified Grant",
            kind=Opportunity.Kind.GRANT,
            summary="Must stay hidden.",
            source=unapproved_source,
            source_url="https://unverified.example/grant",
            status=Opportunity.Status.REVIEW,
        )
        Opportunity.objects.filter(pk=unverified_opportunity.pk).update(
            status=Opportunity.Status.PUBLISHED
        )
        general_opportunity = Opportunity.objects.create(
            title="Opportunity for Everyone",
            kind=Opportunity.Kind.OTHER,
            summary="Open to a wide audience.",
            source=self.verified_source,
            source_url="https://example.rw/everyone",
            status=Opportunity.Status.PUBLISHED,
        )
        general_opportunity.audiences.add(Audience.objects.get(slug="everyone"))

    def test_home_and_listing_show_only_published_verified_opportunities(self):
        for route_name in ("home", "opportunity_list"):
            response = self.client.get(reverse(route_name))
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Rwanda Student Scholarship")
            self.assertNotContains(response, "Unreviewed Fellowship")
            self.assertNotContains(response, "Unverified Grant")

    def test_listing_filters_by_kind_and_query(self):
        response = self.client.get(
            reverse("opportunity_list"),
            {"kind": "scholarship", "q": "student"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Rwanda Student Scholarship")
        self.assertNotContains(response, "Unverified Grant")

    def test_listing_validates_region_country_and_deadline_filters(self):
        east_africa_opportunity = Opportunity.objects.create(
            title="Uganda Internship",
            kind=Opportunity.Kind.INTERNSHIP,
            summary="An opportunity in Uganda.",
            source=self.verified_source,
            source_url="https://example.rw/uganda-internship",
            status=Opportunity.Status.PUBLISHED,
            country="Uganda",
            region=Opportunity.Region.EAST_AFRICA,
            deadline=timezone.now() + timedelta(days=8),
        )
        response = self.client.get(
            reverse("opportunity_list"),
            {
                "region": Opportunity.Region.EAST_AFRICA,
                "country": "uganda",
                "deadline": "has_deadline",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, east_africa_opportunity.title)
        self.assertNotContains(response, "Rwanda Student Scholarship")
        self.assertEqual(response.context["country"], "Uganda")

        invalid_response = self.client.get(
            reverse("opportunity_list"),
            {"region": "not-a-region", "deadline": "not-a-filter"},
        )
        self.assertEqual(invalid_response.status_code, 200)
        self.assertEqual(invalid_response.context["region"], "")
        self.assertEqual(invalid_response.context["deadline_filter"], "")
        self.assertContains(invalid_response, "The region filter was invalid and was ignored.")
        self.assertContains(invalid_response, "The deadline filter was invalid and was ignored.")
        self.assertContains(invalid_response, east_africa_opportunity.title)

    def test_deadline_date_filter_and_expired_listing_visibility(self):
        due_soon = timezone.localdate() + timedelta(days=5)
        soon_opportunity = Opportunity.objects.create(
            title="Soon Opportunity",
            kind=Opportunity.Kind.GRANT,
            summary="Closes soon.",
            source=self.verified_source,
            source_url="https://example.rw/soon",
            status=Opportunity.Status.PUBLISHED,
            deadline=            timezone.make_aware(datetime.combine(due_soon, time.min)),
        )
        far_opportunity = Opportunity.objects.create(
            title="Later Opportunity",
            kind=Opportunity.Kind.GRANT,
            summary="Closes later.",
            source=self.verified_source,
            source_url="https://example.rw/later",
            status=Opportunity.Status.PUBLISHED,
            deadline=timezone.now() + timedelta(days=20),
        )
        Opportunity.objects.create(
            title="Expired Opportunity",
            kind=Opportunity.Kind.GRANT,
            summary="Already closed.",
            source=self.verified_source,
            source_url="https://example.rw/expired",
            status=Opportunity.Status.PUBLISHED,
            deadline=timezone.now() - timedelta(days=1),
        )

        response = self.client.get(
            reverse("opportunity_list"),
            {"deadline_before": due_soon.isoformat()},
        )
        self.assertContains(response, soon_opportunity.title)
        self.assertNotContains(response, far_opportunity.title)
        self.assertNotContains(response, "Expired Opportunity")

        invalid_response = self.client.get(
            reverse("opportunity_list"),
            {"deadline_before": "not-a-date"},
        )
        self.assertEqual(invalid_response.status_code, 200)
        self.assertEqual(invalid_response.context["deadline_before"], "")
        self.assertContains(invalid_response, "The deadline date was invalid and was ignored.")

    def test_pagination_preserves_active_filters_and_bounds_page(self):
        for number in range(12):
            Opportunity.objects.create(
                title=f"Additional Opportunity {number}",
                kind=Opportunity.Kind.SCHOLARSHIP,
                summary="A published opportunity.",
                source=self.verified_source,
                source_url=f"https://example.rw/additional-{number}",
                status=Opportunity.Status.PUBLISHED,
            )

        response = self.client.get(
            reverse("opportunity_list"),
            {"kind": Opportunity.Kind.SCHOLARSHIP, "page": "999"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page"].number, 2)
        self.assertEqual(response.context["pagination_query"], "kind=scholarship")
        self.assertContains(response, "The page number was out of range and was adjusted.")

    def test_detail_page_displays_source_attribution_and_application_information(self):
        opportunity = Opportunity.objects.get(title="Rwanda Student Scholarship")
        response = self.client.get(
            reverse("opportunity_detail", args=(opportunity.slug,))
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "For current university students.")
        self.assertContains(response, "Apply through the organization website.")
        self.assertContains(response, "Rwanda Public Source")
        self.assertContains(response, "Kigali time")

    def test_detail_page_hides_unpublished_opportunity(self):
        unpublished = Opportunity.objects.get(title="Unreviewed Fellowship")
        response = self.client.get(
            reverse("opportunity_detail", args=(unpublished.slug,))
        )
        self.assertEqual(response.status_code, 404)

    def test_audience_filter_includes_general_listings(self):
        response = self.client.get(
            reverse("opportunity_list"),
            {"audience": "refugees"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Opportunity for Everyone")
        self.assertNotContains(response, "Rwanda Student Scholarship")

    def test_published_opportunity_requires_approved_source(self):
        source = Source.objects.create(
            name="Unapproved Organization",
            website="https://unapproved.example",
        )
        opportunity = Opportunity(
            title="Unverified Opportunity",
            kind=Opportunity.Kind.GRANT,
            summary="Cannot be published.",
            source=source,
            source_url="https://unapproved.example/grant",
            status=Opportunity.Status.PUBLISHED,
        )
        with self.assertRaisesMessage(ValidationError, "approved sources"):
            opportunity.full_clean()

    def test_published_opportunity_requires_a_source(self):
        opportunity = Opportunity(
            title="No Source Opportunity",
            kind=Opportunity.Kind.GRANT,
            summary="Cannot be published without a source.",
            source_url="https://example.rw/no-source",
            status=Opportunity.Status.PUBLISHED,
        )
        with self.assertRaisesMessage(ValidationError, "approved source"):
            opportunity.full_clean()

    def test_saving_a_published_opportunity_enforces_source_approval(self):
        source = Source.objects.create(
            name="Unapproved Save Source",
            website="https://unapproved-save.example",
        )
        opportunity = Opportunity(
            title="Cannot Publish by Saving",
            kind=Opportunity.Kind.GRANT,
            summary="The model enforces publishing checks.",
            source=source,
            source_url="https://unapproved-save.example/grant",
            status=Opportunity.Status.PUBLISHED,
        )
        with self.assertRaisesMessage(ValidationError, "approved sources"):
            opportunity.save()

    def test_status_changes_are_validated_and_audited_in_admin(self):
        opportunity = Opportunity.objects.get(title="Unreviewed Fellowship")
        opportunity.status = Opportunity.Status.PUBLISHED
        request = RequestFactory().post("/admin/opportunities/opportunity/")
        request.user = User.objects.create_superuser(
            email="owner@example.com",
            password="A-long-test-password-2026",
        )

        OpportunityAdmin(Opportunity, AdminSite()).save_model(
            request,
            opportunity,
            form=None,
            change=True,
        )
        history = OpportunityStatusHistory.objects.get(opportunity=opportunity)
        self.assertEqual(history.previous_status, Opportunity.Status.REVIEW)
        self.assertEqual(history.new_status, Opportunity.Status.PUBLISHED)
        self.assertEqual(history.changed_by, request.user)
        self.assertIsNotNone(history.changed_at)

        opportunity.status = Opportunity.Status.DRAFT
        with self.assertRaisesMessage(ValidationError, "Cannot move"):
            opportunity.full_clean()


class SavedOpportunityTests(TestCase):
    def setUp(self):
        self.source = Source.objects.create(
            name="Approved Saved Source",
            website="https://saved.example",
            is_approved=True,
        )
        self.opportunity = Opportunity.objects.create(
            title="Saved Scholarship",
            kind=Opportunity.Kind.SCHOLARSHIP,
            summary="Save this opportunity.",
            source=self.source,
            source_url="https://saved.example/scholarship",
            status=Opportunity.Status.PUBLISHED,
        )
        self.owner = User.objects.create_user(
            email="member@example.com",
            password="A-long-test-password-2026",
        )
        self.other_user = User.objects.create_user(
            email="other@example.com",
            password="A-long-test-password-2026",
        )
        self.action_url = reverse(
            "saved_opportunity_action",
            args=(self.opportunity.slug,),
        )

    def test_anonymous_users_cannot_save_opportunities(self):
        response = self.client.post(self.action_url, {"action": "save"})
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])
        self.assertFalse(SavedOpportunity.objects.exists())

    def test_saved_opportunities_are_private_and_removal_is_owner_scoped(self):
        self.client.force_login(self.owner)
        self.client.post(self.action_url, {"action": "save"})
        self.assertTrue(
            SavedOpportunity.objects.filter(
                user=self.owner,
                opportunity=self.opportunity,
            ).exists()
        )

        self.client.force_login(self.other_user)
        response = self.client.get(reverse("saved_opportunities"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, self.opportunity.title)
        self.client.post(self.action_url, {"action": "remove"})
        self.assertTrue(
            SavedOpportunity.objects.filter(
                user=self.owner,
                opportunity=self.opportunity,
            ).exists()
        )
        self.client.force_login(self.owner)
        self.client.post(self.action_url, {"action": "remove"})
        self.assertFalse(
            SavedOpportunity.objects.filter(
                user=self.owner,
                opportunity=self.opportunity,
            ).exists()
        )

    def test_expired_saved_items_remain_removable(self):
        self.client.force_login(self.owner)
        self.client.post(self.action_url, {"action": "save"})
        self.opportunity.deadline = timezone.now() - timedelta(days=1)
        self.opportunity.save()

        response = self.client.get(reverse("saved_opportunities"))
        self.assertContains(response, self.opportunity.title)
        self.assertContains(response, "no longer available on InfoHub")

        self.client.post(self.action_url, {"action": "remove"})
        self.assertFalse(SavedOpportunity.objects.exists())

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_reminder_preference_requires_explicit_opt_in_and_sends_nothing(self):
        self.client.force_login(self.owner)
        self.client.post(self.action_url, {"action": "save"})
        response = self.client.post(
            self.action_url,
            {
                "action": "update_reminder",
                "reminder_requested": "on",
                "next": "https://attacker.example/",
            },
        )
        saved_item = SavedOpportunity.objects.get(
            user=self.owner,
            opportunity=self.opportunity,
        )
        self.assertTrue(saved_item.reminder_requested)
        self.assertIsNotNone(saved_item.reminder_consent_at)
        self.assertEqual(response["Location"], reverse("saved_opportunities"))
        self.assertEqual(len(mail.outbox), 0)

        self.client.post(
            self.action_url,
            {"action": "update_reminder"},
        )
        saved_item.refresh_from_db()
        self.assertFalse(saved_item.reminder_requested)
        self.assertIsNone(saved_item.reminder_consent_at)

    def test_unpublished_opportunities_cannot_be_saved(self):
        self.client.force_login(self.owner)
        self.opportunity.status = Opportunity.Status.REVIEW
        self.opportunity.save()
        response = self.client.post(self.action_url, {"action": "save"})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(SavedOpportunity.objects.exists())


class InfoPageTests(TestCase):
    def test_required_information_pages_are_available(self):
        page_titles = {
            "about": "About InfoHub",
            "contact": "Contact",
            "privacy": "Privacy",
            "terms": "Terms",
            "source_policy": "Source and verification policy",
            "eligibility": "Eligibility information",
        }
        for route_name, title in page_titles.items():
            with self.subTest(page=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, title)

        privacy_response = self.client.get(reverse("privacy"))
        self.assertContains(privacy_response, "Draft for owner review")
