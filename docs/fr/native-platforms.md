# Plateformes natives et contrôles des pull requests

[English](../native-platforms.md) · **Français** · [Nederlands](../nl/native-platforms.md) · [Deutsch](../de/native-platforms.md)

À chaque push et à chaque pull request, **Native platforms** lance les deux jobs Ubuntu et le job Windows. **Native macOS (optional)** exécute les mêmes étapes sur les quatre Mac dans un workflow distinct. Une attente ou un échec sur macOS laisse les autres vérifications se terminer indépendamment. Pour reproduire un test, choisissez le workflow dans **Actions → Run workflow** et indiquez le commit dans le champ facultatif `revision`.

| Runner | Architecture | Couverture du navigateur et de l’imagerie |
| --- | --- | --- |
| `ubuntu-26.04` | x86-64 | Chrome et tests d’imagerie sur CPU |
| `ubuntu-26.04-arm` | ARM64 | Chromium de Playwright et tests d’imagerie sur CPU |
| `macos-15` | ARM64 | Chrome et tests d’imagerie sur CPU |
| `macos-15-intel` | x86-64 | Chrome et mesure des ressources du processus de calcul |
| `macos-26` | ARM64 | Chrome et tests d’imagerie sur CPU |
| `macos-26-intel` | x86-64 | Chromium de Playwright et mesure des ressources du processus de calcul |
| `windows-2025` | x86-64 | Chrome et tests d’imagerie sur CPU |

## Ce que vérifie chaque runner

Chaque job démarre PostgreSQL 19 et exécute les tests Django. Une étape distincte compile liboqs et vérifie son interopérabilité avec `cryptography` sur ML-KEM-768 et ML-DSA-65. Les tests dans le navigateur couvrent les files d’attente de trois hôpitaux, l’installateur graphique et les 32 travaux pratiques ([1 à 8](drift-lab.md), [9 à 16](more-labs.md), [17 à 24](advanced-labs.md) et [25 à 32](audit-labs.md)) hors ligne dans les quatre langues. Le test Go final exerce le protocole cryptographique des trois hôpitaux. Chaque job se poursuit indépendamment des résultats des autres.

## Particularités des plateformes

- Ubuntu ARM et macOS 26 Intel utilisent la version de Chromium fournie par Playwright. Ubuntu installe aussi ses dépendances système. Les autres runners utilisent Chrome.
- Les deux runners macOS Intel démarrent PostgreSQL 19 depuis la distribution universelle Postgres.app après vérification de son empreinte SHA-256. Le serveur écoute sur l’interface de bouclage, au port `55432`. Les runners Apple Silicon utilisent l’étape standard d’installation de PostgreSQL.
- Les paquets macOS de la version de PyTorch retenue sont disponibles pour Apple Silicon. Sur les deux machines Intel, la CI installe la version de `psutil` du fichier de verrouillage et vérifie la mesure des ressources du processus de calcul. Les cinq autres machines vérifient les profils des images et testent sur CPU l’entraînement, le comptage, les benchmarks, le matériel, la planification, les ressources et les dérives par site et par appareil. Le workflow [Imagerie](../../.github/workflows/imaging.yml) exécute la suite complète.

## Reproduire et interpréter un résultat

Depuis la racine du dépôt, utilisez une instance PostgreSQL configurée pour les tests Django et navigateur. Dans `imaging`, utilisez le fichier de verrouillage de l’imagerie. Sur Ubuntu ARM et macOS 26 Intel, définissez `WORKSHOP_BROWSER_CHANNEL=chromium` et exécutez l’étape d’installation de Playwright du workflow.

Pour tester uniquement les TP hors ligne avec Chrome, lancez `uv run --locked --only-group browser python -m unittest tools.browser_drift_lab` à la racine du dépôt. Ces tests fonctionnent sans PostgreSQL.

```sh
uv run --locked python manage.py test --noinput
uv run --locked --group browser python manage.py test tools.browser_queue tools.browser_installer tools.browser_drift_lab --noinput
```

Dans l’onglet **Checks** de la PR, ouvrez le job **Workshop on …** concerné, puis sa première étape en échec. Les [règles de `main`](https://api.github.com/repos/Smartappli/AIMER_2027/rules/branches/main) imposent Ubuntu x86-64, Ubuntu ARM64 et Windows, ainsi que quatre contrôles de CI et d’imagerie. Dependabot respecte aussi tout contrôle supplémentaire imposé par GitHub. Les quatre résultats macOS sont indicatifs. [Workflow](../../.github/workflows/platforms.yml) · [Workflow macOS facultatif](../../.github/workflows/native-macos.yml) · [Contrôles attendus par Dependabot](../../tools/dependabot_merge.py) · [État des vérifications et du déploiement](verification.md)
