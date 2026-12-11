# Native platforms en controles voor pull requests

[English](../native-platforms.md) · [Français](../fr/native-platforms.md) · **Nederlands** · [Deutsch](../de/native-platforms.md)

De workflow **Native platforms** start voor elke onderstaande GitHub-runner een afzonderlijke job **Workshop on …** bij elke push en pull request. Via **Actions → Native platforms → Run workflow** kun je in het optionele veld `revision` een specifieke commit opgeven. Open de uitvoering voor de commit die je wilt samenvoegen.

| Runner | Architectuur | Browser- en beeldvormingstests |
| --- | --- | --- |
| `ubuntu-26.04` | x86-64 | Chrome en de volledige CPU-tests voor beeldvorming |
| `ubuntu-26.04-arm` | ARM64 | Playwright Chromium en de volledige CPU-tests voor beeldvorming |
| `macos-15` | ARM64 | Chrome en de volledige CPU-tests voor beeldvorming |
| `macos-15-intel` | x86-64 | Chrome en tests voor het resourcegebruik van de worker |
| `macos-26` | ARM64 | Chrome en de volledige CPU-tests voor beeldvorming |
| `macos-26-intel` | x86-64 | Chrome en tests voor het resourcegebruik van de worker |
| `windows-2025` | x86-64 | Chrome en de volledige CPU-tests voor beeldvorming |

## Wat elke runner controleert

Elke job start PostgreSQL 19, bouwt liboqs, controleert de cryptografie van medische dossiers en voert de Django-tests uit. De browsertests doorlopen de wachtrijen van drie ziekenhuizen en het grafische installatieprogramma. De afsluitende Go-test controleert het cryptografische protocol voor drie ziekenhuizen. De jobs lopen onafhankelijk van elkaar door.

## Verschillen tussen platforms

- Ubuntu ARM installeert Chromium en de benodigde systeempakketten met Playwright. De overige runners gebruiken Chrome.
- Beide Intel-macOS-runners controleren de vastgelegde SHA-256-waarde van de universele Postgres.app-distributie en starten daaruit PostgreSQL 19. De server luistert op de loopbackinterface op poort `55432`. Apple Silicon gebruikt de standaardinstallatiestap voor PostgreSQL.
- De vastgelegde PyTorch-versie levert macOS-wheels voor Apple Silicon. Op Intel-macOS installeert de workertest de vastgelegde versie van `psutil` om de meting van het resourcegebruik te toetsen. De vijf andere runners testen ook het inlezen van beelden, training, tellingen, benchmarks, hardware en taakplanning.

## Een resultaat reproduceren en beoordelen

Voer de Django- en browsertests vanuit de hoofdmap uit met een geconfigureerde PostgreSQL-instantie en een werkende liboqs-installatie. Gebruik in `imaging` het lockbestand voor beeldvorming. Stel op Ubuntu ARM `WORKSHOP_BROWSER_CHANNEL=chromium` in en voer de Playwright-installatiestap uit de workflow uit.

```sh
uv run --locked python manage.py test --noinput
uv run --locked --group browser python manage.py test tools.browser_queue tools.browser_installer --noinput
```

Open op het tabblad **Checks** van de PR de betreffende job **Workshop on …** en bekijk de eerste mislukte stap. Een job in de wachtrij wacht op een runner. Het samenvoegscript van Dependabot controleert de namen van alle zeven jobs. De instellingen voor branchbescherming staan afzonderlijk in GitHub. [Workflow](../../.github/workflows/platforms.yml) · [Controles voor Dependabot](../../tools/dependabot_merge.py) · [Verificatie- en implementatiestatus](verification.md)
