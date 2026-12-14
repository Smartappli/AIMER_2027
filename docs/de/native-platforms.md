# Native Plattformen und Prüfungen für Pull Requests

[English](../native-platforms.md) · [Français](../fr/native-platforms.md) · [Nederlands](../nl/native-platforms.md) · **Deutsch**

Bei jedem Push und Pull Request startet **Native platforms** die beiden Ubuntu-Jobs und den Windows-Job. **Native macOS (optional)** führt dieselben Schritte auf den vier Macs in einem eigenen Workflow aus. Wartezeiten oder Fehler auf macOS verzögern die übrigen Prüfungen nicht. Wählen Sie unter **Actions → Run workflow** den passenden Workflow aus und tragen Sie den gewünschten Commit in das optionale Feld `revision` ein.

| Runner | Architektur | Browser- und Bildverarbeitungstests |
| --- | --- | --- |
| `ubuntu-26.04` | x86-64 | Chrome und CPU-Tests zur Bildverarbeitung |
| `ubuntu-26.04-arm` | ARM64 | Playwright Chromium und CPU-Tests zur Bildverarbeitung |
| `macos-15` | ARM64 | Chrome und CPU-Tests zur Bildverarbeitung |
| `macos-15-intel` | x86-64 | Chrome und native Erfassung der Worker-Ressourcen |
| `macos-26` | ARM64 | Chrome und CPU-Tests zur Bildverarbeitung |
| `macos-26-intel` | x86-64 | Playwright-Chromium und native Erfassung der Worker-Ressourcen |
| `windows-2025` | x86-64 | Chrome und CPU-Tests zur Bildverarbeitung |

## Was jeder Runner prüft

Jeder Job startet PostgreSQL 19 und führt die Django-Tests aus. Ein gesonderter Schritt kompiliert liboqs und prüft die Interoperabilität mit `cryptography` für ML-KEM-768 und ML-DSA-65. Die Browsertests prüfen die Warteschlangen dreier Krankenhäuser, das grafische Installationsprogramm und alle 32 praktischen Übungen ([1–8](drift-lab.md), [9–16](more-labs.md), [17–24](advanced-labs.md) und [25–32](audit-labs.md)) offline in vier Sprachen. Der abschließende Go-Test führt das kryptografische Protokoll für drei Krankenhäuser aus. Die Jobs laufen unabhängig voneinander weiter.

## Unterschiede zwischen den Plattformen

- Ubuntu ARM und macOS 26 auf Intel verwenden die Chromium-Version von Playwright. Unter Ubuntu installiert Playwright auch die benötigten Systempakete. Die übrigen Runner verwenden Chrome.
- Beide Intel-macOS-Runner prüfen die festgelegte SHA-256-Prüfsumme der universellen Postgres.app-Distribution und starten daraus PostgreSQL 19. Der Server lauscht auf der Loopback-Schnittstelle an Port `55432`. Apple Silicon verwendet den regulären Installationsschritt für PostgreSQL.
- Die festgelegte PyTorch-Version bietet macOS-Wheels für Apple Silicon. Auf Intel-Macs prüft der Worker-Test die Ressourcenerfassung mit der festgelegten `psutil`-Version. Die übrigen fünf Runner prüfen die Bildprofile und testen auf der CPU unter anderem Training, Zählung, Benchmarks, Hardware, Aufgabenplanung, Ressourcenverbrauch und Veränderungen je Standort und Gerät. Die vollständige Testsuite für die Bildverarbeitung läuft im Workflow **Imagerie**.

## Ergebnisse nachvollziehen

Führen Sie die Django- und Browsertests aus dem Stammverzeichnis mit einer konfigurierten PostgreSQL-Instanz aus. Verwenden Sie in `imaging` die Lockdatei für die Bildverarbeitung. Setzen Sie unter Ubuntu ARM und macOS 26 auf Intel `WORKSHOP_BROWSER_CHANNEL=chromium` und führen Sie den Playwright-Installationsschritt aus dem Workflow aus.

Um nur die Übungen offline in Chrome zu testen, führen Sie `uv run --locked --only-group browser python -m unittest tools.browser_drift_lab` im Stammverzeichnis aus. Diese Tests laufen ohne PostgreSQL.

```sh
uv run --locked python manage.py test --noinput
uv run --locked --group browser python manage.py test tools.browser_queue tools.browser_installer tools.browser_drift_lab --noinput
```

Öffnen Sie auf der Registerkarte **Checks** des PR den betreffenden Job **Workshop on …** und dessen ersten fehlgeschlagenen Schritt. Die [Regeln für `main`](https://api.github.com/repos/Smartappli/AIMER_2027/rules/branches/main) verlangen Ubuntu x86-64, Ubuntu ARM64 und Windows sowie vier Prüfungen für CI und Bildverarbeitung. Dependabot berücksichtigt auch alle weiteren von GitHub vorgeschriebenen Prüfungen. Die vier macOS-Ergebnisse dienen zur Information. [Workflow](../../.github/workflows/platforms.yml) · [Optionaler macOS-Workflow](../../.github/workflows/native-macos.yml) · [Prüfliste für Dependabot](../../tools/dependabot_merge.py) · [Stand der Verifizierung und Bereitstellung](verification.md)
