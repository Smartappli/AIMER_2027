# Native platforms en controles voor pull requests

[English](../native-platforms.md) · [Français](../fr/native-platforms.md) · **Nederlands** · [Deutsch](../de/native-platforms.md)

Bij elke push en pull request start **Native platforms** de twee Ubuntu-jobs en de Windows-job. **Native macOS (optional)** voert dezelfde stappen op de vier Macs uit in een aparte workflow. Een wachtrij of fout op macOS vertraagt de andere controles niet. Kies voor een nieuwe uitvoering de juiste workflow onder **Actions → Run workflow** en vul de commit in bij het optionele veld `revision`.

| Runner | Architectuur | Browser- en beeldvormingstests |
| --- | --- | --- |
| `ubuntu-26.04` | x86-64 | Chrome en zeven geselecteerde CPU-testmodules voor beeldvorming |
| `ubuntu-26.04-arm` | ARM64 | Playwright Chromium en zeven geselecteerde CPU-testmodules voor beeldvorming |
| `macos-15` | ARM64 | Chrome en zeven geselecteerde CPU-testmodules voor beeldvorming |
| `macos-15-intel` | x86-64 | Chrome en tests voor het resourcegebruik van de worker |
| `macos-26` | ARM64 | Chrome en zeven geselecteerde CPU-testmodules voor beeldvorming |
| `macos-26-intel` | x86-64 | Chromium van Playwright en tests voor het resourcegebruik van de worker |
| `windows-2025` | x86-64 | Chrome en zeven geselecteerde CPU-testmodules voor beeldvorming |

## Wat elke runner controleert

Elke job start PostgreSQL 19 en voert de Django-tests uit. Een afzonderlijke stap bouwt liboqs en controleert de interoperabiliteit met `cryptography` voor ML-KEM-768 en ML-DSA-65. De browsertests doorlopen de wachtrijen van drie ziekenhuizen en het grafische installatieprogramma. Tot slot toetst een Go-test het cryptografische protocol voor drie ziekenhuizen. De jobs lopen onafhankelijk van elkaar.

## Verschillen tussen platforms

- Ubuntu ARM en macOS 26 op Intel gebruiken de Chromium-versie van Playwright. Op Ubuntu installeert Playwright ook de benodigde systeempakketten. De overige runners gebruiken Chrome.
- Beide Intel-macOS-runners controleren de vastgelegde SHA-256-waarde van de universele Postgres.app-distributie en starten daaruit PostgreSQL 19. De server luistert op de loopbackinterface op poort `55432`. Apple Silicon gebruikt de standaardinstallatiestap voor PostgreSQL.
- De vastgelegde PyTorch-versie biedt macOS-wheels voor Apple Silicon. Op Intel-macOS draait de test voor het meten van het resourcegebruik met de vastgelegde `psutil`-versie. De vijf overige runners voeren zeven geselecteerde CPU-testmodules voor beeldvorming uit, onder meer voor het inlezen van beelden, training, tellingen, benchmarks, hardware en taakplanning. De volledige testsuite voor beeldvorming draait in de workflow **Imagerie**.

## Een resultaat reproduceren en beoordelen

Voer de Django- en browsertests vanuit de hoofdmap uit met een geconfigureerde PostgreSQL-instantie. Gebruik in `imaging` het lockbestand voor beeldvorming. Stel op Ubuntu ARM en macOS 26 op Intel `WORKSHOP_BROWSER_CHANNEL=chromium` in en voer de Playwright-installatiestap uit de workflow uit.

```sh
uv run --locked python manage.py test --noinput
uv run --locked --group browser python manage.py test tools.browser_queue tools.browser_installer --noinput
```

Open op het tabblad **Checks** van de PR de betreffende job **Workshop on …** en bekijk de eerste mislukte stap. Voor `main` vereist GitHub Ubuntu x86-64 en Windows plus de vier controles voor CI en beeldvorming. Dependabot vereist ook Ubuntu ARM64 en houdt rekening met alle extra controles die GitHub verplicht stelt. De vier macOS-resultaten zijn ter informatie. [Workflow](../../.github/workflows/platforms.yml) · [Optionele macOS-workflow](../../.github/workflows/native-macos.yml) · [Controles voor Dependabot](../../tools/dependabot_merge.py) · [Verificatie- en implementatiestatus](verification.md)
