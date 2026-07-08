# Django Auth POC

Proof of concept for a Django-based authentication and authorization backend for a future multilingual website.

The purpose of this project is to test whether Django can provide a clear, maintainable authentication and authorization layer for a website whose content may ultimately be managed through a headless CMS such as Strapi.

The proof of concept focuses on:

* Django user authentication
* Superuser-controlled editor management
* Locale-scoped editor permissions
* REST-style API endpoints for frontend integration
* Swagger/OpenAPI documentation for API testing and inspection

## Project status

This is an architectural proof of concept, not a production application.

It currently demonstrates:

* A public homepage
* Login/logout using Django’s built-in authentication system
* A protected site admin page
* Two user roles:

  * Django superusers
  * Content editors
* Content editors assigned to one or more locales
* REST-style API endpoints for current user information and editor management
* Swagger UI API documentation

## Intended architecture

The wider website may eventually use a headless CMS, probably Strapi, for website content.

This POC explores a possible architecture in which Django is responsible for authentication and authorization, while a separate CMS is responsible for content storage and editorial workflows.

Possible future architecture:

```text
Frontend
   |
   | session-authenticated API calls
   v
Django auth / authorization backend
   |
   | controlled server-side CMS access
   v
Headless CMS, e.g. Strapi
```

The central question this POC helps answer is:

> Does Django add useful clarity and control for role-based, locale-dependent permissions, or can the CMS handle the same requirements cleanly by itself?

## User model

The project currently distinguishes between three practical user states:

### Anonymous visitors

Anonymous visitors can:

* View the homepage

Anonymous visitors cannot:

* Log in as registered users
* See the site admin menu item
* Access the site admin page
* Access protected editor-management API endpoints

### Superusers

Superusers are ordinary Django superusers created with:

```bash
python manage.py createsuperuser
```

Superusers can:

* Access Django admin
* Access the protected site admin page
* See the superuser section on the site admin page
* View all editor profiles grouped by locale
* Create content editors through the API
* Delete content editors through the API

### Content editors

Content editors are Django users with an associated `EditorProfile`.

Each editor profile is assigned to one or more locales.

Content editors can:

* Log in
* See the site admin menu item
* Access the protected site admin page
* See their assigned locales

Content editors cannot:

* Access Django admin, unless separately granted staff status
* See the superuser-only section of the site admin page
* Create or delete other editors
* Access the superuser-only editor-management API endpoints

## Locale model

The POC currently uses three locales:

```text
de
en
es
```

The local display names used in the current test data are:

```text
de — Deutsch (international)
en — English (international)
es — Español (internacional)
```

Editors may be assigned to one or more locales. For example:

```text
editor_de  -> de
editor_eu  -> de, es
```

## Django apps

### `auth_poc`

Main Django project package.

Contains:

* Project settings
* Root URL configuration
* ASGI/WSGI entry points

### `editor_accounts`

Core proof-of-concept app.

Contains:

* `Locale`
* `EditorProfile`
* Homepage view
* Site admin page view
* Auth/current-user API endpoint
* Editor-management API endpoints
* Django admin registrations

## Data models

### `Locale`

Represents a content locale.

Fields:

```text
code
name
```

Example records:

```text
de — Deutsch (international)
en — English (international)
es — Español (internacional)
```

### `EditorProfile`

Connects a Django user to one or more locales.

Fields:

```text
user
locales
created_at
```

Relationship summary:

```text
One Django user may have one, but no more than one editor profile.
One editor profile may have several locales.
One locale may have several editor profiles.
```

## Pages

### Homepage

URL:

```text
/
```

The homepage is public.

It shows:

* Project title
* Basic POC description
* Login/logout state
* Site admin link for authorized users only

Suggested screenshot:

```text
docs/screenshots/homepage-logged-out.png
docs/screenshots/homepage-superuser.png
docs/screenshots/homepage-editor.png
```

Recommended captures:

1. Homepage while logged out, showing no “Site admin” link.
2. Homepage as `admin1` or `admin2`, showing the “Site admin” link.
3. Homepage as an editor user, also showing the “Site admin” link.

### Login page

URL:

```text
/accounts/login/
```

Uses Django’s built-in authentication views and a local template.

Suggested screenshot:

```text
docs/screenshots/login-page.png
```

### Site admin page

URL:

```text
/site-admin/
```

The site admin page is visible only to superusers and content editors.

For superusers, it shows:

* Superuser section
* Editors grouped by locale
* All editor profiles
* Editor section

For editors, it shows:

* Editor section
* Current user’s permitted locales

Suggested screenshots:

```text
docs/screenshots/site-admin-superuser.png
docs/screenshots/site-admin-editor.png
```

Recommended captures:

1. Site admin page as `admin1`, showing the superuser section and locale-grouped editor list.
2. Site admin page as a content editor, showing assigned locales but not the superuser section.

## Django admin

Django admin is used for initial setup and manual inspection.

URL:

```text
/admin/
```

Useful admin sections:

* Users
* Locales
* Editor profiles

Suggested screenshots:

