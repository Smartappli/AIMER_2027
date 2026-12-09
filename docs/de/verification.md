<a id="workshop-verification-and-deployment-status"></a>

# Was wurde geprüft und was muss die Klinik selbst prüfen?

[English](../verification.md) · [Français](../fr/verification.md) · [Nederlands](../nl/verification.md) · **Deutsch**

Dieser Bericht dokumentiert die Prüfungen des europäischen Forschungsworkshops am 8. und 9. Dezember 2026. Alle Benchmarks und Versuche mit drei Kliniken verwendeten synthetische Daten. Die Bestandszahlen beziehen sich auf den damals installierten Katalog.

| Bereich | Was wurde geprüft? |
| --- | --- |
| Einrichtungen und Teams | Die Verwaltung richtet Arbeitsbereiche für Kliniken, Forschungszentren und Universitäten ein. Jede Einrichtung kann Teams eine eigene Subdomain, Leitung, Mitglieder und Zugriffsrechte zuweisen. Django-Tests prüfen in den Kliniken Alpha, Beta und Gamma Einladungen, den Zugriff auf den Fortschritt von Aufträgen, das Aktionsprotokoll und die Zuweisung von Aufgaben an berechtigte Rechenknoten. [Leitfaden für Teams](workshop.md) · [Integrationstests](../../website/test_teams.py) |
| Software und Versionen | Portal und Bildverarbeitung haben jeweils eigene Dateien `pyproject.toml` und `uv.lock`. Auch in GitHub Actions verwendet das Portal Python 3.15 und die Bildverarbeitung 3.15.2. Zum Einsatz kommen Granian ASGI, PostgreSQL 19, RustFS, `django-tenants`, `django-tenant-users` und `tenant-schemas-celery`. [Architektur](architecture.md) · [Lokale Subdomains](exploitation.md) |
| Qualitätsprüfung | Prek prüft die festgelegten Paketversionen und führt Ruff, mypy, djLint und django-upgrade aus. Vor jedem Push laufen die Django-Tests mit coverage.py. Für die Übernahme in `main` müssen prek, die Django-Tests für drei Kliniken sowie die Bildverarbeitungs- und Zähltests erfolgreich sein. Für Zeilen und Verzweigungen gilt jeweils eine Mindestabdeckung von 90 %. Dependabot prüft täglich auf Updates. Zulässige Minor- und Patchupdates können automatisch übernommen werden. [Leitfaden für Beiträge](../../CONTRIBUTING.md) · [Zeitplan](../../.github/dependabot.yml) · [AGPL-3.0](../../LICENSE) |
| Bildverarbeitung und Leistung | Die Tests verarbeiten 2D-Bilder und medizinische Schnittbilder. SMP segmentiert mit einem timm-Encoder. Albumentations transformiert Bild und Maske gemeinsam. Ultralytics zählt einzelne Objekte. Ein separates timm-Modell unterscheidet drei Klassen. Der Benchmark vergleicht Training mit und ohne Augmentation anhand derselben Testbilder. Er erfasst klassenbezogene Ergebnisse, Antwortzeit, Durchsatz und Ressourcenbedarf. [Benchmarks](benchmark.md) · [Orthanc](orthanc.md) |
| Klinikübergreifendes Training | Jede Klinik kann ein gemeinsames Modell lokal trainieren, das Ergebnis behalten, an den nächsten Standort weitergeben oder mit Flower mitteln lassen. Am gRPC-Test nehmen drei Klinikprozesse teil. Vor der Freigabe prüft der Dienst Herkunft, Einfluss der einzelnen Beiträge, Leistung auf unabhängigen Daten und die Rekonstruktion des Gesamtmodells. Verdächtige Beiträge kommen in Quarantäne. Warnungen werden für MLflow erfasst. [Studien verwalten](federation.md) · [Freigabe und Quarantäne](model-validation.md) |
| Ergebnisse verstehen | Übungen und kontextbezogene Hilfe stehen in vier Sprachen bereit. Bei Segmentierung und Klassifikation kann ein Bildbereich verdeckt werden, um seine Wirkung auf das Ergebnis zu messen. Beim Zählen zeigt die Anwendung Position und Konfidenz jedes Treffers. Die klinische Validierung benötigt Daten der vorgesehenen Patientengruppen, Geräte und externen Standorte. [Übungen und Validierung](model-validation.md) |
| Literaturrecherche | PostgreSQL speichert Katalogeinträge, zitierte Textstellen und OMOP-Begriffe. Qdrant sucht ähnliche Passagen, Neo4j bildet Beziehungen zwischen Begriffen und Studien ab. Eine Suche nach „polyp segmentation“ ergab acht Katalogtreffer, vier arXiv- und vier PubMed-Treffer. Beide blind verglichenen Ranglisten enthielten je drei Modellkandidaten. Quellen, beteiligte Agenten und Prüfschritte sind einsehbar. [Suche und Auswertung](knowledge.md) |
| Artikel und Evidenz | Der geprüfte Katalog mit timm 1.0.32 enthält 3.510 Modelleinträge und 231 Literaturangaben in den Quelldateien. Mit dem zusätzlichen Artikel aus den Evidenzkarten enthält PostgreSQL 232 Publikationen. Jeder Eintrag hat eine Quelle. Sie kann auch eine Modellfamilie, eine Variante der Gewichte oder eine Bewertungsmethode beschreiben. TinyNeXt verweist auf die DOI des Verlags. Sieben geprüfte Evidenzkarten behandeln vier Modelle und fünf Artikel. Population, Annotationen, Messwerte und externe Validierung sind erfasst, soweit die jeweilige Studie sie nennt. Für die übrigen Modelle steht die studienbezogene Prüfung aus. [Literaturangaben aktualisieren](knowledge.md#updating-the-timm-bibliography) · [Verblindete Bewertung](knowledge.md#three-hospital-blinded-evaluation) |
| Medizinischer Wortschatz | Der geprüfte Athena-Import enthält 6.475.446 OMOP-Konzepte und das SNOMED-Vokabular. Jede Einrichtung verwaltet ihre Lizenzen selbst. Die veröffentlichten Testdaten sind synthetisch. [Import und Prüfung](knowledge.md) |
| Überwachung und Schlüsselverwaltung | Die Verantwortlichen sehen den Ressourcenverbrauch und protokollierte Benutzeraktionen in ihrem Arbeitsbereich. Automatisierte Tests prüfen MLflow und Langfuse. Beim lokalen Suchtest waren Langfuse und die Textgenerierung ausgeschaltet. Für medizinische Dokumente verwendet die Anwendung AES-256-GCM, ML-KEM-768, HKDF-SHA-384 und ML-DSA-65. Ein Test-Schlüsseldienst prüft Manipulationserkennung, Trennung der Arbeitsbereiche, Schlüsselwechsel, Widerruf und Wiederherstellung. [Überwachung](observabilite.md) · [Verschlüsselung und Signaturen](architecture.md#how-medical-records-are-encrypted-and-signed) |

Die Integrationstests für private Wissensdatenbanken prüfen den Zugriff einzelner Personen und Gruppen in drei Kliniken. Sie kontrollieren den Entzug einer Mitgliedschaft, die Zugriffsfilter in PostgreSQL und Qdrant, die Genauigkeit von Zitaten und das Suchverhalten bei einem Ausfall von Qdrant. [Private Wissensdatenbanken](knowledge.md#workspace-knowledge-bases)

<a id="dependency-snapshot"></a>

## Geprüfte Versionen und Abhängigkeiten

Prek prüft beide Lockdateien, sucht nach privaten Schlüsseln und führt `uv audit --locked` für das Portal oder die Bildverarbeitung aus, wenn sich das jeweilige Manifest oder die Lockdatei ändert. Mit `prek run --all-files` laufen beide Prüfungen. Am 9. Dezember 2026 wurden für 65 Portalpakete und 246 Bildgebungspakete keine bekannten Schwachstellen gemeldet. Die Prüfung meldet auch die Archivierung von LangChain Community, das die arXiv- und PubMed-Konnektoren liefert.

Bei der Prüfung von 47 direkten Abhängigkeiten am 9. Dezember wurden Ultralytics auf 8.4.231 und xmltodict auf 1.1.1 aktualisiert. Flower 1.46.0 setzt eine Starlette-Version unter 1.4 voraus. Deshalb verwendet die Bildverarbeitung die gesperrte Version 1.3.1. Die Linux-CI prüft das Aggregationsprogramm zusätzlich mit govulncheck.

Der Bildgebungsdienst verwendet Python 3.15.2. Compose legt PostgreSQL 19, Qdrant 1.20.3 und Neo4j Community 5.26.35 fest. [Compose](../../compose.knowledge.yaml) · [uv.lock](../../imaging/uv.lock)

<a id="what-remains-the-institutions-responsibility"></a>

## Was muss die Einrichtung selbst prüfen?

Vor dem Einsatz mit Patientendaten muss die Einrichtung eigene Produktionsschlüssel registrieren und deren Wiederherstellung mit den zuständigen Personen erproben. Sie legt Zugriffsrechte und Aufbewahrungsfristen für Protokolle fest und validiert jedes Modell für die vorgesehene Patientengruppe. Die Evidenzkarte beschreibt die Befunde zum jeweiligen Modell und zur Studie. Die drei Kliniken können Empfehlungen unabhängig von der Modellfreigabe verblindet bewerten.

Das Governance-Register verknüpft FAIR, CRA, DORA, NIS2, AI Act, Data Act, Data Governance Act und die belgischen Vorgaben für Gesundheitsdaten mit Nachweisen und Zuständigkeiten. Jede Einrichtung klärt, welche Vorgaben für ihren Einsatz gelten und wer die Inbetriebnahme freigibt. [Governance-Register](governance.md) · [Sicherheitsprüfung](security-review.md) · [Schlüsselwiederherstellung](medical-records.md)

[Verschlüsselte Aggregation und Schlüsselverwaltung durch drei Kliniken](secure-aggregation.md).

## Was die aktuellen Prüfungen zeigen

| Frage | Nachweis und Grenzen |
| --- | --- |
| Können Einsteiger annotieren? | Chrome prüft Beispiel, assistierte Auswahl, Export und erneutes Öffnen der Maske, Rücknahme und normierte Zählrahmen. Ein DICOM-Test kontrolliert die Orientierung. Annotationen lassen sich lokal speichern. Gemeinsame Fallzuweisung, Mehrklassenrahmen und 3D-Konturen sind noch offen. |
| Können drei Kliniken vertraulich trainieren? | Der Flower-Integrationstest trainiert zwei Runden mit getrennten lokalen synthetischen Bildern. Er prüft identische globale Gewichte, drei Einwilligungen und einen signierten Freigabenachweis. Negativtests erfassen falsche Herkunft, fehlende Prüfer, wiederverwendete Freigaben und abweichende Summen. Die Prüfer gelten als vertrauenswürdig. Klinische Wirksamkeit und Postquanten-Zertifizierung erfordern gesonderte Nachweise. |
| Was prüft der Installer? | Ein lokaler Probelauf richtete eine eigenständige Klinik ein und schloss über HTTPS mit privater CA einen zweiten Worker an. Chrome prüft beide Modi und vier Sprachen. Der Speichertest nutzt einen Test-Schlüsseldienst. Produktiv-DNS, physische Beschleuniger und das reale KMS oder HSM müssen vor Ort geprüft werden. |
| Was belegt eine Literaturempfehlung? | Sie verweist auf Textstellen, bekannte Grenzen und unabhängige Prüfungen. Fehlende Studienangaben und externe Validierungen bleiben als unbekannt sichtbar. PDFs stammen aus zulässigen direkten Quellen. Ein Zitat allein belegt keine Eignung für einen Patienten. |

Im synthetischen Benchmark mit drei Kliniken erkannten die Kontrollen 31 von 48 Vorfällen (64,6 %). Von 48 sauberen Runden lösten 10 einen Fehlalarm aus (20,8 %). Erkannt wurden 19 von 36 unauffälligen und 19 von 24 koordinierten Vorfällen. Diese Gruppen überschneiden sich. Ein erfolgreicher Regressionstest bestätigt das Referenzverhalten. Übersehene Vorfälle und Fehlalarme müssen unabhängig an der vorgesehenen Population untersucht werden.

Der Transporttest verwendet ein kleines Netz für zwei Runden über TLS. In einem separaten lokalen Versuch trainierten drei Standorte ein vollständiges SMP U-Net mit einem timm-ResNet-18-Encoder auf unterschiedlichen synthetischen Bildern. Nach Begrenzung betrugen die Gewichte 2, 3 und 5. Alle 14.328.209 Werte der entschlüsselten gewichteten Summe stimmten exakt mit der unabhängigen Festkommaberechnung überein. Jeder verschlüsselte Beitrag belegte 917.504.008 Byte (rund 917,5 MB). Jede Klinik muss Übertragungszeiten und Ressourcenverbrauch auf der eigenen Infrastruktur messen und das Modell für die vorgesehene Patientengruppe validieren.

Die Tests erfassen auch vier Fehler, die auf der Oberfläche leicht übersehen werden. Nach Ablauf einer Reservierung kehrt der Trainingsauftrag in die Warteschlange zurück. Fällt der öffentliche Katalog aus, meldet der Dienst einen HTTP-Fehler. Eine verfügbare private Suche kann weiterhin Ergebnisse liefern. Bei einer Frage zu Geschwüren in der Koloskopie bleiben Literaturtreffer sichtbar, ohne dass eine Polypenstudie als Beleg für eine Modellempfehlung dient. Eine ungültige Signatur einer Klinik sperrt die Freigabe. Bei einem MLflow-Ausfall speichert der Prüfdienst die Warnung und übermittelt sie nach der Wiederherstellung.

[Annotation](image-annotation.md) · [BGV / Flower](secure-aggregation.md) · [MLflow](observabilite.md) · [FAIR / CRA / DORA / NIS2 / AI Act](governance.md)
