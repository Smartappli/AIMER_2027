# Native Plattformen und Prüfungen für Pull Requests

[English](../native-platforms.md) · [Français](../fr/native-platforms.md) · [Nederlands](../nl/native-platforms.md) · **Deutsch**

Der Workflow **Native platforms** startet bei jedem Push und Pull Request für jeden der folgenden GitHub-Runner einen eigenen Job **Workshop on …**. Unter **Actions → Native platforms → Run workflow** lässt sich mit dem optionalen Feld `revision` ein bestimmter Commit prüfen. Öffnen Sie den Lauf für den Commit, den Sie zusammenführen möchten.

| Runner | Architektur | Browser- und Bildverarbeitungstests |
| --- | --- | --- |
| `ubuntu-26.04` | x86-64 | Chrome und vollständige CPU-Tests für die Bildverarbeitung |
| `ubuntu-26.04-arm` | ARM64 | Playwright Chromium und vollständige CPU-Tests für die Bildverarbeitung |
| `macos-15` | ARM64 | Chrome und vollständige CPU-Tests für die Bildverarbeitung |
| `macos-15-intel` | x86-64 | Chrome und native Erfassung der Worker-Ressourcen |
| `macos-26` | ARM64 | Chrome und vollständige CPU-Tests für die Bildverarbeitung |
| `macos-26-intel` | x86-64 | Chrome und native Erfassung der Worker-Ressourcen |
| `windows-2025` | x86-64 | Chrome und vollständige CPU-Tests für die Bildverarbeitung |

## Was jeder Runner prüft

Jeder Job startet PostgreSQL 19, baut liboqs, prüft die Kryptografie für Patientenakten und führt die Django-Tests aus. Die Browsertests prüfen die Warteschlangen dreier Krankenhäuser und das grafische Installationsprogramm. Der abschließende Go-Test führt das kryptografische Protokoll für drei Krankenhäuser aus. Die Jobs laufen unabhängig voneinander weiter.

## Unterschiede zwischen den Plattformen

- Ubuntu ARM installiert Chromium mit Playwright und den benötigten Systempaketen. Die übrigen Runner verwenden Chrome.
- Beide Intel-macOS-Runner prüfen die festgelegte SHA-256-Prüfsumme der universellen Postgres.app-Distribution und starten daraus PostgreSQL 19. Der Server lauscht auf der Loopback-Schnittstelle an Port `55432`. Apple Silicon verwendet den regulären Installationsschritt für PostgreSQL.
- Die festgelegte PyTorch-Version stellt macOS-Wheels für Apple Silicon bereit. Unter Intel-macOS installiert der Worker-Test die festgelegte Version von `psutil` und prüft die Erfassung der Ressourcen. Die fünf übrigen Runner testen zusätzlich das Einlesen von Bildern, Training, Zählung, Benchmarks, Hardware und Auftragsplanung.

## Ergebnisse nachvollziehen

Führen Sie die Django- und Browsertests aus dem Stammverzeichnis mit einer konfigurierten PostgreSQL-Instanz und installiertem liboqs aus. Verwenden Sie in `imaging` die Lockdatei für die Bildverarbeitung. Setzen Sie unter Ubuntu ARM `WORKSHOP_BROWSER_CHANNEL=chromium` und führen Sie den Playwright-Installationsschritt aus dem Workflow aus.

```sh
uv run --locked python manage.py test --noinput
uv run --locked --group browser python manage.py test tools.browser_queue tools.browser_installer --noinput
```

Öffnen Sie auf der Registerkarte **Checks** des PR den betreffenden Job **Workshop on …** und dessen ersten fehlgeschlagenen Schritt. Ein Job in der Warteschlange wartet auf einen Runner. Das Merge-Skript für Dependabot prüft alle sieben Jobnamen. Der Branchschutz wird separat in GitHub konfiguriert. [Workflow](../../.github/workflows/platforms.yml) · [Prüfliste für Dependabot](../../tools/dependabot_merge.py) · [Stand der Verifizierung und Bereitstellung](verification.md)