```text
docs/screenshots/django-admin-editor-accounts.png
docs/screenshots/django-admin-locales.png
docs/screenshots/django-admin-editor-profile.png
```

Recommended captures:

1. Django admin index showing the `Editor accounts` section.
2. Locale list showing `de`, `en`, and `es`.
3. Editor profile detail page showing a user assigned to one or more locales.

Avoid screenshots containing real passwords, secrets, private emails, or sensitive user data.

## API endpoints

The API is designed to be consumed by a non-Django frontend.

### Current user

```text
GET /api/auth/current-user/
```

Returns information about the current browser session.

Logged-out example:

```json
{
  "is_authenticated": false,
  "username": null,
  "is_superuser": false,
  "is_editor": false,
  "locales": []
}
```

Superuser example:

```json
{
  "is_authenticated": true,
  "username": "admin1",
  "email": "",
  "is_superuser": true,
  "is_editor": false,
  "locales": []
}
```

Editor example:

```json
{
  "is_authenticated": true,
  "username": "editor_de",
  "email": "",
  "is_superuser": false,
  "is_editor": true,
  "locales": [
    {
      "code": "de",
      "name": "Deutsch (international)"
    }
  ]
}
```

### List editors

```text
GET /api/editors/
```

Superuser-only.

Returns editor profiles grouped by locale.

Example response:

```json
{
  "locales": [
    {
      "code": "de",
      "name": "Deutsch (international)",
      "editors": [
        {
          "profile_id": 1,
          "user_id": 3,
          "username": "editor_de",
          "email": ""
        }
      ]
    },
    {
      "code": "en",
      "name": "English (international)",
      "editors": []
    },
    {
      "code": "es",
      "name": "Español (internacional)",
      "editors": []
    }
  ]
}
```

### Create editor

```text
POST /api/editors/
```

Superuser-only.

Request body:

```json
{
  "username": "editor_eu",
  "email": "",
  "password": "test-password-change-me",
  "locales": ["de", "es"]
}
```

Example response:

```json
{
  "profile_id": 5,
  "user_id": 7,
  "username": "editor_eu",
  "email": "",
  "locales": [
    {
      "code": "de",
      "name": "Deutsch (international)"
    },
    {
      "code": "es",
      "name": "Español (internacional)"
    }
  ]
}
```

### Delete editor

```text
DELETE /api/editors/<profile_id>/
```

Superuser-only.

Example response:

```json
{
  "deleted": true,
  "username": "editor_eu"
}
```

For this POC, deleting an editor profile also deletes the underlying Django user. In a production system, deactivation may be safer than deletion.

## Swagger / OpenAPI documentation

Swagger UI is available at:

```text
/api/docs/
```

The OpenAPI schema is available at:

```text
/api/schema/
```

Swagger can be used to inspect and test the API endpoints interactively.

Suggested screenshots:

```text
docs/screenshots/swagger-overview.png
docs/screenshots/swagger-current-user.png
docs/screenshots/swagger-create-editor.png
docs/screenshots/swagger-delete-editor.png
```

Recommended captures:

1. Swagger UI overview showing the available API endpoints.
2. `GET /api/auth/current-user/` expanded.
3. `POST /api/editors/` expanded with the request body example.
4. Successful `POST /api/editors/` response.
5. `DELETE /api/editors/{profile_id}/` expanded.

When testing protected endpoints in Swagger, first log in through the normal Django login page in the same browser session:

```text
/accounts/login/
```

Then open:

```text
/api/docs/
```

The Swagger UI will use the same session cookies.

## Local setup
## Local setup

The project can be run from the command line or from an IDE. The example below uses VS Code, but the same process applies to other IDEs: open the folder containing `manage.py`, select the project virtual environment, install dependencies, run migrations, create superusers, and start the Django development server.

### 1. Clone the repository

```bash
git clone https://github.com/ReduceCO2Now-com/Django-Auth-POC.git
cd Django-Auth-POC
```

If you are working with an existing local checkout, open that folder instead.

The folder you use should contain:

```text
manage.py
requirements.txt
auth_poc/
editor_accounts/
templates/
```

All Django management commands such as `runserver`, `migrate`, and `createsuperuser` should be run from this folder.

### 2. Open the project in VS Code

Open VS Code.

Choose:

```text
File → Open Folder
```

Then select the repository folder.

For example:

```text
C:\coding\reduceco2now_django_auth_poc
```

or wherever the repository has been cloned locally.

### 3. Open the integrated terminal

In VS Code, open:

```text
Terminal → New Terminal
```

Check that the terminal is in the same folder as `manage.py`:

```powershell
dir
```

You should see something like:

```text
manage.py
requirements.txt
auth_poc
editor_accounts
templates
```

If `manage.py` is not visible, change into the correct folder before continuing.

### 4. Create a virtual environment

In the VS Code terminal:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

The terminal prompt should now begin with:

```text
(.venv)
```

### 5. Select the Python interpreter in VS Code

Open the Command Palette:

```text
Ctrl + Shift + P
```

