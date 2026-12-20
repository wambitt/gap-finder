# Stack notes: Ruby on Rails, Laravel, and PHP apps

## Rails
- Strong params; authorization (Pundit/CanCanCan) on every controller action; `authenticate_user!` defaults
- Model validations AND DB constraints; migrations reversible; indexes on foreign keys; counter caches; N+1 (`bullet`)
- Background jobs (Sidekiq/ActiveJob) with retries; mailer previews; credentials management
- Rack::Attack for throttling; CSP/secure headers; `config.force_ssl`; secret management
- RSpec/Minitest with factories; system tests; Brakeman and bundler-audit in CI

## Laravel / PHP
- Form Requests validation; policies/gates on routes; middleware groups; mass-assignment protection (`$fillable`)
- Queues, scheduler (cron entry), failed-jobs table; Horizon/monitoring
- `.env` handling, `APP_DEBUG=false` in production, `php artisan config:cache`
- Eloquent N+1 (`with()`), migrations and seeders, API resources, rate limiters
- PHPUnit/Pest tests; static analysis (PHPStan/Larastan); Composer audit
- Plain PHP: prepared statements (PDO), output escaping, session security, password_hash, error display off in production
