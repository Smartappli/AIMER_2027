# Plateformes natives et contrôles des pull requests

[English](../native-platforms.md) · **Français** · [Nederlands](../nl/native-platforms.md) · [Deutsch](../de/native-platforms.md)

Le workflow **Native platforms** lance un job **Workshop on …** pour chacun des runners GitHub ci-dessous, à chaque push et à chaque pull request. Dans **Actions → Native platforms → Run workflow**, le champ facultatif `revision` permet de vérifier un commit précis. Ouvrez l’exécution qui correspond au commit à fusionner.

| Runner | Architecture | Couverture du navigateur et de l’imagerie |
| --- | --- | --- |
| `ubuntu-26.04` | x86-64 | Chrome et suite complète d’imagerie sur CPU |
| `ubuntu-26.04-arm` | ARM64 | Chromium de Playwright et suite complète d’imagerie sur CPU |
| `macos-15` | ARM64 | Chrome et suite complète d’imagerie sur CPU |
| `macos-15-intel` | x86-64 | Chrome et mesure native des ressources du worker |
| `macos-26` | ARM64 | Chrome et suite complète d’imagerie sur CPU |
| `macos-26-intel` | x86-64 | Chrome et mesure native des ressources du worker |
| `windows-2025` | x86-64 | Chrome et suite complète d’imagerie sur CPU |

## Ce que vérifie chaque runner

Chaque job démarre PostgreSQL 19, compile liboqs, vérifie la cryptographie des dossiers médicaux et exécute les tests Django. Dans le navigateur, les tests parcourent les files d’attente de trois hôpitaux et l’installateur graphique. Le test Go final exerce le protocole cryptographique des trois hôpitaux. Chaque job se poursuit indépendamment des résultats des autres.

## Particularités des plateformes

- Ubuntu ARM installe Chromium avec Playwright et ses dépendances système. Les autres runners utilisent Chrome.
- Les deux runners macOS Intel démarrent PostgreSQL 19 depuis la distribution universelle Postgres.app après vérification de son empreinte SHA-256. Le serveur écoute sur l’interface de bouclage, au port `55432`. Les runners Apple Silicon utilisent l’étape standard d’installation de PostgreSQL.
- La version verrouillée de PyTorch fournit des paquets macOS pour Apple Silicon. Sur macOS Intel, le test installe la version verrouillée de `psutil` et vérifie la mesure des ressources du worker. Les cinq autres runners testent aussi la lecture d’images, l’entraînement, le comptage, les benchmarks, le matériel et la planification.

## Reproduire et interpréter un résultat

Depuis la racine du dépôt, utilisez une instance PostgreSQL configurée et une installation de liboqs pour les tests Django et navigateur. Dans `imaging`, utilisez le fichier de verrouillage de l’imagerie. Sur Ubuntu ARM, définissez `WORKSHOP_BROWSER_CHANNEL=chromium` et exécutez l’étape d’installation de Playwright du workflow.

```sh
uv run --locked python manage.py test --noinput
uv run --locked --group browser python manage.py test tools.browser_queue tools.browser_installer --noinput
```

Dans l’onglet **Checks** de la PR, ouvrez le job **Workshop on …** de la plateforme concernée, puis sa première étape en échec. Un job en file d’attente attend un runner. Le script de fusion de Dependabot vérifie les sept noms de jobs. Les règles de protection de branche se configurent séparément dans GitHub. [Workflow](../../.github/workflows/platforms.yml) · [Contrôles attendus par Dependabot](../../tools/dependabot_merge.py) · [État des vérifications et du déploiement](verification.md)
