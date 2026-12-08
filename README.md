# ATELIER — Art beyond the frame

An original Django art exhibition management application. Navy, vermilion and warm paper; editorial typography; stitched controls; a torn-edge floral opening; scroll-led parallax; animated thread and ticker; a matching curator workspace.

**Project delivery · 05 December 2026**

## What is included

- **Public website:** home, searchable/filterable/sortable collection, six artwork detail pages, exhibition index and three exhibitions, artist index and three profiles, about, visit reservation, contact, enquiry confirmation, booking confirmation, private enquiry tracking, newsletter subscription.
- **Curator studio:** dashboard; CRUD for artworks, artists, exhibitions, art types, mediums and editable about/contact copy; enquiry search/status filtering and replies; booking and subscriber lists/deletion; profile and password change; explicit deletion confirmation; protected relational deletion; pagination.
- **Design:** locally bundled fonts/images; responsive layouts; keyboard focus; skip links; reduced-motion support; persistent motion toggle; accessible native image zoom dialog.
- **Documentation:** self-contained themed HTML, a themed PDF, 99 real browser screenshots of all delivered page types and public content sections, screenshot manifest, browser checks, setup notes and automated tests.
- **Database:** SQLite demo included; Django models and migrations support MySQL configuration. MySQL execution has NOT been verified in this environment.

## 1. Quick start — SQLite demo

Use Python 3.12+ (tested with Python 3.13 and Django 6.1.4).

```bash
cd atelier
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell alternative: .venv\Scripts\Activate.ps1
pip install -r requirements-base.txt
python manage.py migrate
# An initialized SQLite demo database is included.
# For a fresh database, optionally create sample content and a demo staff account:
DEMO_ADMIN_PASSWORD='Atelier@2026!' python manage.py seed_demo
python manage.py runserver
```

On Windows PowerShell, replace the environment-prefixed seed command with:

```powershell
$env:DEMO_ADMIN_PASSWORD = 'Atelier@2026!'
python manage.py seed_demo
```

Open `http://127.0.0.1:8000/`. For a container or remote development preview, run `python manage.py runserver 0.0.0.0:8000`.

### Local demonstration staff account

- Studio: `/studio/`
- Username: **curator**
- Password: **Atelier@2026!**

This is deliberately a local demo account. **Change the password or replace the account before publishing.** The seed command only sets a password when creating a new account; it never resets an existing one. Alternatively run `python manage.py createsuperuser`.

## 2. MySQL setup

Install MySQL 8.x and the Python driver build prerequisites. On Debian/Ubuntu:

```bash
sudo apt-get install python3-dev default-libmysqlclient-dev build-essential pkg-config
pip install -r requirements.txt
```

Create a database and a dedicated user in MySQL (choose your own strong password):

```sql
CREATE DATABASE atelier CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'atelier'@'localhost' IDENTIFIED BY 'REPLACE_WITH_STRONG_PASSWORD';
GRANT ALL PRIVILEGES ON atelier.* TO 'atelier'@'localhost';
```

Export configuration in your shell; `.env.example` is a reference, not automatically loaded:

```bash
export DB_ENGINE=mysql
export DB_NAME=atelier
export DB_USER=atelier
export DB_PASSWORD='REPLACE_WITH_STRONG_PASSWORD'
export DB_HOST=127.0.0.1
export DB_PORT=3306
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```

Windows users can set the same values with `$env:DB_ENGINE = 'mysql'` etc. Changing the database engine does not copy SQLite records into MySQL. Seed a fresh MySQL database or plan a reviewed export/import. No copied PHPGurukul source or SQL dump is required.

## 3. Visitor journeys

### Discover art

Open Collection. Search by artwork title or artist; choose an art type and/or medium; sort by price; click Apply. Reset removes all filters. Open a work for details, provenance-style specifications, demo INR price, zoom and enquiry form.

### Enquire and read a response

Submit name, email and message on an artwork, or use Contact for a general enquiry. Keep the `AT-…` reference shown on confirmation. At `/track/`, enter both that reference and the original email. A curator reply is visible there after it is saved. Reference-only access is not allowed. When live email and the enquiry-reply switch are enabled, a branded reply is queued through Gmail. The enquiry receipt can also be emailed automatically, and the administrator receives a new-enquiry alert. Inbox delivery is not guaranteed; check the Email log for Gmail acceptance or errors.

Sample answered enquiry: `AT-DEMO000002` and `dev@example.com`.

### Reserve a visit

Choose an exhibition, a valid date within its run and 1–8 guests. Past dates and Mondays are rejected. This records a free reservation and returns a confirmation reference. A branded visit confirmation and a one-day-before reminder are queued when enabled. There is no payment, ticket PDF, timed-slot inventory, or visitor cancellation workflow. Dates use Asia/Kolkata. Seed exhibition dates are fixed demo content; update them in Studio as time passes.

