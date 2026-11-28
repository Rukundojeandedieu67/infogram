from datetime import datetime, time, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Exists, OuterRef, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .models import Audience, Opportunity, SavedOpportunity

CONTENT_PAGES = {
    "about": {
        "title": "About InfoHub",
        "intro": "Opportunities exist. Accessing them should not depend on who you know, where you live, or how many platforms you can search.",
        "sections": [
            (
                "The information gap",
                "Useful opportunities are often scattered across websites, social media pages, "
                "institutional announcements, newsletters, and online communities. People can "
                "discover them too late, or never hear about them at all. InfoHub exists to make "
                "that information easier to find.",
            ),
            (
                "What makes InfoHub useful",
                "Search by opportunity type, location, audience, and deadline. Review clear "
                "summaries and eligibility information, then follow the original source link to "
                "confirm requirements and apply. Listings cover Rwanda, Africa, and international "
                "opportunities.",
            ),
            (
                "Who we serve",
                "InfoHub is for students, graduates, refugees and displaced people, professionals, "
                "entrepreneurs, and researchers looking for a next step in learning, work, or a "
                "new idea.",
            ),
            (
                "What you can discover",
                "Explore scholarships and education programmes, jobs and career opportunities, "
                "internships and fellowships, grants, events, and other calls. The available "
                "listings grow as reviewed opportunities are published.",
            ),
        ],
        "vision": "A world where opportunities are accessible to everyone, regardless of location, connections, or access to information.",
        "mission": "To make opportunity discovery easier by organizing, connecting, and sharing relevant information through one accessible digital platform.",
        "values": ["Accessibility", "Transparency", "Inclusivity", "Reliability", "Empowerment"],
    },
    "contact": {
        "title": "Contact",
        "intro": "Use the original organization’s source page for questions about a specific opportunity.",
        "sections": [
            (
                "Platform support",
                "A platform support contact channel has not yet been configured. It will be "
                "published here before the service is launched to the public.",
            ),
        ],
    },
    "privacy": {
        "title": "Privacy",
        "intro": "This page describes the account and saved-opportunity data used by the current prototype.",
        "draft_notice": True,
        "sections": [
            (
                "Information used",
                "The service stores account email and verification records, optional name or "
                "profile details supplied by the account holder or an enabled sign-in provider, "
                "saved opportunity records, and any reminder preference explicitly selected by "
                "the account holder. Reminder emails and newsletters are not currently sent.",
            ),
            (
                "Account email",
                "Account email verification is separate from optional saved-opportunity "
                "reminder preferences. An email address is not subscribed to a newsletter by "
                "creating an account.",
            ),
            (
                "Owner review required",
                "Before public launch, the owner must approve the data-retention period, "
                "account-deletion process, and a working privacy contact channel.",
            ),
        ],
    },
    "terms": {
        "title": "Terms",
        "intro": "InfoHub is an opportunity discovery service; the original publisher controls each application.",
        "draft_notice": True,
        "sections": [
            (
                "Verify before applying",
                "Opportunity details are provided for discovery and may change. Check the "
                "linked organization’s source for current eligibility, deadlines, and application "
                "instructions before taking action.",
            ),
            (
                "No guarantee",
                "A listing does not guarantee eligibility, selection, funding, employment, or "
                "continued availability. Contact the original organization about its decisions.",
            ),
        ],
    },
    "sources": {
        "title": "Source and verification policy",
        "intro": "Listings are published only when their source is owner-approved and the original source link is available.",
        "sections": [
            (
                "Review",
                "The owner reviews sources and opportunity details before publication. "
                "Unreviewed or unapproved-source items are not shown in public results.",
            ),
            (
                "Attribution",
                "Each listing links to its original source. Source organizations remain "
                "responsible for their own application details and updates.",
            ),
            (
                "Corrections",
                "If a listing appears inaccurate or expired, use the original source to verify "
                "it. Platform support details will be added before public launch.",
            ),
        ],
    },
    "eligibility": {
        "title": "Eligibility information",
        "intro": "Eligibility information helps readers decide what to investigate; it does not replace the original requirements.",
        "sections": [
            (
                "Check the original requirements",
                "Descriptions may be shortened for readability. The linked source is authoritative "
                "for citizenship, residency, age, study level, experience, documents, and other "
                "eligibility criteria.",
            ),
            (
                "Deadlines and time zones",
                "A displayed deadline uses the InfoHub local time zone (Africa/Kigali). Check "
                "the original listing for its stated time zone and submission cut-off.",
            ),
        ],
    },
}


