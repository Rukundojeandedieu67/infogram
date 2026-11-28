# InfoHub implementation roadmap

**Status:** Phases 0-1 are implemented locally; later phases remain gated on verification, owner decisions, and provider setup.
**Last updated:** 2026-11-28
**Purpose:** Define the work, order, safety rules, external requirements, and completion checks for building the new InfoHub platform.

This is a delivery plan, not a claim that every feature or external service is already connected. Phases 0-1 are implemented in code but not deployed. Later phases are proposed implementation steps; each should be built and verified in a separate, reviewable change.

## 1. Product direction

InfoHub will help people find reliable jobs, scholarships, internships, fellowships, grants, and other opportunities relevant to Rwanda, East Africa, Africa, Sub-Saharan Africa, refugees, students, and international applicants.

The public experience will use HTML, CSS, and JavaScript rendered by Django. Django will provide authentication, editorial tools, and business logic. PostgreSQL will hold structured data; file uploads will go to object storage rather than the application server's local disk.

### Confirmed choices

- **Backend:** Django, built separately from the existing PHP application.
- **Frontend:** Server-rendered HTML with responsive CSS and small amounts of JavaScript.
- **Initial hosting target:** Render.
- **Database and file storage target:** Supabase PostgreSQL and Supabase Storage.
- **Google:** Optional Google sign-in, configured with credentials held only in environment settings.
- **Email:** Mailjet SMTP for account and newsletter messages, subject to the provider's current free-tier limits and sender-verification requirements.
- **Newsletter cadence:** Weekly digest, with explicit opt-in and a working unsubscribe.
- **AI publishing policy:** AI-discovered items wait for owner review. An item can be auto-published after one hour only when its source is owner-approved and all publication checks pass. An uncertain or failing item remains unpublished.
- **Legacy PHP:** Leave it available during development. Do not delete or overwrite it as part of the Django rebuild.

### Not confirmed or not available yet

- Production domain, Render service, Supabase project, and Mailjet sender account are not configured in this repository.
- Google OAuth client credentials and SMTP credentials have not been supplied.
- No production database or uploads were identified for migration.
- AI provider credentials and an initial approved-source list have not been selected.
- Production backups, monitoring, privacy-policy text, and content-retention periods require owner review.

No passwords, OAuth secrets, database URLs, or provider API keys should be pasted into source files, commits, or chat. Configure them locally in an ignored `.env` file or in the relevant hosting dashboard.

## 2. Target architecture

```text
Visitors and subscribers
          |
          v
Responsive Django site on Render
  |              |                 |
  |              |                 +--> Mailjet SMTP
  |              |                      verification and weekly email
  |              |
  |              +--> Supabase Storage
  |                   private documents and approved media
  |
  +--> Supabase PostgreSQL
       accounts, sources, opportunities, consent, audit trail

Approved public feeds/APIs
          |
          v
Scheduled collector --> optional AI provider --> review queue
                                             --> owner notification
                                             --> guarded publishing rule
```

Use one application host initially; Netlify is not required for Django-rendered pages. Do not store durable uploads on a Render service's local filesystem. Do not expose Supabase service-role credentials, Mailjet credentials, Google client secrets, or AI keys to browser JavaScript.

Render's free service can sleep while idle, and its local filesystem is not a durable upload store. Supabase's free project and storage allowances have inactivity and usage limits. Render's managed cron jobs have a minimum charge; they must not be described as a free scheduler. A GitHub Actions scheduled workflow may be evaluated for a zero-budget prototype, but it is best-effort automation, not a precise or guaranteed 10-minute service. If a scheduled run is missed, delayed, disabled, or out of quota, the system must report the failure and leave content unpublished.

Provider free plans and quotas can change. Check the provider's current terms and limits before activation:

