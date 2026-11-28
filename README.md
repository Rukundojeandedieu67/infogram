# InfoHub

InfoHub helps people discover jobs, scholarships, internships, fellowships,
grants, and other opportunities relevant to Rwanda, East Africa, and beyond.
The current application is a Django site rendered with responsive HTML, CSS,
and JavaScript.

> **Project status:** The Django foundation and Phase 1 opportunity workflow
> are implemented. The app has not been deployed to production. The existing
> PHP application remains in the repository and has not been replaced.

## What works today

- Email-based accounts with mandatory email verification and optional Google
  sign-in when credentials are configured.
- An owner-operated Django admin for managing sources and opportunities,
  including review, publishing, rejection, expiry, and status-change history.
- Public opportunity listings and detail pages with source attribution,
  eligibility information, application guidance, location, and deadlines.
- Search and filters for type, audience, region, country, and deadline, with
  pagination.
- Private saved-opportunity lists for signed-in users.
- An optional reminder preference on a saved listing. **Reminder emails are
  not enabled or sent.**
- About, Contact, Privacy, Terms, source policy, and eligibility pages.
- Responsive blue-and-green branding using the InfoHub logo and a matching
  browser favicon.

Privacy and Terms are draft copy that requires owner review before public
launch. A platform support contact has not yet been configured.

## Run locally

Requires Python 3.11 or newer. In PowerShell:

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

Open `http://127.0.0.1:8000/`. In local development, email verification
messages are printed to the terminal. Use the Django admin at
`http://127.0.0.1:8000/admin/` to approve sources and manage listings.

For Google sign-in, add the OAuth client ID and secret to the ignored
`django_backend/.env` file and configure the matching OAuth callback URL.
Never commit `.env` or put credentials in source code.

## Run checks and tests

From `django_backend` with the virtual environment activated:

```powershell
$env:DJANGO_DEBUG = "true"
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

## Deployment

The repository includes a Render Blueprint in [`render.yaml`](./render.yaml).
It describes a Django web service; it does not mean a production service or
credentials have already been configured.

Before deploying, configure the required environment variables privately in
the hosting dashboard. Production requires a strong `DJANGO_SECRET_KEY`,
`DATABASE_URL`, allowed hosts, and verified SMTP sender credentials. Configure
Google OAuth only if enabling Google sign-in, and set its production callback
URL. Update the Django Site domain after the first migration. Do not use
SQLite or a local filesystem for production data and durable uploads.

See the [Django application guide](./django_backend/README.md) for detailed
local and deployment configuration.

## Not enabled

Newsletter subscriptions and delivery, reminder emails, opportunity
collection, scheduled jobs, AI-assisted extraction, notifications, and
automated publishing are not implemented or enabled. Production hosting,
database, storage, email credentials, and a public support channel still
require setup. No production user data migration has been performed.