def _saved_opportunity_ids(request):
    if not request.user.is_authenticated:
        return set()
    return set(
        SavedOpportunity.objects.filter(user=request.user).values_list(
            "opportunity_id",
            flat=True,
        )
    )


def home(request):
    latest_opportunities = Opportunity.objects.public()[:3]
    return render(
        request,
        "opportunities/home.html",
        {
            "latest_opportunities": latest_opportunities,
            "saved_ids": _saved_opportunity_ids(request),
        },
    )


def opportunity_list(request):
    public_opportunities = Opportunity.objects.public()
    opportunities = public_opportunities
    query = request.GET.get("q", "").strip()
    filter_errors = []
    if len(query) > 100:
        query = query[:100]
        filter_errors.append("Search text was limited to 100 characters.")
    kind = request.GET.get("kind", "")
    region = request.GET.get("region", "")
    audience = request.GET.get("audience", "")
    country_requested = request.GET.get("country", "").strip()
    deadline_filter = request.GET.get("deadline", "")
    deadline_before = request.GET.get("deadline_before", "").strip()
    available_countries = list(
        public_opportunities.exclude(country="")
        .order_by("country")
        .values_list("country", flat=True)
        .distinct()
    )

    valid_kinds = {value for value, _label in Opportunity.Kind.choices}
    if kind in valid_kinds:
        opportunities = opportunities.filter(kind=kind)
    else:
        if kind:
            filter_errors.append("The opportunity type filter was invalid and was ignored.")
        kind = ""

    valid_regions = {value for value, _label in Opportunity.Region.choices}
    if region in valid_regions:
        opportunities = opportunities.filter(region=region)
    else:
        if region:
            filter_errors.append("The region filter was invalid and was ignored.")
        region = ""

    audiences = Audience.objects.all()
    if audiences.filter(slug=audience).exists():
        opportunities = opportunities.filter(
            Q(audiences__slug=audience) | Q(audiences__slug="everyone")
        ).distinct()
    else:
        if audience:
            filter_errors.append("The audience filter was invalid and was ignored.")
        audience = ""

    country_lookup = {value.casefold(): value for value in available_countries}
    country = country_lookup.get(country_requested.casefold(), "")
    if country:
        opportunities = opportunities.filter(country__iexact=country)
    elif country_requested:
        filter_errors.append("The country filter was invalid and was ignored.")

    valid_deadline_filters = {"has_deadline", "no_deadline", "closing_soon"}
    if deadline_filter not in valid_deadline_filters:
        if deadline_filter:
            filter_errors.append("The deadline filter was invalid and was ignored.")
        deadline_filter = ""
    elif deadline_filter == "has_deadline":
        opportunities = opportunities.filter(deadline__isnull=False)
    elif deadline_filter == "no_deadline":
        opportunities = opportunities.filter(deadline__isnull=True)
    else:
        opportunities = opportunities.filter(
            deadline__gte=timezone.now(),
            deadline__lte=timezone.now() + timedelta(days=30),
        )

    if deadline_before:
        try:
            deadline_date = datetime.strptime(deadline_before, "%Y-%m-%d").date()
        except ValueError:
            deadline_before = ""
        else:
            if deadline_date.isoformat() != deadline_before:
                deadline_before = ""
        if not deadline_before:
            filter_errors.append("The deadline date was invalid and was ignored.")
        if deadline_before:
            deadline_end = timezone.make_aware(
                datetime.combine(deadline_date, time.max),
                timezone.get_current_timezone(),
            )
            opportunities = opportunities.filter(
                deadline__isnull=False,
                deadline__lte=deadline_end,
            )

    if query:
        opportunities = opportunities.filter(
            Q(title__icontains=query)
            | Q(organization__icontains=query)
            | Q(summary__icontains=query)
            | Q(eligibility__icontains=query)
            | Q(country__icontains=query)
        )

    paginator = Paginator(opportunities, 12)
    page_number = request.GET.get("page")
    if page_number:
        try:
            page_number_value = int(page_number)
        except ValueError:
            filter_errors.append("The page number was invalid and was reset.")
        else:
            if page_number_value < 1 or page_number_value > paginator.num_pages:
                filter_errors.append("The page number was out of range and was adjusted.")
    page = paginator.get_page(page_number)
    query_params = request.GET.copy()
    query_params.pop("page", None)
    return render(
        request,
        "opportunities/list.html",
        {
            "page": page,
            "query": query,
            "kind": kind,
            "region": region,
            "audience": audience,
            "country": country,
            "deadline_filter": deadline_filter,
            "deadline_before": deadline_before,
            "audiences": audiences,
            "kinds": Opportunity.Kind.choices,
            "regions": Opportunity.Region.choices,
            "countries": available_countries,
            "pagination_query": query_params.urlencode(),
            "saved_ids": _saved_opportunity_ids(request),
            "filter_errors": filter_errors,
        },
    )


