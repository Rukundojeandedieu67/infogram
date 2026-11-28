# InfoHub Django foundation

This is the new Django application. The existing PHP application remains untouched while this version is built and tested separately.

The repository-root `render.yaml` deploys this service from `django_backend`. It runs Django migrations at service startup; check Render logs after the first deploy to confirm the migrations succeed.

## Local development

Requires Python 3.11 or newer.

```powershell
cd django_backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

In local development, email verification messages are printed to the terminal. Add Google OAuth credentials to `.env` to enable Google sign-in. Never commit `.env` or paste credentials into source files.
The initial account uses email verification, a rate-limited sign-in, and a 12-character minimum password policy.

## Deployment configuration

The Render Blueprint deploys the Django web service only. Set `DATABASE_URL` to the Supabase PostgreSQL connection string in Render's environment settings. Set the Google OAuth client ID and secret, plus Mailjet SMTP credentials, there as well. Configure the matching Render callback URL in Google OAuth:

`https://<your-render-host>/accounts/google/login/callback/`

Run Django migrations against the intended database before switching real users to the new application. The current project has no real data, so its initial database can be created with `python manage.py migrate`.
After the first migration, update the Django Sites domain in `/admin/sites/site/1/change/` to the actual Render hostname before sending account verification emails.
For a custom domain, set both `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` in Render's environment settings.
Before sending, configure an authorized sender address in Mailjet and use that sender as `DEFAULT_FROM_EMAIL`.

The free Render web service may sleep when idle. Free-tier Supabase projects can pause after inactivity. This setup is appropriate for development and a prototype, not a promise of always-on delivery or precise scheduled jobs.

## Current scope

- Django email-based accounts with mandatory email verification.
- Optional Google sign-in using django-allauth; secrets come from environment variables.
- PostgreSQL via `DATABASE_URL`, with SQLite only for local development.
- Owner-controlled source and opportunity management through Django admin, with a controlled status lifecycle and an actor/time audit trail.
- Audience tagging for students, refugees, displaced people, professionals, entrepreneurs, and researchers.
- Public opportunity detail pages show eligibility, application guidance, location, deadline, and original-source attribution.
- Search supports opportunity type, country, region, audience, and deadline filters with pagination. Invalid filter values are ignored with a visible notice.
- Signed-in users can keep private saved-opportunity lists and explicitly record a deadline-reminder preference. Reminder emails are not enabled or sent.
- About, Contact, Privacy, Terms, source-policy, and eligibility pages are available. Privacy and Terms are drafts for owner review; no platform support contact has been configured.
- Responsive HTML/CSS/JavaScript landing, search, detail, and saved-opportunity pages with the InfoHub brand logo and favicon.

Newsletter delivery, subscriber consent/unsubscribe management, collection jobs, AI-assisted extraction, notifications, and automated publishing are intentionally not enabled.