### Newsletter

The form saves a unique email address and returns visible confirmation. Repeated subscriptions do not duplicate the record. No marketing campaigns are sent; the Gmail integration is for transactional service emails only.

## 4. Curator journeys

Sign in at `/studio/login/`. Access requires an active staff account. A dashboard summarizes artists, artworks, unanswered/answered enquiries, art types and bookings.

- **Artworks:** add/edit title, artist, type, medium, year, dimensions, price, image path/HTTPS URL, description, availability and homepage feature status. The homepage displays the first three featured works. Images are referenced by path or URL; there is no upload service.
- **Artists:** name, discipline, location, biography and portrait path/URL.
- **Exhibitions:** dates, subtitle, description, location, image and multi-select artwork relationships. Use Ctrl/Cmd to select multiple works. Exhibition status is calculated from the dates.
- **Art types / Mediums:** create/edit/delete classifications. Linked records are protected against deletion; reassign dependent artworks first.
- **Enquiries:** search by reference, filter by answered/unanswered, open a record and save a reply. A non-empty reply marks it Answered and queues a customer email if enabled. Replies remain editable; unchanged text is not emailed twice. Leaving a reply blank marks it unanswered.
- **Visits:** inspect reservation references, visitor email, exhibition, date and group size; delete a record after confirmation if needed.
- **Site pages:** edit the existing `about` and `contact` keys. About title/body and contact location text are used on public pages. Other layout content, opening hours, branding and footer are template-controlled.
- **Subscribers:** inspect stored newsletter addresses and remove entries with confirmation.
- **Email settings (superusers only):** the single Gmail address that sends mail plus a masked, encrypted app password. That is the whole screen: visitor and customer notifications are always on and new activity is copied to the same Gmail inbox. Public contact and social links have been removed from the site.
- **Email log:** inspect queued/sent/failed/not-sent events, filter/search them, and safely retry eligible failures. Sent means Gmail accepted the message—not inbox delivery.
- **Profile / Password:** update staff name/email or change the password while retaining the session. Sign-out is a CSRF-protected POST.
- **Recovery:** no email-based password reset is configured. An operator can run `python manage.py changepassword curator`. Standard Django user management is at `/system-admin/` for superusers; it is a secondary maintenance interface, not part of the themed studio.

## 5. Project map

```text
atelier/
  manage.py
  config/                 settings, URLs and WSGI entry point
  gallery/
    models.py             12 relational domain models
    forms.py              enquiry and visit validation
    views.py              public pages and staff-only studio
    tests.py              34 automated test cases
    migrations/           reproducible schema
    management/commands/seed_demo.py
  templates/              public and curator Django templates
  static/
    style.css             design system and responsive layouts
    app.js                motion, menu, progress and image zoom
    img/                  bundled demo photographs
    fonts/                bundled fonts and OFL license files
  docs/
    ATELIER-Guide.html    self-contained themed illustrated guide
    ATELIER-Guide.pdf     printable illustrated guide
    screenshots/          all 99 original JPEG captures
    screenshots.json     route/title/group manifest
    browser-checks.json  captured browser test summary
  scripts/
    capture_screenshots.py
    build_docs.py
```

## 6. Data model

Artist 1→N Artwork; ArtType 1→N Artwork; Medium 1→N Artwork; Exhibition N↔N Artwork; Artwork 1→N Enquiry (optional relationship); Exhibition 1→N Booking. SitePage and Subscription are independent. SiteSettings is a singleton holding only the Gmail sender address and encrypted app password. EmailNotification is the durable transactional outbox with optional links to an Enquiry or Booking, immutable send payloads, status, attempt timestamps, and a provider ID. All records use Django primary keys. Enquiry and booking references are unique random public identifiers. Artist/type/medium deletion is protected when referenced. Enquiry artwork links become null if an artwork is deleted; historical enquiry content is retained. Bookings protect exhibitions from deletion.

## 7. Theme and motion

| Token | Value | Purpose |
|---|---|---|
| Navy | `#142448` | Opening canvas, chrome, studio sidebar |
| Deep navy | `#101e3e` | Footer and login |
| Vermilion | `#ef3640` | CTAs, type accents, thread, progress |
| Warm paper | `#f2f0e7` | Gallery content and forms |
| Ink | `#1d2a42` | Content typography |
| Display | Limelight | Editorial statements and wordmark |
| Body | DM Sans | Controls and reading |
| Metadata | IBM Plex Mono | Captions, figures and labels |

Threadfall-inspired treatment is implemented as an original gallery layout. It does not reproduce the reference's 697-frame scroll film, video, esports content, source code or branded artwork. This build uses CSS torn edges, a floral still, parallax, on-scroll reveals, rotating marks, a stitched SVG thread, a marquee, and hover motion. All stop with the Motion toggle or OS reduced-motion preference. Main layout breakpoints are 1100px, 800px and 420px. Source assets are local, so the site does not need a CDN.

