# Video Game Store (Django)

A small, ready-to-customize Django template for an online video game shop.
Browse games, filter by platform and condition (new/used), search by title,
and view a detail page with discounts. Manage everything from the Django admin.

All demo content (titles, covers, banners) is invented or generated, so the
project contains no copyrighted material.

## Features

- Game catalog with price, original price (automatic discount %), stock, condition and cover image
- Platforms managed from the admin (add your own, no code changes)
- Filters (platform, condition) and title search that combine with each other
- Pagination (12 games per page) that keeps the active filters
- Hero carousel, game detail page and custom 404 page
- Admin login throttling with django-axes (5 failed attempts lock the account/IP for 1 hour)
- Content Security Policy (django-csp): scripts only from this site, no inline scripts
- Public pages accept GET/HEAD only
- Settings read from environment variables, safe defaults (DEBUG off, no fallback secret key)

## Quick start

```bash
python -m venv venv
# Windows: venv\Scripts\activate    macOS/Linux: source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # set DJANGO_DEBUG=1 for local development
python manage.py migrate
python manage.py seed_demo  # optional: demo platforms, games and generated covers
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ for the store and http://127.0.0.1:8000/admin/ to manage it.

## Configuration

See `.env.example`. In production set `DJANGO_DEBUG=0`, a strong `DJANGO_SECRET_KEY`
and `DJANGO_ALLOWED_HOSTS`; HTTPS-related cookie and security settings are then enabled.
Uploaded images go to `media/`, which you must serve from your web server in production.
Run `python manage.py collectstatic` and serve `staticfiles/` too (or add WhiteNoise).
Behind a reverse proxy, configure django-axes' IP settings so lockouts use the real client IP.
`python manage.py check --deploy` should report no problems besides the optional HSTS preload.

## Security

The test suite includes attack-surface checks (XSS, SQL injection payloads, path traversal, CSRF,
admin access, security headers, HTTP methods). Run `pip-audit` regularly to check dependencies.

## Tests

```bash
python manage.py test
```

## Customizing

- Replace the banners in `store/static/store/images/` (`banner-1.jpg` ... `banner-3.jpg`)
- Edit templates in `store/templates/store/`
- Add platforms and games from the admin

## Known issues

- Pillow 13.0.0 has a security advisory (CVE-2026-137940) with no fixed version available at the
  moment. Pillow only processes images uploaded through the admin. Re-check with `pip-audit`
  before any real use and upgrade Pillow as soon as a fix is released.

## License

MIT, see `LICENSE`.
