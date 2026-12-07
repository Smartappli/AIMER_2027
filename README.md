# AIMER2027

[![État des contrôles GitHub Actions sur main](https://github.com/Smartappli/AIMER_2027/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Smartappli/AIMER_2027/actions/workflows/ci.yml)

[Visite du portail](https://smartappli.github.io/AIMER_2027/) · [English guide](README.en.md) · [Contribuer](CONTRIBUTING.md)

AIMER2027 est un portail Django qui donne à chaque organisation son propre sous-domaine. Un même compte peut gérer les membres d’**Atelier Horizon** sur `atelier-horizon.localhost` et être simple membre d’un autre espace.

[Démarrer en local](#démarrer-en-local) · [Créer un locataire](#créer-votre-premier-locataire) · [Lancer les contrôles](#lancer-les-contrôles)

![Tableau de bord d’Atelier Horizon avec la liste des membres, une invitation en attente et le formulaire d’ajout de membre](docs/images/tableau-de-bord.png)

| Rôle | Actions disponibles |
| --- | --- |
| Administrateur central | Créer un locataire, attribuer ou transférer sa propriété, gérer ses domaines et les comptes partagés. |
| Propriétaire | Ajouter un compte existant à son espace, inviter une personne par e-mail, renvoyer ou annuler une invitation et retirer un accès. |
| Membre | Consulter le tableau de bord de son organisation, son domaine et les informations sur sa période d’essai ou de paiement. |

## Démarrer en local

Prévoyez **uv**, **Python 3.15** et **PostgreSQL**. La CI utilise PostgreSQL 19. [Installer uv](https://docs.astral.sh/uv/getting-started/installation/)

```sh
git clone https://github.com/Smartappli/AIMER_2027.git
cd AIMER_2027
uv sync --locked --python 3.15
```

Django se connecte à la base `postgres` avec le rôle `postgres` sur `127.0.0.1`. Dans le terminal qui lancera Django, définissez `PGPASSWORD` avec le mot de passe de cette instance. Le port par défaut est `5432` et peut être changé avec `PGPORT`.

<details>
<summary>Essayer avec une base PostgreSQL vierge dans Docker</summary>

Si le port `5432` est libre, lancez cette instance de démonstration locale.

```sh
docker run --name aimer2027-postgres -d -p 127.0.0.1:5432:5432 -e POSTGRES_PASSWORD=aimer-demo-local postgres:19
```

Dans PowerShell, exécutez `$env:PGPASSWORD = 'aimer-demo-local'`. Dans Bash ou Zsh, utilisez `export PGPASSWORD='aimer-demo-local'`. Vérifiez que la base accepte les connexions avec `docker exec aimer2027-postgres pg_isready -h 127.0.0.1 -U postgres`. Pour la redémarrer ultérieurement, utilisez `docker start aimer2027-postgres`.

</details>

Sur une base vide, créez le schéma partagé, le domaine public et votre compte administrateur. Les deux adresses ci-dessous distinguent le propriétaire technique de l’espace public du compte qui vous servira à vous connecter.

```sh
uv run manage.py migrate_schemas --shared
uv run manage.py create_public_tenant --domain_url localhost --owner_email system@example.test
uv run manage.py createsuperuser --email admin@example.test
uv run manage.py runserver
```

## Créer votre premier locataire

1. Connectez-vous avec `admin@example.test` et le mot de passe choisi à l’étape précédente. Ouvrez **Website → Clients → Ajouter**. [Administration locale](http://localhost:8000/admin/)
2. Saisissez **Atelier Horizon** et le sous-domaine `atelier-horizon`. Sélectionnez le propriétaire ou créez son compte avec le bouton **+**, puis enregistrez.
3. Connectez-vous avec le compte du propriétaire pour ajouter un membre ou envoyer une invitation. En développement, le lien d’invitation apparaît dans la console du serveur. [Espace Atelier Horizon](http://atelier-horizon.localhost:8000/)

## Comment les espaces sont isolés

`django-tenants` sélectionne le schéma PostgreSQL à partir du domaine de la requête. `django-tenant-users` partage l’identité du compte et conserve ses permissions dans chaque espace. `tenant-schemas-celery` transmet le schéma courant au worker quand une tâche est publiée. [Modèles des locataires](website/models.py) · [Configuration Celery](AIMER2027/celery.py)

## Lancer les contrôles

```sh
uv run --locked prek install
uv run --locked prek run --stage pre-commit --all-files
uv run --locked prek run --stage pre-push --all-files --verbose
```

Le hook `pre-commit` lance notamment Ruff, mypy et djLint. Le hook `pre-push` exécute la suite Django sur PostgreSQL. Les tests utilisent deux locataires pour vérifier le routage, les invitations, les droits des membres et le schéma utilisé par les tâches Celery. [Tests d’intégration](website/tests.py) · [Workflow GitHub Actions](.github/workflows/ci.yml)

Le contrôle de couverture exige **90 % des lignes et 90 % des branches**. Chaque exécution de GitHub Actions publie son évolution et un rapport consultable par fichier. [Suivi de la qualité](CONTRIBUTING.md#coverage)

## Licence

AIMER2027 est distribué sous la GNU Affero General Public License, version 3 uniquement (`AGPL-3.0-only`). [Texte intégral de la licence](LICENSE)
