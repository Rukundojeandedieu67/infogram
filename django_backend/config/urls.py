from django.contrib import admin
from django.urls import include, path

from opportunities import views as opportunity_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("allauth.urls")),
    path("", opportunity_views.home, name="home"),
    path("opportunities/", opportunity_views.opportunity_list, name="opportunity_list"),
    path(
        "opportunities/saved/",
        opportunity_views.saved_opportunities,
        name="saved_opportunities",
    ),
    path(
        "opportunities/<slug:slug>/save/",
        opportunity_views.saved_opportunity_action,
        name="saved_opportunity_action",
    ),
    path(
        "opportunities/<slug:slug>/",
        opportunity_views.opportunity_detail,
        name="opportunity_detail",
    ),
    path("about/", opportunity_views.content_page, {"page_slug": "about"}, name="about"),
    path(
        "contact/",
        opportunity_views.content_page,
        {"page_slug": "contact"},
        name="contact",
    ),
    path(
        "privacy/",
        opportunity_views.content_page,
        {"page_slug": "privacy"},
        name="privacy",
    ),
    path(
        "terms/",
        opportunity_views.content_page,
        {"page_slug": "terms"},
        name="terms",
    ),
    path(
        "source-policy/",
        opportunity_views.content_page,
        {"page_slug": "sources"},
        name="source_policy",
    ),
    path(
        "eligibility/",
        opportunity_views.content_page,
        {"page_slug": "eligibility"},
        name="eligibility",
    ),
]
from django.contrib import admin
