# Stack notes: Python web and services (Django, Flask, FastAPI)

## Common
- Pinned dependencies (lock file/uv/poetry), Python version declared; virtualenv/Docker instructions
- Settings per environment; `DEBUG=False` in production; secret key from env; allowed hosts set
- Type hints + mypy/pyright; ruff/black/flake8 configured; pytest with fixtures; coverage
- Migrations (Alembic/Django) committed; DB constraints, indexes, `select_related`/`prefetch_related` for N+1
- Logging configured (not print); structured/JSON for production; Sentry-style error tracking
- Background tasks via Celery/RQ/Arq with retries; scheduled jobs; timeouts on `requests`/`httpx` calls

## Django
- Auth/permissions on views (mixins/decorators), admin hardened, CSRF middleware on, security middleware settings (HSTS, secure cookies)
- Forms/serializers validate input; pagination in DRF; throttling classes; API schema (drf-spectacular)
- Static/media handling for production; custom 404/500 templates; i18n setup if needed

## Flask
- App factory, blueprints, config classes; Flask-Migrate; CSRF (Flask-WTF); login manager; CORS config; error handlers registered
- Rate limiting (Flask-Limiter); production WSGI server (gunicorn), not `app.run(debug=True)`

## FastAPI
- Pydantic models for request/response; dependency-injected auth; exception handlers; background tasks vs real queue
- OpenAPI metadata; CORS middleware; lifespan startup/shutdown; async DB driver consistency (don't block the loop)
