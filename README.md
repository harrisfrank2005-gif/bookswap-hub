# BookSwap Hub — Academic Book & Study Resource Exchange (Django)

Project `book_exchange` · apps: `accounts` (signup/login/logout + avatar), `books` (listings, requests, catalog).

## Run locally
```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_books      # 14 demo books + users ananya/rahul/meera (password Books@12345)
python manage.py runserver
```
Open http://127.0.0.1:8000/ · Tests: `python manage.py test` · Admin: `python manage.py createsuperuser`

## Production (DEBUG=False)
Set these environment variables on the host (never commit them):
`DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, optional `DATABASE_URL`.
Build: `./build.sh` (installs, collectstatic, migrate) · Start: `gunicorn book_exchange.wsgi:application`

## Where each rubric item lives
- Validation: `books/validators.py` (ISBN-10/13 checksum), `books/forms.py`, `books/models.py`, `static/js/validation.js`
- Templates/status badges: `templates/base.html`, `templates/partials/`, `templates/books/`
- CRUD + owner checks: `books/views.py` (`can_edit`)
- Auth + avatar: `accounts/` (extension + 2 MB validators, old file deleted on replace)
- Pagination: `book_list` view + `templates/partials/pagination.html`