def opportunity_detail(request, slug):
    opportunity = get_object_or_404(
        Opportunity.objects.public()
        .select_related("source")
        .prefetch_related("audiences"),
        slug=slug,
    )
    saved_item = None
    if request.user.is_authenticated:
        saved_item = SavedOpportunity.objects.filter(
            user=request.user,
            opportunity=opportunity,
        ).first()
    return render(
        request,
        "opportunities/detail.html",
        {
            "opportunity": opportunity,
            "saved_item": saved_item,
        },
    )


def _safe_return_url(request):
    target = request.POST.get("next", "")
    if target and url_has_allowed_host_and_scheme(
        target,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return target
    return reverse("saved_opportunities")


@login_required
@require_POST
def saved_opportunity_action(request, slug):
    action = request.POST.get("action")
    if action == "save":
        opportunity = get_object_or_404(Opportunity.objects.public(), slug=slug)
        SavedOpportunity.objects.get_or_create(
            user=request.user,
            opportunity=opportunity,
        )
        messages.success(request, "Opportunity saved to your list.")
    elif action == "remove":
        SavedOpportunity.objects.filter(
            user=request.user,
            opportunity__slug=slug,
        ).delete()
        messages.success(request, "Opportunity removed from your saved list.")
    elif action == "update_reminder":
        saved_item = get_object_or_404(
            SavedOpportunity.objects.filter(
                opportunity__in=Opportunity.objects.public()
            ).select_related("opportunity"),
            user=request.user,
            opportunity__slug=slug,
        )
        reminder_requested = request.POST.get("reminder_requested") == "on"
        if reminder_requested != saved_item.reminder_requested:
            saved_item.reminder_requested = reminder_requested
            saved_item.reminder_consent_at = (
                timezone.now() if reminder_requested else None
            )
            saved_item.save(
                update_fields=(
                    "reminder_requested",
                    "reminder_consent_at",
                    "updated_at",
                )
            )
        messages.success(
            request,
            "Reminder preference saved. Reminder emails are not enabled yet.",
        )
    else:
        messages.error(request, "Choose a valid saved-opportunity action.")
    return redirect(_safe_return_url(request))


@login_required
def saved_opportunities(request):
    public_opportunities = Opportunity.objects.public()
    saved_items = (
        SavedOpportunity.objects.filter(user=request.user)
        .annotate(
            opportunity_is_public=Exists(
                public_opportunities.filter(pk=OuterRef("opportunity_id"))
            )
        )
        .select_related("opportunity", "opportunity__source")
    )
    return render(
        request,
        "opportunities/saved.html",
        {"saved_items": saved_items},
    )


def content_page(request, page_slug):
    page = CONTENT_PAGES.get(page_slug)
    if page is None:
        raise Http404
    return render(
        request,
        "content_page.html",
        {
            "page_slug": page_slug,
            **page,
        },
    )
