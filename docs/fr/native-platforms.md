# Plateformes natives et contrôles des pull requests

[English](../native-platforms.md) · **Français** · [Nederlands](../nl/native-platforms.md) · [Deutsch](../de/native-platforms.md)

Le workflow **Native platforms** lance un job **Workshop on …** pour chacun des runners GitHub ci-dessous, à chaque push et à chaque pull request. Dans **Actions → Native platforms → Run workflow**, le champ facultatif `revision` permet de vérifier un commit précis. Ouvrez l’exécution qui correspond au commit à fusionner.

| Runner | Architecture | Couverture du navigateur et de l’imagerie |
| --- | --- | --- |
| `ubuntu-26.04` | x86-64 | Chrome et sept modules de test d’imagerie sur CPU |
| `ubuntu-26.04-arm` | ARM64 | Chromium de Playwright et sept modules de test d’imagerie sur CPU |
| `macos-15` | ARM64 | Chrome et sept modules de test d’imagerie sur CPU |
| `macos-15-intel` | x86-64 | Chrome et mesure des ressources du processus de calcul |
| `macos-26` | ARM64 | Chrome et sept modules de test d’imagerie sur CPU |
| `macos-26-intel` | x86-64 | Chromium de Playwright et mesure des ressources du processus de calcul |
| `windows-2025` | x86-64 | Chrome et sept modules de test d’imagerie sur CPU |

## Ce que vérifie chaque runner

Chaque job démarre PostgreSQL 19 et exécute les tests Django. Une étape distincte compile liboqs et vérifie son interopérabilité avec `cryptography` sur ML-KEM-768 et ML-DSA-65. Dans le navigateur, les tests parcourent les files d’attente de trois hôpitaux et l’installateur graphique. Le test Go final exerce le protocole cryptographique des trois hôpitaux. Chaque job se poursuit indépendamment des résultats des autres.

## Particularités des plateformes

- Ubuntu ARM et macOS 26 Intel utilisent la version de Chromium fournie par Playwright. Ubuntu installe aussi ses dépendances système. Les autres runners utilisent Chrome.
- Les deux runners macOS Intel démarrent PostgreSQL 19 depuis la distribution universelle Postgres.app après vérification de son empreinte SHA-256. Le serveur écoute sur l’interface de bouclage, au port `55432`. Les runners Apple Silicon utilisent l’étape standard d’installation de PostgreSQL.
- Les paquets macOS de la version de PyTorch retenue sont disponibles pour Apple Silicon. Sur les deux machines Intel, la CI installe la version de `psutil` du fichier de verrouillage et vérifie la mesure des ressources du processus de calcul. Les cinq autres machines exécutent sept modules sur CPU qui couvrent la lecture d’images, l’entraînement, le comptage, les benchmarks, le matériel et la planification. Le workflow [Imagerie](../../.github/workflows/imaging.yml) exécute la suite complète.

## Reproduire et interpréter un résultat

Depuis la racine du dépôt, utilisez une instance PostgreSQL configurée pour les tests Django et navigateur. Dans `imaging`, utilisez le fichier de verrouillage de l’imagerie. Sur Ubuntu ARM et macOS 26 Intel, définissez `WORKSHOP_BROWSER_CHANNEL=chromium` et exécutez l’étape d’installation de Playwright du workflow.

```sh
uv run --locked python manage.py test --noinput
uv run --locked --group browser python manage.py test tools.browser_queue tools.browser_installer --noinput
```

Dans l’onglet **Checks** de la PR, ouvrez le job **Workshop on …** de la plateforme concernée, puis sa première étape en échec. Un job en file d’attente attend un runner. Le script de fusion de Dependabot vérifie les sept noms de jobs. Les règles de protection de branche se configurent séparément dans GitHub. [Workflow](../../.github/workflows/platforms.yml) · [Contrôles attendus par Dependabot](../../tools/dependabot_merge.py) · [État des vérifications et du déploiement](verification.md)