## 8. Tests and screenshots

```bash
python manage.py check
python manage.py test gallery
# Optional tooling to regenerate screenshots and documentation:
pip install -r requirements-dev.txt
playwright install chromium
# In one terminal: python manage.py runserver
# In another, using the seeded demo account:
python scripts/capture_screenshots.py
python scripts/build_docs.py
```

Verified: **36 Django tests passed**, covering public routes, collection search/sort, enquiry privacy, booking validation, staff gating, classification CRUD, protected deletion, replies, profile/password pages, subscription deduplication and CSRF rejection. Real Chromium checks cover forms, booking/enquiry confirmations, staff login, all delivered studio lists/forms, category CRUD, zoom, newsletter and mobile navigation. Captures: **99** at desktop 1440×1000 and mobile 390×844. No horizontal overflow or JavaScript page errors were detected on captured routes. These are development checks, not a security audit or cross-browser certification. The additional email tests mock Gmail SMTP: app-password encryption/masking, permissions, safe URLs, queuing, admin alerts, duplicate prevention, reminder timing, disabled sending, retries, authentication errors and explicit test sends were verified. No real Gmail app password was supplied and no live email was sent. MySQL, live Gmail SMTP, external hosting and payment processing were not tested.

Screenshot generation refuses to run when a Gmail app password is configured or live sending is enabled. It performs browser actions and adds demo enquiries/bookings/subscriptions. Five email-template previews are rendered locally without sending. Use a disposable demo database. The script uses the known local demo credentials and fixed sample exhibition dates; adjust for your environment.

## 9. Production checklist

This delivery is a working development/demo system, not a production deployment.

1. Rotate the secret key and demo credentials. Set `DJANGO_DEBUG=0`, exact `DJANGO_ALLOWED_HOSTS`, and `SITE_ORIGIN=https://your-domain`. Remove development wildcard hosts/origins when deploying outside this preview.
2. Terminate HTTPS at a reverse proxy, configure trusted proxy headers deliberately, and enforce TLS/security headers. Secure cookies are enabled when DEBUG is off. Add rate limits/CAPTCHA for public forms and staff login as appropriate.
3. Run `python manage.py check --deploy` and address the environment-specific warnings. Run migrations against backed-up MySQL, verify charset and least-privilege credentials, and set up database backups and monitoring.
4. Use a WSGI/ASGI application server (for example Gunicorn on Linux) instead of runserver. Install/configure it separately. Run `collectstatic` and serve `staticfiles/` via Nginx, your host or a configured static middleware. The included Django dev server does not serve static assets with DEBUG off.
5. Replace fictional identities, image metadata, prices, contact details and dates with authorized real content. Add a real privacy notice, consent and retention policy before collecting personal data.
6. Configure a Gmail account with 2-Step Verification and an app password for transactional emails. Password recovery is still operator-only; a separate recovery email flow has not been added. Add time-slot capacity, visitor cancellation, file uploads and payment handling only if required; these are not currently implemented. Keep the notification worker supervised (or run the single-pass command with a scheduler).
7. Retest forms with CSRF at the real HTTPS origin, accessibility and desired browsers. This app uses no public user registration; staff accounts must be provisioned by an operator.

## 10. References and asset notes

Functional inspiration: https://phpgurukul.com/art-exhibition-management-system-using-python-django-and-mysql/

Visual inspiration: https://www.draftly.space/preset-sites/threadfall

Images were downloaded from Unsplash for this local demonstration. Artist names, biographies, artwork titles, prices and business details are fictional curation and do not identify the actual creators or people in the photographs. Do not use the sample attribution commercially. Source image URLs are listed in `docs/ASSETS.md`; review image usage rights and replace them with properly attributed gallery assets before publication. Fonts DM Sans, IBM Plex Mono and Limelight are bundled with their SIL Open Font License files. This is an original implementation; no paid source package was downloaded or reused.


## 11. Connect your Gmail account

### Configure safely in the curator studio

