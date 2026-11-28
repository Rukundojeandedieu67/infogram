from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone
from django.utils.text import slugify


class Source(models.Model):
    class SourceType(models.TextChoices):
        GOVERNMENT = "government", "Government"
        UNIVERSITY = "university", "University"
        NGO = "ngo", "Non-profit organization"
        INTERNATIONAL = "international", "International organization"
        EMPLOYER = "employer", "Employer"
        OTHER = "other", "Other"

    name = models.CharField(max_length=180, unique=True)
    website = models.URLField()
    source_type = models.CharField(
        max_length=24,
        choices=SourceType.choices,
        default=SourceType.OTHER,
    )
    country_code = models.CharField(max_length=2, default="RW")
    is_approved = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("name",)

    def __str__(self):
        return self.name


class Audience(models.Model):
    slug = models.SlugField(max_length=40, unique=True)
    name = models.CharField(max_length=80, unique=True)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ("display_order", "name")

    def __str__(self):
        return self.name


class OpportunityQuerySet(models.QuerySet):
    def public(self):
        return (
            self.filter(status=Opportunity.Status.PUBLISHED)
            .filter(source__is_approved=True)
            .filter(Q(deadline__isnull=True) | Q(deadline__gte=timezone.now()))
            .exclude(source_url="")
        )


class Opportunity(models.Model):
    class Kind(models.TextChoices):
        JOB = "job", "Job"
        SCHOLARSHIP = "scholarship", "Scholarship"
        INTERNSHIP = "internship", "Internship"
        FELLOWSHIP = "fellowship", "Fellowship"
        GRANT = "grant", "Grant"
        EVENT = "event", "Event"
        OTHER = "other", "Other"

    class Region(models.TextChoices):
        RWANDA = "rwanda", "Rwanda"
        EAST_AFRICA = "east_africa", "East Africa"
        AFRICA = "africa", "Africa"
        SUB_SAHARAN_AFRICA = "sub_saharan_africa", "Sub-Saharan Africa"
        GLOBAL = "global", "Global"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        REVIEW = "review", "Needs review"
        PUBLISHED = "published", "Published"
        REJECTED = "rejected", "Rejected"
        EXPIRED = "expired", "Expired"

    title = models.CharField(max_length=240)
    slug = models.SlugField(max_length=260, unique=True, blank=True)
    kind = models.CharField(max_length=20, choices=Kind.choices)
    region = models.CharField(
        max_length=24,
        choices=Region.choices,
        default=Region.RWANDA,
    )
    organization = models.CharField(max_length=200, blank=True)
    summary = models.CharField(max_length=360)
    description = models.TextField(blank=True)
    eligibility = models.TextField(blank=True)
    source = models.ForeignKey(
        Source,
        on_delete=models.PROTECT,
        related_name="opportunities",
        null=True,
        blank=True,
    )
    audiences = models.ManyToManyField(
        Audience,
        related_name="opportunities",
        blank=True,
    )
    source_url = models.URLField(blank=True)
    deadline = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.REVIEW,
    )
    country = models.CharField(max_length=80, blank=True)
    application_instructions = models.TextField(blank=True)
    is_ai_generated = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="created_opportunities",
        null=True,
        blank=True,
    )
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = OpportunityQuerySet.as_manager()

    class Meta:
        ordering = ("-published_at", "-created_at")
        indexes = [
            models.Index(fields=("status", "kind", "published_at")),
            models.Index(fields=("region", "deadline")),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=("source", "source_url"),
                condition=~Q(source_url=""),
                name="unique_source_opportunity_url",
            )
        ]

    def clean(self):
        if self.pk:
            previous_status = (
                type(self).objects.filter(pk=self.pk)
                .values_list("status", flat=True)
                .first()
            )
            allowed_transitions = {
                self.Status.DRAFT: {self.Status.REVIEW, self.Status.REJECTED},
                self.Status.REVIEW: {
                    self.Status.DRAFT,
                    self.Status.PUBLISHED,
                    self.Status.REJECTED,
                },
                self.Status.PUBLISHED: {self.Status.REVIEW, self.Status.EXPIRED},
                self.Status.REJECTED: {self.Status.DRAFT},
                self.Status.EXPIRED: {self.Status.DRAFT, self.Status.REVIEW},
            }
            if (
                previous_status
                and previous_status != self.status
                and self.status
                not in allowed_transitions.get(previous_status, set())
            ):
                raise ValidationError(
                    {
                        "status": (
                            f"Cannot move an opportunity from {previous_status} "
                            f"to {self.status}."
                        )
                    }
                )

        if self.status == self.Status.PUBLISHED:
            if not self.source_url:
                raise ValidationError({"source_url": "A source link is required to publish."})
            if not self.source_id:
                raise ValidationError({"source": "An approved source is required to publish."})
            if not self.source.is_approved:
                raise ValidationError(
                    {"source": "Opportunities from unapproved sources cannot be published."}
                )

        self.country = (self.country or "").strip()

    def save(self, *args, **kwargs):
        previous_status = None
        if self.pk:
            previous_status = (
                type(self).objects.filter(pk=self.pk)
                .values_list("status", flat=True)
                .first()
            )
        if not self.slug:
            base_slug = slugify(self.title)[:240] or "opportunity"
            candidate = base_slug
            suffix = 2
            while type(self).objects.filter(slug=candidate).exclude(pk=self.pk).exists():
                candidate = f"{base_slug[:250]}-{suffix}"
                suffix += 1
            self.slug = candidate
        if self.status == self.Status.PUBLISHED and not self.published_at:
            self.published_at = timezone.now()
        if self.status == self.Status.PUBLISHED or (
            previous_status is not None and previous_status != self.status
        ):
            self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class OpportunityStatusHistory(models.Model):
    opportunity = models.ForeignKey(
        Opportunity,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    previous_status = models.CharField(max_length=16, blank=True)
    new_status = models.CharField(max_length=16, choices=Opportunity.Status.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="opportunity_status_changes",
        null=True,
        blank=True,
    )
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-changed_at", "-pk")

    def __str__(self):
        return f"{self.opportunity}: {self.previous_status or 'new'} -> {self.new_status}"


class SavedOpportunity(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="saved_opportunities",
    )
    opportunity = models.ForeignKey(
        Opportunity,
        on_delete=models.CASCADE,
        related_name="saved_by",
    )
    reminder_requested = models.BooleanField(default=False)
    reminder_consent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("user", "opportunity"),
                name="unique_saved_opportunity_per_user",
            )
        ]

    def __str__(self):
        return f"{self.user} saved {self.opportunity}"
