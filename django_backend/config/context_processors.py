from django.conf import settings


def google_oauth_enabled(request):
    provider = settings.SOCIALACCOUNT_PROVIDERS.get("google", {})
    return {"google_oauth_enabled": bool(provider.get("APP"))}
