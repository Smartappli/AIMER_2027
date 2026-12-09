<a id="workshop-verification-and-deployment-status"></a>

# Überprüfung der Werkstatt und Bereitstellungsstatus

[English](../verification.md) · [Français](../fr/verification.md) · [Nederlands](../nl/verification.md) · **Deutsch**

Dieser Bericht dokumentiert die Prüfungen des europäischen Forschungsworkshops am 8. und 9. Dezember 2026. Alle Benchmarks und Versuche mit drei Kliniken verwendeten synthetische Daten. Die Bestandszahlen beziehen sich auf den damals installierten Katalog.

| Fläche | Nachweise und Anwendungsbereich |
| --- | --- |
| Institutionen und Teams | Der öffentliche Verwalter stellt Krankenhäuser, Forschungszentren und Universitäten zur Verfügung. Jeder kann mehrere Team-Mandanten mit unabhängigen Subdomains, Eigentümern, Mitgliedern und Berechtigungen haben. Django-Integrationstests Übung Alpha, Beta und Gamma, separate Teams, Einladungen, Nur-Eigentümer-Fortschritt, Aktionsprotokollierung und umfangreiche Mitarbeiterleasings. [Arbeitsbereichsführung](workshop.md) · [Krankenhaus- und Teamtests](../../website/test_teams.py) |
| Laufzeit und Abhängigkeiten | Das Portal und der Bildverarbeitungsdienst haben getrennte `pyproject.toml` und `uv.lock` Dateien. Das Portal zielt auf Python 3.15 und bildgebende Pins 3.15.2 ab, einschließlich CI. Der Stack verwendet Granian ASGI, PostgreSQL 19, RustFS, django-tenants, django-tenant-users und tenant-schemas-sellerie. [Architektur](architecture.md) · [Laufzeit und lokale Subdomains](exploitation.md) |
| Speicherqualität | Prek führt Lock Checks, Ruff, mypy djLint und Django-Upgrade durch. Pre-Push läuft die Django Suite und coverage.py. Main erfordert die prek, drei-Krankenhaus Django und imaging/counting Kontrollen. CI setzt 90% auf Linien und Zweige separat durch. Dependabot prüft täglich, mit bedingtem Auto-Merge auf kompatible Minor- und Patch-Updates. Das Repository ist AGPL-3.0 [Kontrollen und Beitragsleitfaden](../../CONTRIBUTING.md) · [Zeitplan für die Aktualisierung](../../.github/dependabot.yml) · [Lizenz](../../LICENSE) |
| Bildgebung und Leistung | Tests Übung 2D und geschnittene medizinische Bilder, SMP Segmentierung mit timm Encodern, Gelenk Albumentations transformiert und Ultralytics Instanz Zählen. Der Benchmark bildet einen separaten Drei-Klassen timm Klassifikator aus. CI vergleicht die Seed-Trainingserweiterung mit einer nicht erweiterten Kontrolle der gleichen Fälle. Pro-Klasse Metriken, Latenz, Durchsatz und Ressourcenproben sind in den Artefakten verfügbar [Benchmarks und Referenzwerte](benchmark.md) · [Orthanc-Workflow](orthanc.md) |
| Krankenhausübergreifendes Training | Institute können ein gemeinsames Modell auf ihren eigenen Daten trainieren und individuelle Ergebnisse speichern, aufeinander folgende Checkpoints übertragen oder an der Flower Mittelwertbildung teilnehmen. Der native gRPC-Test verwendet drei Krankenhausprozesse. Der Release-Service prüft Provenienz, Einfluss, unabhängige Performance und Aggregat Rekonstruktion. Verdächtige Kontrollpunkte gelangen in Quarantäne und Warnmeldungen stehen für MLflow. [Workflows für Studien](federation.md) · [Freisetzungspolitik und Quarantäne](model-validation.md) |
| Modellerklärungen und Praxis | Der Workshop bietet synthetische Übungen und kontextuelle Hilfe in Englisch, Französisch, Niederländisch und Deutsch. Segmentierung unterstützt ROI Okklusion auf einem überprüften Modell, Zählen von Renditen pro Instanz Positionen und Konfidenz, und der synthetische Klassifikator exportiert fester Klasse Okklusionskarten. Der Benchmark misst das Softwareverhalten auf synthetischen Feldern. Die klinische Validierung erfordert die beabsichtigten Patienten, Geräte und externen Standorte der Studie. [Praxis, Erläuterungen und Validierung](model-validation.md) |
| Wissenschaftlicher Abruf | PostgreSQL enthält Katalogdokumente, Beweisstellen und OMOP Vokabular. Qdrant liefert Vektorabruf und Neo4j projiziert Beweise und Vokabularbeziehungen für die graphengestützte Suche. Eine Live-Suche nach `polyp segmentation` lieferte acht Katalogtreffer, vier arXiv Ergebnisse und vier PubMed Ergebnisse. Beide verblendeten Ranking-Methoden gaben drei Kandidaten zurück. Die Agenten, input/output Checks und Source Status sind inspizierbar. [Wissensarchitektur, Agenten und Evaluation](knowledge.md) |
| Quellen und Beweislücken | Der timm 1.0.32 Test Build enthält 3,510 Modelleinträge und 231 Bibliographieaufzeichnungen. Jedes Modell hat ein Zitat. TinyNeXt verwendet den von timm aufgeführten Publisher DOI. Andere Referenzen können ein Modell, eine gemeinsame Familie, eine Gewichtsvariante oder eine Bewertungsmethode beschreiben. Sieben überprüfte Modellstudienkarten decken vier verschiedene Katalogmodelle und fünf Papiere ab. Population, Annotationen, Metriken und externe Validierung hängen von überprüften Evidenz. Dedizierte Studien für die verbleibenden Modelle sind offene Kurationsarbeit. [Bibliographie-Refresh](knowledge.md#updating-the-timm-bibliography) · [Verblindete Bewertung](knowledge.md#three-hospital-blinded-evaluation) |
| Semantisches Vokabular | Der installierte Athena-Import enthielt 6,475,446 OMOP Konzepte und ein veröffentlichtes SNOMED Vokabular. Autorisierte Institutionen müssen ihre eigenen Vokabularlizenzen erhalten und pflegen. Öffentliche Armaturen sind synthetisch. [Athena Import- und Vokabularprüfung](knowledge.md) |
| Überwachung und Schlüsselverwahrung | Besitzer sehen umfangreiche Job-Ressourcen und Benutzeraktionen. MLflow Ausbildung, Benchmark- und Quarantänepfade sowie Langfuse Rückverfolgung haben automatisierte Tests. Die lokale Wissensüberprüfung lief mit Langfuse und optionaler privater Generation deaktiviert. Medizinische Aufzeichnungen verwenden AES-256-GCM, ML-KEM-768, HKDF-SHA-384 und ML-DSA-65 mit institutionellen Schlüsseln. Integrationstests Manipulation, Mieterisolierung, Rotation, Widerruf und Wiederherstellung durch einen Test KMS. [Überwachung](observabilite.md) · [Kryptografische Architektur](architecture.md#how-medical-records-are-encrypted-and-signed) |

Private Wissensdatenbank-Integrationstests üben drei Krankenhäuser aus, persönlichen und Gruppenzugang, Mitgliedschaftsentzug, Keyed PostgreSQL und Qdrant Abruf, genaue Zitate und Rückzug während eines Vektorausfalls. Der Umfang der öffentlichen Bibliographie und der Umfang jeder privaten Forschungsbasis werden unabhängig voneinander bewertet. [Private Retrieval und Source Management](knowledge.md#workspace-knowledge-bases)

<a id="dependency-snapshot"></a>

## Abhängigkeit Snapshot

Prek prüft beide Lockdateien, sucht nach privaten Schlüsseln und führt `uv audit --locked` für das Portal oder die Bildverarbeitung aus, wenn sich das jeweilige Manifest oder die Lockdatei ändert. Mit `prek run --all-files` laufen beide Prüfungen. Am 9. Dezember 2026 wurden für 65 Portalpakete und 243 Bildgebungspakete keine bekannten Schwachstellen gemeldet. Die Prüfung meldet auch die Archivierung von LangChain Community, das die arXiv- und PubMed-Konnektoren liefert.

Bei der Prüfung von 47 direkten Abhängigkeiten am 9. Dezember wurden Ultralytics auf 8.4.231 und xmltodict auf 1.1.1 aktualisiert. Flower 1.45.0 setzt eine Starlette-Version unter 1.4 voraus. Deshalb verwendet die Bildverarbeitung die gesperrte Version 1.3.1. Die Linux-CI prüft das Aggregationsprogramm zusätzlich mit govulncheck.

Der Bildgebungsdienst verwendet Python 3.15.2. Compose legt PostgreSQL 19, Qdrant 1.20.3 und Neo4j Community 5.26.35 fest. [Compose](../../compose.knowledge.yaml) · [uv.lock](../../imaging/uv.lock)

<a id="what-remains-the-institutions-responsibility"></a>

## Was bleibt die Verantwortung der Institution

Vor der Verwendung von Patientendaten, Bereitstellung und Registrierung von Produktionsschlüsseln KMS testen Sie die Wiederherstellung mit den eigenen Depotbanken des Instituts, konfigurieren Sie den Zugriff und die Aufbewahrung für Audit-Aufzeichnungen und Telemetrie und validieren Sie jedes Modell für seine vorgesehene Population. Einige wissenschaftliche Empfehlungen haben nur Referenzen auf Familienebene. Die Evidenzkarte identifiziert, was für das spezifische Modell und die Studie überprüft wurde. Cross-Hospital Blinded Evaluation zeichnet Forschungsurteile unabhängig von der Modellfreigabe auf.

Das Governance-Register bildet FAIR, CRA, DORA, NIS2, das AI-Gesetz, das Data Act, das Data Governance Act und die belgischen Gesundheitsdatenverpflichtungen zu verfügbaren Beweismitteln und rechenschaftspflichtigen Entscheidungen ab. Die rechtliche Anwendbarkeit, die betriebliche Abnahme und die klinische Validierung bleiben einsatzspezifisch. [Governance-Register](governance.md) · [Sicherheitsüberprüfung](security-review.md) · [Schlüsseleinziehungsverfahren](medical-records.md)

[Verschlüsselte Aggregation und Schlüsselverwaltung durch drei Kliniken](secure-aggregation.md).

## Was die aktuellen Prüfungen zeigen

| Frage | Nachweis und Grenzen |
| --- | --- |
| Können Einsteiger annotieren? | Chrome prüft Beispiel, assistierte Auswahl, Export und erneutes Öffnen der Maske, Rücknahme und normierte Zählrahmen. Ein DICOM-Test kontrolliert die Orientierung. Annotationen lassen sich lokal speichern. Gemeinsame Fallzuweisung, Mehrklassenrahmen und 3D-Konturen sind noch offen. |
| Können drei Kliniken vertraulich trainieren? | Der Flower-Integrationstest trainiert zwei Runden mit getrennten lokalen synthetischen Bildern. Er prüft identische globale Gewichte, drei Einwilligungen und einen signierten Freigabenachweis. Negativtests erfassen falsche Herkunft, fehlende Prüfer, wiederverwendete Freigaben und abweichende Summen. Die Prüfer gelten als vertrauenswürdig. Klinische Wirksamkeit und Postquanten-Zertifizierung erfordern gesonderte Nachweise. |
| Was prüft der Installer? | Ein lokaler Probelauf richtete eine eigenständige Klinik ein und schloss über HTTPS mit privater CA einen zweiten Worker an. Chrome prüft beide Modi und vier Sprachen. Der Speichertest nutzt einen Test-Schlüsseldienst. Produktiv-DNS, physische Beschleuniger und das reale KMS oder HSM müssen vor Ort geprüft werden. |
| Was belegt eine Literaturempfehlung? | Sie verweist auf Textstellen, bekannte Grenzen und unabhängige Prüfungen. Fehlende Studienangaben und externe Validierungen bleiben als unbekannt sichtbar. PDFs stammen aus zulässigen direkten Quellen. Ein Zitat allein belegt keine Eignung für einen Patienten. |

Im synthetischen Benchmark mit drei Kliniken erkannten die Kontrollen 31 von 48 Vorfällen (64,6 %). Von 48 sauberen Runden lösten 10 einen Fehlalarm aus (20,8 %). Erkannt wurden 19 von 36 unauffälligen und 19 von 24 koordinierten Vorfällen. Diese Gruppen überschneiden sich. Ein erfolgreicher Regressionstest bestätigt das Referenzverhalten. Übersehene Vorfälle und Fehlalarme müssen unabhängig an der vorgesehenen Population untersucht werden.

Der verschlüsselte Transporttest verwendet ein kleines Faltungsnetz über zwei TLS-Runden. Separate Tests trainieren das timm/SMP-Netz und prüfen die Normalisierungspuffer. Jede Klinik muss Laufzeit, Speicherbedarf, Bandbreite und Modellqualität mit dem Modell in voller Größe auf ihrer Hardware messen.

[Annotation](image-annotation.md) · [BGV / Flower](secure-aggregation.md) · [MLflow](observabilite.md) · [FAIR / CRA / DORA / NIS2 / AI Act](governance.md)