1. Before adding real credentials, change the demo admin password, set a strong `DJANGO_SECRET_KEY`, and set a stable private `EMAIL_CREDENTIAL_SECRET` on both the web server and worker. Use a trusted HTTPS deployment. These secrets are environment variables, not fields to paste in chat. The local fallback encryption key is derived from `DJANGO_SECRET_KEY`; do not use the shipped demo secret in production.
2. Sign in as a superuser and open **Email settings** (`/studio/settings/`). Normal staff can inspect the email log but cannot read or change credential settings.
3. In your Google Account, turn on 2-Step Verification, then create an **App password** (Security → App passwords).
4. On the settings screen, enter the full **Gmail address** and the 16-character **app password**. The From address must be the same Gmail account that owns the app password. There are no other email fields and no public contact or social fields.
5. Save. Sending is active as soon as a Gmail address and app password are stored. The password is encrypted, write-only and never rendered: a blank input preserves it; the separate removal checkbox deletes the stored password. Optional server `GMAIL_ADDRESS` and `GMAIL_APP_PASSWORD` values are not used while a database password exists.
6. Enter a test recipient and click **Send test email**. This is an explicit send request. A worker processes it; the log reports Gmail acceptance or a safe error. Saving settings alone never sends a test.
7. Review existing demo bookings before starting the worker. Tomorrow's visits are eligible for a reminder; events marked **Not sent** before the connection existed are not replayed.

### Visitor, customer, and administrator emails

- **Enquiry received (visitor):** after a valid artwork enquiry or contact message.
- **Curator reply (customer):** after a new non-blank reply is saved in the themed studio. Unchanged or previously emailed identical reply text is deduplicated.
- **Visit confirmation (visitor):** after a successful free reservation.
- **Visit reminder (visitor):** one local calendar day before a reserved visit, at or after the configured hour. This is not exactly 24 hours before arrival; visits do not have timed slots.
- **Admin alert (administrator):** after every new enquiry or reservation, sent to the connected Gmail address with the visitor’s name, email and details.

All five share the navy/red/cream design and have HTML plus plain-text versions. Enquiry reference, artwork/exhibition, visit details and the curator response are included as appropriate. Tracking links open the normal form and do not place private enquiry data in the URL. Set `SITE_ORIGIN` to your public URL so the buttons link back to the site.

Notifications are emitted through the themed public/studio workflows. The secondary stock `/system-admin/` remains a maintenance interface: direct record/database edits there do not generate these workflow notifications.

### Keep the worker running

`python manage.py runserver` starts an in-process mail worker automatically. It checks the outbox every 30 seconds for retries and tomorrow’s visit reminders, so no second terminal is needed locally. New booking confirmations and enquiry receipts do not wait for that poll: they are dispatched immediately after the database commit, in a short-lived background thread, so the visitor is never kept waiting on Gmail.

Set `ATELIER_MAIL_WORKER=0` to keep the web process out of the outbox entirely, or `ATELIER_MAIL_WORKER=1` to enable the worker in a process that is not `runserver` (for example gunicorn). A deployment that runs neither needs the standalone worker:

```bash
# Run alongside the web server; use the same database and encryption environment.
python manage.py process_notifications --watch --interval 30

# Or run this once per minute using cron/your hosting scheduler:
python manage.py process_notifications

# Inspect counts without changing records or sending:
python manage.py process_notifications --dry-run
```

The in-process worker is a dev convenience, not permanent production hosting. On your deployed server, use a process supervisor or scheduler. An example systemd unit is included at `deploy/atelier-mail.service`; edit paths, user and environment file before installing it. A sleeping/offline server cannot send a reminder. If the worker resumes after the reminder date, missed reminders are skipped, not sent late.

### Safety and delivery semantics

- Every event is written to the database outbox first. Booking confirmations and enquiry receipts then send immediately after that commit, in a background thread; a Gmail outage or slow handshake neither blocks the visitor’s redirect nor invalidates a saved booking, and the row simply stays queued for a retry.
- Sending is active whenever a Gmail address and app password are saved; there are no per-type or global switches. Rows created before a connection existed stay **Not sent**, not a backlog to send later.
- Atomic worker claims plus persistent dedupe keys prevent ordinary duplicate sends. Each event keeps a stable Message-ID across retries. Transient errors retry with backoff, up to five attempts; automatic/manual retries are bounded to a 23-hour safety window. Expired attempts need review in the Gmail sent folder before any new send is requested.
- Invalid app passwords and sender errors appear as safe log messages, not raw Gmail responses. No credential is included in the outgoing message, frontend markup, or email log.
- Payloads are frozen at creation, including the sender address. Editing sender settings affects new messages, not already queued requests. Verify the original sender account before retrying an old sender failure.
- Rescheduled, deleted or past bookings do not receive stale queued reminders. There is no visitor reschedule UI; changes are maintenance operations.
- **Sent is not delivered.** Inbox delivery, spam placement, bounce reporting and provider webhook integration are not implemented. Check the Gmail sent folder for Gmail’s side of the conversation.
- Retain the encryption secret safely. Changing or losing it makes the stored password unreadable; re-enter the Gmail app password after an intentional rotation. Restrict database/backups because notification payloads contain customer data.

Gmail references: https://support.google.com/accounts/answer/185833 and https://support.google.com/mail/answer/7126229.

No Gmail app password is committed to the repository, so a fresh checkout stays inactive until one is saved in **Email settings**.
