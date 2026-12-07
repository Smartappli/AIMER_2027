# Contribuer à AIMER2027 · Contributing

Pour travailler sur le portail, installez les dépendances avec uv et démarrez PostgreSQL. Pour modifier la visite publique, ouvrez `docs/index.html` ou `docs/en/index.html` dans votre navigateur. [Installation en français](README.md#démarrer-en-local)

To work on the portal, install the dependencies with uv and start PostgreSQL. To edit the public tour, open either HTML page in your browser. The screenshots use fictional organizations and `.example` addresses. [Setup in English](README.en.md#local-setup)

## Test the two roles

Ce test connecte le même compte à deux sous-domaines. Il vérifie que la personne peut ajouter un membre dans l’organisation dont elle est propriétaire et que l’autre organisation conserve sa propre liste de membres.

The test signs the same account into two subdomains. It checks both the dashboard controls and the server’s response when that user tries to add a member in each organization. Run it from the repository root with your local PostgreSQL credentials.

```sh
uv run --locked python manage.py test website.tests.TenantInterfaceTests.test_shared_user_can_manage_members_only_where_they_are_owner
```

## Pull requests

Décrivez le comportement observé, celui que vous attendiez, le sous-domaine et le rôle du compte. Pour un changement qui touche l’isolation, ajoutez une vérification sur l’autre locataire. Les commandes ci-dessous exécutent les mêmes contrôles que GitHub Actions.

Describe the behavior you observed and expected, including the subdomain and the account’s role. For changes to tenant isolation, include an assertion about the second tenant. Run the same checks as GitHub Actions before submitting.

```sh
uv run --locked prek run --stage pre-commit --all-files
uv run --locked prek run --stage pre-push --all-files --verbose
```

## Imagerie et SyftBox

Le service imagerie utilise son propre environnement Python 3.12. Exécutez les tests avec l’extra Syft pour inclure une ronde chiffrée entre deux établissements. Depuis `imaging/`, lancez les commandes suivantes.

```sh
uv sync --locked --extra syft
uv run --locked --extra syft coverage erase
uv run --locked --extra syft coverage run -m unittest discover -s tests
uv run --locked --extra syft coverage combine
uv run --locked --extra syft python ../.github/scripts/coverage_quality.py
uv run --locked --extra syft python -m benchmarks.count --baseline benchmarks/reference.json
```

Depuis la racine, `uv run --locked python tools/smoke_workshop.py` démarre un PostgreSQL 19 et un RustFS jetables dans Docker, lance Granian, connecte deux hôpitaux et vérifie le comptage réel jusqu’au téléchargement. Les deux environnements uv doivent être installés. [Guide du benchmark](docs/benchmark.md)

## Coverage

Le hook `pre-push` lance les tests Django sur deux locataires PostgreSQL avec `coverage.py`. Il exige **au moins 90 % des lignes et 90 % des branches** sur l’ensemble du code Python applicatif, migrations et points d’entrée Django compris. Les fichiers de tests et l’environnement virtuel sont exclus. Le projet applique les seuils aux comptes bruts avant l’arrondi d’affichage.

The pre-push hook requires **90% line coverage and 90% branch coverage** across the application, including migrations and Django entry points. Run the pre-push command above, then inspect the missing lines and branches locally. The HTML report opens at `reports/coverage/html/index.html`.

```sh
uv run --locked coverage report --show-missing
uv run --locked coverage html
```

Le résumé GitHub Actions affiche les contrôles statiques, les taux de couverture et leur évolution en points. Sur une pull request, la référence est le commit de la branche cible. Sur un push, c’est le commit précédent. La comparaison apparaît lorsqu’un rapport de référence est disponible.

Each CI run publishes the HTML report, Cobertura XML and JSON in the `couverture` artifact for 90 days. The run summary shows the static checks and coverage changes against the reference commit when available. [Historique des contrôles · CI history](https://github.com/Smartappli/AIMER_2027/actions/workflows/ci.yml)

[Signaler un problème · Report an issue](https://github.com/Smartappli/AIMER_2027/issues/new/choose) · [Tests Django](website/tests.py)