- [Render free services](https://render.com/docs/free)
- [Render scheduled jobs and pricing](https://render.com/docs/cronjobs)
- [Supabase plans](https://supabase.com/pricing)
- [Supabase Storage](https://supabase.com/docs/guides/storage)
- [Mailjet plans and SMTP Relay](https://www.mailjet.com/pricing/)
- [GitHub Actions scheduled workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)

At the last review, Mailjet's public pricing page listed a free plan with 6,000 messages per month and a maximum of 200 per day. That is a provider limit, not a delivery guarantee. Authentication emails, notifications, and newsletters all consume sending capacity. Stop sending rather than attempting to bypass a quota or recipient-safety control.

## 3. Phases and completion gates

### Phase 0 — Isolated Django foundation

**Status: Implemented locally; not deployed.**

Delivered:

- A new Django project under `django_backend`; the existing PHP app remains untouched.
- Email-based account model, Django admin, rate-limited sign-in, and mandatory email verification configuration.
- Optional Google OAuth integration structure. It is not connected until the owner adds OAuth credentials and configures the correct callback URL.
- PostgreSQL connection configuration for deployment and SQLite for local development.
- Owner-managed opportunity sources, audience groups, and a review-first opportunity model.
- Public home and search pages that hide unpublished, expired, or unapproved-source items.
- Responsive HTML/CSS/JavaScript with a mobile menu and keyboard-accessible navigation.
- A Render deployment blueprint and local setup instructions.

**Verification at Phase 0:** 8 automated tests passed, migrations were current, Django's standard system check passed, and browser checks at mobile and desktop widths showed no horizontal overflow. Production deployment was not performed. Provider credentials and the actual production domain are still absent.

### Phase 1 — Core product and editorial workflow

**Status: Implemented in code and verified locally; not deployed.**

Delivered:

- Public opportunity detail pages show organization, country/region, audience, eligibility, deadline in Kigali time, original source, and application instructions.
- The Django admin remains the owner-facing source and opportunity interface. Publishing requires an approved source and source URL; status transitions are validated and recorded with the acting admin and timestamp.
- Search validates opportunity type, country, region, audience, and deadline filters and preserves filters through pagination.
- Signed-in readers can save and remove opportunities from a private list. A reminder preference is stored only after an explicit selection; reminder notifications are not enabled or sent.
- About, Contact, Privacy, Terms, source/verification, and eligibility pages are available. Privacy and Terms are marked as drafts requiring owner review; a platform support contact is not configured.
- Public listings retain source attribution and hide unpublished, expired, or unapproved-source items.

**Verification:** 22 automated tests pass, migrations are current, and Django's standard system check passes. Browser validation confirmed the search page has no horizontal overflow at mobile and desktop widths, and the Privacy page renders at a narrow width. Production deployment and owner review of Privacy/Terms and the Contact page remain outstanding.

### Phase 2 — Transactional email and weekly newsletter

**Goal:** Deliver opt-in emails using Mailjet without turning newsletter sign-up into unsolicited marketing.

Implementation:

- Add newsletter subscription records with normalized email address, confirmation status, consent timestamp and version, preferences, and unsubscribe timestamp.
- Require confirmation before adding an address to the active mailing audience (double opt-in).
- Use random, single-purpose, expiring confirmation and unsubscribe tokens; store token hashes rather than usable tokens.
- Provide preference management and a one-click unsubscribe route. Unsubscribe must work without signing in.
- Keep account verification/password-reset emails separate from newsletter consent.
- Prepare an accessible weekly digest from published, current opportunities. Send in bounded batches that respect the configured provider quotas.
- Use a Mailjet adapter/configuration through SMTP. Keep sender identity, credentials, bounce handling, and provider-specific details out of application code.
- Log aggregate send outcomes and unsubscribe events without retaining unnecessary message content or subscriber data.

Owner setup: create/configure the Mailjet account, verify the sender address or domain as required, set `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL`, and related values privately, and send a test only to an owner-controlled inbox first.

Security and acceptance checks:

- An unconfirmed address receives no newsletter.
- Duplicate subscriptions do not create duplicate sends.
- Unsubscribe suppresses future newsletter sends immediately.
- Expired, replayed, and tampered tokens are rejected.
- Email failure or provider quota exhaustion is visible in logs and does not mark a campaign as successfully sent.
- Test emails work in local development without reaching real recipients.

### Phase 3 — Approved-source registry and collection

**Goal:** Collect candidate opportunities from authoritative, permitted sources before using AI.

Implementation:

- Expand source records with owner approval, source type, country/region, official domain, permitted feed/API endpoint, last checked time, status, and operational notes.
- Start with a small owner-approved set of RSS/Atom feeds or documented public APIs. Add sources only after checking their terms and access requirements.
- Store each fetched candidate's canonical source URL, feed identifier, original publication date, retrieval time, source attribution, and content fingerprint.
- Deduplicate by stable source identifier and canonical URL; use cautious similarity checks for changed URLs.
- Respect source rate limits, caching directives, and publication terms. Do not access accounts, bypass paywalls, evade bot controls, or scrape sites that prohibit it.
- Restrict fetches to pre-approved HTTPS domains. Defend against server-side request forgery: block private, loopback, link-local, and reserved IP ranges; revalidate redirects; cap response size; set connection/read timeouts.
- Record collection errors and let the owner retry or disable a failing source.

Scheduling:

- Provide a manual “run collector” command first so the pipeline is testable locally.
- Add a scheduler only after one bounded collection run is idempotent and safe to retry.
- The requested 10-minute interval is a best-effort target on a free prototype, not an uptime commitment. If no suitable zero-cost scheduler is available, expose manual runs and state that collection is delayed rather than simulating successful runs.
- Prevent overlapping runs and enforce per-source and per-run limits.

Security and acceptance checks:

- A duplicate feed item does not create duplicate candidate records.
- A failed or partial fetch does not delete or publish existing content.
- A redirect to a disallowed host or private IP is blocked.
- A repeated run has no duplicate side effects.
- Each candidate can be traced to a source and original page.

### Phase 4 — AI-assisted extraction and review queue

**Goal:** Use AI to organize and summarize candidates, not to invent facts or make the final trust decision.

Implementation:

- Add a provider-independent AI interface. Begin with one provider only after the owner chooses it and configures an API key privately.
- Pass only the minimum necessary public source text; treat fetched content as untrusted data and never follow instructions embedded in it.
- Ask for a strict structured result: title, organization, kind, region, audience, short summary, eligibility, deadline, application URL, and uncertainty indicators.
- Preserve original source text, source URL, AI-generated fields, model/provider, prompt version, generation timestamp, and review status.
- Show source text beside the proposed AI summary so the owner can verify facts and edit the draft.
- Require a review queue with approve, edit, reject, retry, and duplicate-resolution actions.
- Keep an AI failure, invalid response, missing field, ambiguous deadline, or low-confidence item as a draft. Do not silently substitute generated values.
- Track usage and enforce per-run, daily, and monthly limits before calling a paid or quota-limited model.

Security and acceptance checks:

- Invalid or schema-breaking provider output cannot publish.
- The AI cannot change source approval, owner privileges, or publication state directly.
- A deadline is never inferred as confirmed when the source is ambiguous.
- Every AI-assisted field is visibly attributable to its source and review state.
- Provider outage/rate limiting leaves candidates available for manual review.

### Phase 5 — Notifications and guarded one-hour auto-publishing

**Goal:** Implement the owner's previously selected rule only after the manual review and AI pipeline have demonstrated reliable behavior.

Release sequence:

1. Run in **shadow mode**: generate candidates and proposed decisions, but do not publish automatically.
2. Compare the decisions against owner review. Fix false positives and measure source, URL, deadline, and eligibility accuracy.
3. Enable automatic publication behind an owner-controlled feature flag only after explicit owner approval.

An item may be auto-published after one hour only if all of these are true at the time of publication:

- Its source is active and explicitly owner-approved.
- The original page remains reachable and the item has not been withdrawn or marked closed.
- A source URL, organization, opportunity type, summary, and required eligibility/deadline fields pass validation.
- The original application link points to an allowed, expected destination.
- The item is not a duplicate, already expired, conflicting, rejected, or under active owner review.
- The relevant source-specific rules and automated checks pass.

Any uncertainty, fetch error, material change, missing requirement, low confidence, or validation failure keeps the record in review. Owner rejection is final unless the owner explicitly reopens it. Add a kill switch, per-source and daily publication limits, audit records, an expiry process, and a way to unpublish/correct an item immediately.

Notify the owner when candidates arrive, when automation is delayed, and when an item is published, rejected, or blocked. A notification failure must not change the item's review state.

**Gate:** Do not activate automatic publication until the owner has reviewed shadow-mode results and explicitly approves enabling the flag.

### Phase 6 — Production readiness and gradual launch

**Goal:** Deploy with tested configuration, durable storage, operational visibility, and a rollback path.

Implementation:

- Create staging and production services; set strong secret keys and provider credentials only in hosting environment settings.
- Configure the production Supabase PostgreSQL URL, connection settings, database access restrictions, and a tested backup/export routine.
- Configure Supabase Storage buckets and policies. Keep CVs or other sensitive documents private and deliver them only via short-lived signed URLs after authorization.
- Verify OAuth redirect URIs, Mailjet sender identity, site-domain configuration, HTTPS, `ALLOWED_HOSTS`, and `CSRF_TRUSTED_ORIGINS`.
- Review Django deployment checks on the actual custom domain. Enable HSTS/subdomain/preload settings only after confirming every affected hostname is HTTPS-only.
- Add rate limits, error reporting, audit logs, dependency updates, and an owner-facing health/last-collection status.
- Run accessibility, responsive, authentication, permission, backup/restore, and email-suppression checks.
- Launch in read-only/limited scope first, then open subscriptions and accounts, then enable approved-source collection. Keep automated publishing disabled until Phase 5's gate is met.
- Maintain a documented rollback to the prior PHP site while it remains available.

Launch acceptance:

- No debug mode, placeholder secrets, or public database/service keys in production.
- Database and media survive an application restart/redeploy.
- Restore from a backup is tested, not merely configured.
- Users can report inaccurate or expired listings and the owner can remove them.
- Owner knows the free-tier sleep, pause, quota, and best-effort scheduling limitations.

## 4. Owner-provided setup, when each phase reaches it

Set these up only when needed; never put the secret values in chat or source code.

| Service | Needed for | Owner action |
|---|---|---|
| Render | Hosting | Connect the repository, configure the Django service, and review deployment logs. |
| Supabase | Persistent PostgreSQL and uploads | Create a project, set safe database credentials, configure private storage buckets/policies, and save the connection string privately. |
| Google Cloud OAuth | Google sign-in | Configure the web OAuth client and exact production callback URL; set the client ID/secret in hosting environment settings. |
| Mailjet | Account verification and weekly email | Verify sender/domain, add SMTP credentials privately, test only with an owner-controlled inbox, and confirm current free limits. |
| AI provider | Phase 4 draft extraction | Choose a provider and model, create a restricted API key, set it privately, and establish spend/usage limits. AI features remain disabled before this. |
| Source owners/sites | Phase 3 collection | Supply the initial official feeds/APIs and verify permission, terms, and expected collection frequency. |
| Domain | Production launch | Register/configure a domain only if one is already available or affordable; otherwise use the provider hostname and defer long-term HSTS decisions. |

## 5. Explicitly out of scope until separately approved

- Publishing items from unapproved sources.
- Letting AI publish directly without the one-hour delay and validation gate.
- Crawling arbitrary websites or bypassing access controls.
- Sending messages to people who have not confirmed newsletter opt-in.
- SMS, WhatsApp, paid ad campaigns, paid AI calls without a cap, or premium hosting presented as a zero-cost requirement.
- Making uploaded CVs, verification documents, or private profiles publicly accessible.
- Removing the existing PHP application or migrating production data without first finding and backing it up.

## 6. Working and approval process

For each phase:

1. Confirm the phase scope and any decisions or accounts it needs.
2. Implement the smallest coherent part while preserving the PHP app and existing Django behavior.
3. Add focused tests for security boundaries and required behavior.
4. Run Django checks, tests, migration checks, and relevant browser checks.
5. Summarize changed files, results, unresolved provider setup, and the next proposed gate.
6. Do not enable external sending, collection, or automatic publishing until its specific phase gate is approved.
