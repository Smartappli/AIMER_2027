# AIMER2027

[![CI status on main](https://github.com/Smartappli/AIMER_2027/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Smartappli/AIMER_2027/actions/workflows/ci.yml)

AIMER2027 is a multi-tenant Django portal for managing organizations, members and invitations. Camille can own Atelier Horizon and be a member of Studio Rivage with the same account. Each organization has a subdomain and a PostgreSQL schema. The portal interface is in French.

[Explore both dashboards](https://smartappli.github.io/AIMER_2027/en/) · [Guide en français](README.md) · [Contribute](CONTRIBUTING.md)

![Atelier Horizon’s dashboard with two members, a pending invitation and the owner’s form for adding a member](docs/images/tableau-de-bord.png)

| Role | What you can do |
| --- | --- |
| Central administrator | Create tenants, assign or transfer ownership, and manage domains and shared accounts. |
| Owner | Add an existing user, invite someone by email, resend or cancel an invitation, and remove a member. |
| Member | View the organization’s dashboard, domain, trial status and paid-through date. |

## Run locally

Install **uv** and use **Python 3.15** and **PostgreSQL**. CI runs on PostgreSQL 19. [Install uv](https://docs.astral.sh/uv/getting-started/installation/)

```sh
git clone https://github.com/Smartappli/AIMER_2027.git
cd AIMER_2027
uv sync --locked --python 3.15
```

Django connects to the `postgres` database as the `postgres` role on `127.0.0.1`. Set `PGPASSWORD` to your local instance’s password in the terminal where you run Django. Set `PGPORT` if you use a port other than `5432`.

<details>
<summary>Start a local PostgreSQL instance with Docker</summary>

With port `5432` available, run the following command and wait until `pg_isready` reports that the database is accepting connections.

```sh
docker run --name aimer2027-postgres -d -p 127.0.0.1:5432:5432 -e POSTGRES_PASSWORD=aimer-demo-local postgres:19
docker exec aimer2027-postgres pg_isready -h 127.0.0.1 -U postgres
```

In Bash or Zsh, run `export PGPASSWORD='aimer-demo-local'`. In PowerShell, run `$env:PGPASSWORD = 'aimer-demo-local'`. To restart this instance later, run `docker start aimer2027-postgres`.

</details>

On an empty database, create the shared schema, the public tenant and your administrator account. Use separate email addresses for the public tenant’s technical owner and the administrator you will sign in as.

```sh
uv run --locked python manage.py migrate_schemas --shared
uv run --locked python manage.py create_public_tenant --domain_url localhost --owner_email system@example.test
uv run --locked python manage.py createsuperuser --email admin@example.test
uv run --locked python manage.py runserver
```

## Create your first tenant

1. Sign in as `admin@example.test` with the password you just chose. Open **Website → Clients → Ajouter**. [Local administration](http://localhost:8000/admin/)
2. Enter **Atelier Horizon** and the subdomain `atelier-horizon`. Select an owner, or use **+** to create their account, and save.
3. Sign in on the tenant’s subdomain as its owner to manage members. In development the server prints invitation emails, including the acceptance link, to the console. [Atelier Horizon locally](http://atelier-horizon.localhost:8000/)

## How tenancy works

`django-tenants` selects a PostgreSQL schema from the request’s domain. `django-tenant-users` shares a user’s identity across organizations and keeps permissions in the tenant’s schema. `tenant-schemas-celery` carries the active schema into background tasks. [Tenant models](website/models.py) · [Celery configuration](AIMER2027/celery.py)

Run the same-account, two-tenant test or the full PostgreSQL suite using the contributor guide. [Test the two roles](CONTRIBUTING.md#test-the-two-roles)

CI requires **90% line coverage and 90% branch coverage**. Each run publishes the measurements and a downloadable report with per-file details. [Coverage and quality reports](CONTRIBUTING.md#coverage)

## License

GNU Affero General Public License, version 3 only (`AGPL-3.0-only`). [Full license](LICENSE)