Search for:

```text
Python: Select Interpreter
```

Choose the interpreter inside the project virtual environment:

```text
.venv\Scripts\python.exe
```

This helps VS Code use the correct Python environment for imports, linting, terminal commands, and debugging.

### 6. Install dependencies

With the virtual environment active:

```powershell
pip install -r requirements.txt
```

### 7. Apply migrations

Run:

```powershell
python manage.py migrate
```

This creates the local development database.

The local SQLite database file is ignored by Git.

### 8. Create superusers

Create at least two Django superusers:

```powershell
python manage.py createsuperuser
python manage.py createsuperuser
```

The original POC test users were named:

```text
admin1
admin2
```

Any suitable local usernames can be used.

### 9. Start the development server

Run:

```powershell
python manage.py runserver
```

Then open:

```text
http://127.0.0.1:8000/
```

The following URLs should now be available:

```text
Homepage:
http://127.0.0.1:8000/

Login:
http://127.0.0.1:8000/accounts/login/

Django admin:
http://127.0.0.1:8000/admin/

Site admin page:
http://127.0.0.1:8000/site-admin/

Swagger UI:
http://127.0.0.1:8000/api/docs/

OpenAPI schema:
http://127.0.0.1:8000/api/schema/
```

### 10. Create initial locale records

Log in to Django admin:

```text
http://127.0.0.1:8000/admin/
```

Then create the initial locale records under:

```text
Editor accounts → Locales
```

Suggested records:

```text
de — Deutsch (international)
en — English (international)
es — Español (internacional)
```

### 11. Create editor users for testing

Editor users can be created either through Swagger UI or manually through Django admin.

#### Option A: Create an editor through Swagger UI

First log in as a superuser in the same browser session:

```text
http://127.0.0.1:8000/accounts/login/
```

Then open:

```text
http://127.0.0.1:8000/api/docs/
```

Expand:

```text
POST /api/editors/
```

Use a request body such as:

```json
{
  "username": "editor_eu",
  "email": "",
  "password": "test-password-change-me",
  "locales": ["de", "es"]
}
```

Execute the request.

A successful response should create a Django user, create an associated `EditorProfile`, and assign the requested locales.

#### Option B: Create an editor manually through Django admin

In Django admin, create:

```text
1. A Django user
2. An EditorProfile for that user
3. One or more locale assignments on the EditorProfile
```

The editor user does not need Django staff status unless you specifically want that user to access Django’s built-in admin interface.

### 12. Test the role behaviour

Logged-out users should be able to see the homepage, but should not see the site admin menu item.

Superusers should be able to:

```text
- See the site admin menu item
- Access /site-admin/
- See the superuser section
- See editors grouped by locale
- Use the protected editor-management API endpoints
```

Content editors should be able to:

```text
- See the site admin menu item
- Access /site-admin/
- See their assigned locales
```

Content editors should not be able to:

```text
- See the superuser section
- Create or delete other editors
- Access the superuser-only editor-management API endpoints
```

### 13. Stop the development server

To stop the Django development server, return to the terminal and press:

```text
Ctrl + C
```

### Common local setup notes

If `python manage.py runserver` fails with an error saying that `manage.py` cannot be found, the terminal is in the wrong folder. Change into the folder containing `manage.py`.

If imports are underlined in VS Code even though the app runs, check that VS Code is using the interpreter from:

```text
.venv\Scripts\python.exe
```

If login or Swagger POST requests fail with CSRF errors, refresh the login page, log in again, and retry from the same browser session. Django may rotate CSRF tokens after login/logout.

If Swagger protected endpoints return a permission error, confirm that you are logged in as a Django superuser in the same browser session before using Swagger UI.

## Current limitations

This is not production-ready.

Known limitations:

* Uses the default Django user model.
* No custom password reset or invitation flow for editors.
* No email confirmation flow.
* No audit log for editor creation/deletion.
* No production security settings.
* Local SQLite database is ignored by Git.
* Locale seed data is currently manual.
* The site admin UI is deliberately primitive.
* Editor creation/deletion currently exists mainly through API endpoints.
* Deleting an editor deletes the associated Django user.
* No integration with Strapi or another CMS has been implemented yet.

## Possible next steps

Useful follow-up work could include:

* Add a management command or fixture to seed the three default locales.
* Add tests for permission boundaries.
* Add frontend forms for creating and deleting editors.
* Add a safer “deactivate editor” flow instead of hard deletion.
* Add audit logging for superuser actions.
* Add CMS-facing permission examples.
* Compare this Django permission model with equivalent Strapi role/locale features.
* Add deployment settings for Heroku/Render.
* Add PostgreSQL configuration for production-style deployment.
* Add environment-variable handling.
* Expand Swagger documentation with explicit serializers.

## Architectural question for review

This POC should help answer:

> Is a separate Django authentication and authorization layer useful for the future website, especially given locale-dependent editorial permissions, or should the CMS handle these responsibilities directly?

The project should be evaluated not as a finished application, but as a working demonstration of one possible authorization boundary.
