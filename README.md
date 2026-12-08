# MedCentral - Doctor & Specialist Booking System

MedCentral is a Django web application for finding healthcare specialists, viewing doctor profiles and booking appointments. Patients can browse and search doctors, save favourites, book appointments with built-in validation and leave reviews with star ratings. Doctors manage their own public listing. The project also exposes a REST API and sends booking confirmation emails in the background with Celery.

Developed as an individual project for the Django Advanced course at SoftUni. It extends the earlier Django Basics project, whose early commits are part of this repository's history.

- **Live site:** http://16.192.27.183 (served over plain HTTP; see [Deployment](#deployment))
- **Repository:** https://github.com/rcokov99/django-basics-project

## Table of contents

1. [Features](#features)
2. [Tech stack](#tech-stack)
3. [Project structure](#project-structure)
4. [Data model](#data-model)
5. [Roles and permissions](#roles-and-permissions)
6. [Pages](#pages)
7. [Validation highlights](#validation-highlights)
8. [Local setup](#local-setup)
9. [Environment variables](#environment-variables)
10. [REST API](#rest-api)
11. [Asynchronous tasks](#asynchronous-tasks)
12. [Security](#security)
13. [Tests](#tests)
14. [Deployment](#deployment)
15. [Demo accounts](#demo-accounts)
16. [Design decisions](#design-decisions)
17. [Future improvements](#future-improvements)

## Features

- **Accounts:** registration, login and logout with a custom user model (`AppUser`). Users get a profile page with an optional picture (maximum 2 MB) showing upcoming appointments and reviews for their role.
- **Doctor directory:** search by name or specialty, filter by department, sort by name, experience or rating, with pagination.
- **Doctor profiles:** biography, department, specialty, years of experience, offered services, average rating and patient reviews.
- **Doctor listings:** a doctor creates, edits and deletes their own listing.
- **Appointments:** patients book, edit and cancel appointments. Booking validates future dates, working hours (08:00 to 17:00), the services a doctor offers and overlapping appointments. The service dropdown narrows to the selected doctor's services with JavaScript and the REST API.
- **Reviews and ratings:** patients leave one 1 to 5 star review per doctor.
- **Favourites:** any user with a listing or a patient account can favourite doctors. A favourites page and a badge on doctor cards show them.
- **Departments and services:** anyone can browse them with paginated lists. Only the administrator can create them, on the site or in the Django admin.
- **Custom 403, 404 and 500 pages** and a reusable Bootstrap layout with a footer on every page.
- **REST API** built with Django REST Framework.
- **Background email** confirmation for every booking, using Celery and Redis, with the result stored in the database.

## Tech stack

| Area | Technology |
| --- | --- |
| Language | Python 3.12 or newer (developed with 3.14, deployed on 3.12) |
| Framework | Django 6.1 |
| API | Django REST Framework 3.18 |
| Database | PostgreSQL (production), SQLite (local default) |
| Async tasks | Celery with Redis |
| Configuration | python-decouple (`.env` file) |
| Images | Pillow |
| Production server | Gunicorn behind Nginx on AWS EC2 (Ubuntu 24.04) |
| Front end | Django templates, Bootstrap 5, custom CSS, vanilla JavaScript |

## Project structure

| App | Responsibility |
| --- | --- |
| `accounts` | Custom user model, registration, profile, groups and permissions |
| `specialists` | Doctors, departments, services, favourites, the `doctor_card` inclusion tag and the `stars` filter |
| `appointments` | Appointments, booking validation, notification log, Celery task |
| `reviews` | Doctor reviews |
| `common` | Home page, shared mixins, error pages |
| `api` | REST API serializers, permissions and views |

Templates live in the root `templates/` folder (`base.html`, `partials/`, and one subfolder per app). Static files are in `static/` (CSS and the JavaScript for the appointment form).

## Data model

| Model | App | Key fields and relations |
| --- | --- | --- |
| `AppUser` | accounts | Extends Django's user: `phone_number`, `date_of_birth`, `profile_picture`; **many-to-many** `favorite_doctors` to `Doctor` |
| `Department` | specialists | `name` (unique), `description` |
| `Service` | specialists | `name` (unique), `description`, `price`, `duration_minutes` |
| `Doctor` | specialists | `full_name`, `specialty`, `bio`, `years_of_experience`; **one-to-one** to `AppUser`; **many-to-one** to `Department`; **many-to-many** to `Service` |
| `Appointment` | appointments | `appointment_date_time`; many-to-one to patient (`AppUser`), `Doctor` and `Service`; unique doctor and time constraint |
| `Review` | reviews | `rating` (1 to 5), `comment`, `created_at`; many-to-one to author (`AppUser`) and `Doctor`; one review per author and doctor |
| `NotificationLog` | appointments | `sent_at`, `success`, `error`; many-to-one to `Appointment` |

| Relationship type | Where it appears |
| --- | --- |
| One-to-one | `Doctor.user` to `AppUser` |
| Many-to-one | `Doctor` to `Department`; `Appointment` to `Doctor`, `Service` and patient; `Review` to `Doctor` and author; `NotificationLog` to `Appointment` |
| Many-to-many | `Doctor` and `Service`; `AppUser` and `Doctor` (favourites) |

Departments group doctors into broad clinical areas, while a doctor's specialty describes a narrower focus within the department.

## Roles and permissions

Groups and their permissions are created automatically after `migrate` (a `post_migrate` handler in `accounts/signals.py`).

| Role | Can do |
| --- | --- |
| Anonymous visitor | Browse doctors, departments and services, read the public API |
| Patient (group `Patients`) | Book and view own appointments, write and edit own reviews, manage favourites |
| Doctor (group `Doctors`) | Create and edit their own listing, view appointments booked with them, favourite other doctors |
| Administrator (superuser) | Everything: manage all data in the Django admin, and create departments and services directly on the site |

Views use `LoginRequiredMixin`, `PermissionRequiredMixin` and a custom `OwnerRequiredMixin`, so users can only change their own data. The interface adapts to permissions: for example the review and booking buttons appear only for users who may use them, and logged-out visitors see a prompt to log in.

## Pages

Home, doctor list (search, filter, sort), doctor detail, create / edit / delete doctor listing, department list, add department (administrator only), service list, add service (administrator only), appointment list (with filters), book / edit / cancel appointment, leave / edit / delete a review, favourites list, register, login, profile, edit profile, and custom 403, 404 and 500 pages. Every page is reachable from the navigation bar or from buttons on the related pages.

Full CRUD is implemented for **doctor listings**, **appointments** and **reviews**, restricted to their owners.

## Validation highlights

- Department and service names are unique (case-insensitive) and cannot be only digits.
- Doctor names allow letters, spaces, dots, hyphens and apostrophes, and cannot include a "Dr." prefix.
- Appointments cannot be in the past, must fall between 08:00 and 17:00, cannot overlap another appointment for the same doctor, and must use a service the doctor offers.
- Reviews require a rating from 1 to 5 and a comment of at least 10 characters. Each patient can review a doctor once.
- Profile pictures larger than 2 MB are rejected. In the profile form the username is read-only.
- The overlap rule is implemented once, in `appointments/services.py`, and shared by the website form and the API serializer. Custom exceptions (`SlotUnavailableError`, `ReviewAlreadyExistsError`) translate database integrity errors into friendly form errors.

## Local setup

The project runs with default configuration after installing the dependencies and applying migrations. No `.env` file, database server or Redis is needed locally.

```bash
git clone https://github.com/rcokov99/django-basics-project.git
cd django-basics-project

python -m venv .venv
# Windows:  .venv\Scripts\activate
# Linux/macOS:  source .venv/bin/activate

pip install -r requirements.txt

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/. The database starts empty. Log in as the superuser and create departments and services (on the site or in the Django admin at `/admin/`). Then register users and create doctor listings.

Without a `.env` file the project uses SQLite, `DEBUG=True` and Celery eager mode, so booking confirmation emails are printed to the terminal. To customise the configuration, copy the sample file and edit it:

```bash
cp .env.example .env      # Windows: copy .env.example .env
```

To use PostgreSQL locally, create a database and a user, then fill in all the `DB_*` variables.

## Environment variables

All variables are read with `python-decouple`. The sample file is `.env.example`.

| Variable | Default | Meaning |
| --- | --- | --- |
| `SECRET_KEY` | development key | Django secret key. **Must be set to a random value in production.** Generate one with `python -c "import secrets; print(secrets.token_urlsafe(50))"` |
| `DEBUG` | `True` | Set to `False` in production |
| `ALLOWED_HOSTS` | `127.0.0.1,localhost` | Comma-separated host names or IP addresses |
| `CSRF_TRUSTED_ORIGINS` | empty | Comma-separated origins, for example `http://16.192.27.183` |
| `DB_NAME` | empty | Database name. **Leave empty to use SQLite.** |
| `DB_USER` | empty | PostgreSQL user |
| `DB_PASSWORD` | empty | PostgreSQL password |
| `DB_HOST` | `localhost` | PostgreSQL host |
| `DB_PORT` | `5432` | PostgreSQL port |
| `USE_HTTPS` | `False` | Set to `True` only when the site is served over HTTPS (secure cookies) |
| `EMAIL_BACKEND` | console backend | Email backend; the console backend prints emails to the terminal |
| `DEFAULT_FROM_EMAIL` | `MedCentral <no-reply@medcentral.local>` | Sender address of outgoing emails |
| `CELERY_BROKER_URL` | `redis://localhost:6379/0` | Celery broker |
| `CELERY_TASK_ALWAYS_EAGER` | `True` | Run tasks immediately without a broker. Set to `False` in production |
| `CELERY_TASK_EAGER_PROPAGATES` | `True` | Raise task exceptions in eager mode |

## REST API

Base path: `/api/`. Authentication: session or HTTP Basic. Lists are paginated.

| Method and path | Description | Access |
| --- | --- | --- |
| `GET /api/doctors/` | List doctors with department, services and average rating | Anyone |
| `GET /api/doctors/<id>/` | Doctor detail | Anyone |
| `GET /api/services/` | List services | Anyone |
| `GET, POST /api/appointments/` | List own appointments, or book a new one | Authenticated; booking needs the Patients permission |
| `GET, PUT, PATCH, DELETE /api/appointments/<id>/` | Appointment detail | Own patient (full access) or doctor (read only) |

The appointment serializer applies the same rules as the website form: no past dates, working hours only, the service must be offered by the doctor, and no overlapping appointments. Users only ever see appointments they take part in; the administrator sees all.

Examples:

```bash
# public
curl http://16.192.27.183/api/doctors/

# authenticated booking (replace the credentials and ids)
curl -u patient_username:password -X POST http://16.192.27.183/api/appointments/ \
  -H "Content-Type: application/json" \
  -d '{"doctor": 1, "service": 1, "appointment_date_time": "2027-01-08T10:20:00+02:00"}'
```

**Front-end integration:** the appointment form uses `static/js/appointment_form.js`. When a doctor is selected, the script requests `/api/doctors/<id>/` with `fetch` and rebuilds the service dropdown from the returned `services`, keeping the previous choice when the new doctor offers it. The server-side form validation still checks the chosen service, so the script is a convenience and not the only protection.

## Asynchronous tasks

When a booking is created, from the website or the API, a Celery task `send_appointment_confirmation` is scheduled after the database transaction commits. It sends a confirmation email to the patient and records the result in the `NotificationLog` model, visible in the Django admin. Failures, such as a patient without an email address, are logged and stored instead of breaking the booking.

- **Locally:** eager mode runs the task immediately in the same process. No Redis is required.
- **In production:** Redis is the broker and a separate Celery worker service processes tasks. Emails use the configured email backend; the demo server uses the console backend, so the sent email appears in the worker log (`sudo journalctl -u celery`).

## Security

- Custom user model with permission-based access control and an owner check for editing and deleting.
- CSRF protection on all forms; logout is a POST request.
- The secret key, database credentials and other settings come from environment variables; `.env` is never committed.
- `DEBUG=False` and explicit `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` in production; the `USE_HTTPS` switch enables secure session and CSRF cookies.
- DRF permission classes scope the API to the appropriate users, and querysets are limited to the requesting user's own appointments.
- Uploaded profile pictures are size-limited, and uploaded files are served from a separate media folder.
- Logging is configured for the console, so errors in production appear in the service logs.

## Tests

```bash
python manage.py test
```

The test suite covers registration and role groups, profile editing and the picture size limit, doctor ownership and search, favourites and the `doctor_card` tag, the custom 403 page, review rules and the custom exceptions, appointment validation including overlap detection, the confirmation task (success and missing email), and the API access rules.

## Deployment

The application runs on an AWS EC2 instance (Ubuntu 24.04, `eu-north-1`) with an Elastic IP.

| Component | Setup |
| --- | --- |
| Database | PostgreSQL 16 |
| Application server | Gunicorn as a systemd service on `127.0.0.1:8000` |
| Reverse proxy | Nginx serving `/static/` and `/media/` directly, proxying everything else to Gunicorn |
| Background tasks | Redis and a Celery worker as a systemd service |
| Configuration | Server-side `.env` (never committed) with `DEBUG=False` |

Setup summary on a fresh server:

1. Install packages: `python3-venv python3-pip git nginx postgresql postgresql-contrib libpq-dev redis-server`.
2. Create a PostgreSQL database and user.
3. Clone the repository, create a virtual environment and `pip install -r requirements.txt`.
4. Create `.env` from `.env.example` with production values.
5. Run `python manage.py migrate` and `python manage.py collectstatic --noinput`, then create a superuser.
6. Create systemd services for Gunicorn (`medcentral.wsgi:application`) and Celery (`celery -A medcentral worker`).
7. Configure Nginx with `client_max_body_size` and the static and media locations.
8. Open ports 22 (restricted to the administrator's IP) and 80 in the security group.

To deploy an update: `git pull`, `pip install -r requirements.txt`, `python manage.py migrate`, `python manage.py collectstatic --noinput`, then restart the `gunicorn` and `celery` services.

The site is currently served over HTTP only, because it uses an IP address without a domain name. Some browsers upgrade addresses to HTTPS automatically; use `http://` explicitly if the page does not load.

## Demo accounts

| Role | Username | Password |
| --- | --- | --- |
| Administrator | `Administrator` | `iamAdmin` |
| Patient | `Test` | `iamPatient` |
| Doctor | `TestDoctor` | `iamDoctor` |

These accounts exist only for demonstration.

## Design decisions

- **Doctors have read-only access to appointments.** They can see appointments booked with them but cannot edit or cancel them (see Future improvements).
- **Doctors can favourite other doctors** (colleague referrals), but never themselves.
- **One listing per doctor.** A doctor who already has a listing is redirected to edit it.
- **The administrator** is the superuser account. It manages data through the Django admin and is the only role that creates departments and services; doctors and patients cannot.
- **Shared validation.** The overlap rule and booking rules live in one place and are reused by the form and the API.
- **JavaScript is an enhancement.** The service dropdown narrowing relies on the public API, and the server-side validation does not depend on it.
- **Static and media files** are served by Nginx in production, with `STATIC_ROOT` separate from `STATICFILES_DIRS`.

## Future improvements

These are not implemented yet:

- Cancelling an appointment as a doctor, with a Celery-sent email notification to the patient.
- HTTPS with a domain name and a Let's Encrypt certificate.
