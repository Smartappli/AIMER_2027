<a id="imaging-workshop-guide"></a>

# Handbuch zum Workshop für Bildgebung

[English](../workshop.md) · [Français](../fr/workshop.md) · [Nederlands](../nl/workshop.md) · **Deutsch**

<a id="institutions-departments-and-teams"></a>

## Institutionen, Abteilungen und Teams

Legen Sie auf der öffentlichen Domain unter **Accounts** ein aktives Konto an und öffnen Sie **Website → Institutionen → Add**. Wählen Sie den Typ (Krankenhaus, Forschungszentrum oder Universität) und tragen Sie Namen, Subdomain und Eigentümer ein. Die Kurzbezeichnung `north-hospital` ergibt den Host `north-hospital.localhost` und das Schema `north_hospital`. Für das Worker-Token benötigen Sie den Schemanamen. Die zentrale Verwaltung kann den Einrichtungstyp später ändern. Untergeordnete Teams übernehmen die Änderung und behalten Domains, Mitglieder und Studien. Für bestehende Einrichtungen ist zunächst der Typ Krankenhaus eingestellt.

Eigentümer melden sich auf der Subdomain ihrer Einrichtung an. Dort können sie bestehende Konten zuordnen, Einladungen verschicken, erneut versenden oder zurückziehen und Mitglieder entfernen. Wer mehreren Einrichtungen angehört, erhält je Einrichtung eigene Rechte und Sitzungen. Mitglieder können im wissenschaftlichen Katalog recherchieren. Für das Einreichen und Verfolgen von Aufträgen, den Download der Ergebnisse und die Studienverwaltung benötigen Sie das Eigentümerkonto des jeweiligen Arbeitsbereichs.

1. Melden Sie sich als Eigentümer von `alpha.localhost:8000` an. Fügen Sie den zukünftigen Teambesitzer bei Bedarf der Institution hinzu.
2. Wählen Sie im Dashboard unter den klinischen Abteilungen, Laboren oder Fakultäten die Funktion zum Erstellen eines Teams. Die Kurzbezeichnung `radiology` ergibt `radiology.alpha.localhost:8000`. Andere Einrichtungen können dieselbe Kurzbezeichnung verwenden.
3. Melden Sie sich auf der Teamdomain an, um Mitglieder zu verwalten und Bildgebungsaufträge zu erstellen. Der Eigentümer der Einrichtung kann das Team umbenennen oder die Eigentümerschaft übertragen. Bestehende Aufträge bleiben im ursprünglichen Arbeitsbereich.

<a id="prepare-images-and-annotations"></a>

## Bilder und Annotationen vorbereiten

| Format | Verarbeitungseinheit | Referenz für die binäre Segmentierung |
| --- | --- | --- |
| PNG, nicht pyramidenförmiges TIFF | 2D-Bild | Pixelgenau ausgerichtete Binärmaske |
| DICOM `.dcm` | Einzelbild in Graustufen oder RGB | Maske mit denselben Pixelmaßen |
| NIfTI `.nii` oder `.nii.gz` | Schicht entlang der z-Achse im ursprünglichen Raster | Volumen mit passenden Abmessungen und affiner Transformation |
| OpenSlide-kompatibles SVS oder pyramidenförmiges TIFF | Kachel auf Auflösungsstufe 0 | Maske im selben Raster wie der Objektträgerscan |

Der DICOM-Decoder berücksichtigt die modalitätsspezifische Skalierung und MONOCHROME1. Wandeln Sie Mehrbilddateien und Dateien mit nicht unterstützter Kompression vor dem Upload um. Intensitäten außerhalb des 8-Bit-Bereichs werden pro Bildfeld skaliert. Wenn die Studie ein bestimmtes physikalisches Intensitätsfenster voraussetzt, wenden Sie zuerst ihr Fensterungsprotokoll an. Bild und Maske werden über denselben Dateinamensstamm einander zugeordnet, etwa `scan.dcm` und `scan.png`. Positive Maskenwerte markieren den Vordergrund. Pro Upload sind bis zu 64 Fälle möglich.

<a id="train-a-segmentation-model"></a>

## Segmentierungsmodell trainieren

Wählen Sie im Workshop zuerst die Aufgabe. Jeder Link öffnet das zugehörige Formular. Die Auswahl funktioniert mit der Tastatur und bei deaktiviertem JavaScript. Für die Segmentierung laden Sie Bild-Masken-Paare hoch. Zur Zählung verwenden Sie Bilder oder eine freigeschaltete Orthanc-Quelle. Das lokale Detektortraining erfordert den Namen des registrierten Datensatzes. Das föderierte Training verwendet die lokalen Studiendaten. Lesen Sie bei einer abgelehnten Eingabe die Meldung über den Feldern, korrigieren Sie die angezeigten Einstellungen und wählen Sie benötigte Dateien erneut aus. Die Hinweise an den Feldern und die Rückmeldungen zur Korrektur folgen den Empfehlungen der W3C WAI. [Formularhinweise](https://www.w3.org/WAI/tutorials/forms/instructions/) · [Rückmeldungen](https://www.w3.org/WAI/tutorials/forms/notifications/)

Wählen Sie im **Workshop für Bildgebung** das Segmentierungstraining und geben Sie Bilder, Masken, Encoder, Decoder und Epochenzahl an. Albumentations transformiert Bild und Maske gemeinsam und normalisiert das Bild. SMP erstellt das Netz mit einem timm-Encoder. Das Training verwendet AdamW und binäre Kreuzentropie mit Logits. Die trainierten Parameter können Sie als State Dictionary im safetensors-Format herunterladen. Das Formular bietet die getesteten Trainingsarchitekturen. Im wissenschaftlichen Katalog finden Sie weitere Kandidaten. [timm-Encoder](https://huggingface.co/docs/timm/main/reference/models) · [SMP-Modelle](https://smp.readthedocs.io/en/latest/models.html) · [Gemeinsame Transformation von Bild und Maske](https://albumentations.ai/docs/3-basic-usage/semantic-segmentation/)

<a id="train-and-use-an-instance-counter"></a>

## Modell zur Objektzählung trainieren und anwenden

Der Standort stellt ein vertrauenswürdiges lokales Modell `count.pt` zur Detektion oder Instanzsegmentierung bereit. Dokumentieren Sie Klassen, Konfidenzschwelle, Kacheleinstellungen und Auswertungsprotokoll. Ein Ausgangsmodell für die Detektion lässt sich mit Ultralytics trainieren.

```sh
uv run --locked yolo detect train model=yolo11n.yaml data=/site/annotations/data.yaml pretrained=False
```

Verwenden Sie für Instanzmasken `yolo segment train model=yolo11n-seg.yaml` und Polygonannotationen. Binden Sie den ausgewählten Checkpoint am zuständigen Standort ein. Zum Weitertrainieren im Portal wählen Sie die Funktion zum Trainieren eines Zählmodells und den Namen des lokal annotierten Datensatzes. Fertig trainierte Segmentierungs- und Zählmodelle lassen sich in einer [einrichtungsübergreifenden Studie](federation.md) teilen.

Wählen Sie für die Inferenz die Objektzählung und laden Sie die Bilder hoch. Der Worker unterteilt große Bilder in Kacheln, überträgt die Vorhersagen in das ursprüngliche Koordinatensystem und entfernt doppelte Treffer in überlappenden Bereichen. Die JSON-Ausgabe enthält den Hash des Checkpoints, die Schwellenwerte und die Zählergebnisse je Bild und Ebene sowie Klasse, Konfidenz und Koordinaten der Treffer. Prüfen Sie Fehlalarme und übersehene Objekte anhand unabhängiger Annotationen. [Benchmark zur Objektzählung](benchmark.md)

<a id="follow-a-job"></a>

## Fortschritt eines Auftrags verfolgen

Die Warteschlange der Werkstatt und die Teilnehmerliste einer Studie melden eine unterbrochene Aktualisierung. Die zuletzt empfangenen Daten bleiben sichtbar. Eine zweite Meldung bestätigt die nächste erfolgreiche Aktualisierung. Der Tastaturfokus bleibt auf dem Ergebnislink, solange das Ergebnis in der Liste steht.

Dauert eine Abfrage länger als 30 Sekunden, bricht der Browser sie ab. Die letzten Daten bleiben sichtbar. Im nächsten Zyklus versucht der Browser es erneut. Mit der Pausentaste setzen Sie diese Versuche aus.

Mit **Automatische Aktualisierung pausieren** halten Sie die Ansicht an. Die Aufträge laufen auf dem Server weiter. **Automatische Aktualisierung fortsetzen** ruft sofort den aktuellen Stand ab. Bei deaktiviertem JavaScript laden Sie die Seite neu, um aktuelle Daten zu sehen.

Öffnen Sie den **Auftragsverlauf**, um Aufträge jenseits der letzten 50 zu finden. Filtern Sie nach Aufgabe und Status oder geben Sie die vollständige UUID ein. Jede Zeile zeigt den Einreichungszeitpunkt. Abgeschlossene Aufträge verlinken auf das Ergebnis. Liegt für einen abgeschlossenen oder unter Quarantäne gestellten Auftrag eine Bewertung vor, führt **Validierungsbericht lesen** zur Entscheidung und zu den dokumentierten Gründen im Portal. **Validierungskarte (JSON-LD)** öffnet die strukturierten Daten desselben Auftrags. Die Linktexte unterscheiden die Ziele innerhalb der Auftragszeile. [WCAG 2.2, Linkzweck im Kontext](https://www.w3.org/WAI/WCAG22/Understanding/link-purpose-in-context.html)

Auf der Subdomain, auf der ein Auftrag eingereicht wurde, kann der Eigentümer den Fortschritt im Workshop verfolgen und das fertige Ergebnis abrufen. Während der Berechnung verlängert der Worker die Reservierung für den Auftrag. Läuft sie ab, kann ein Worker den Auftrag mit neuer Versuchskennung und neuem Ausgabeschlüssel übernehmen. Bei einer gemeinsamen Studie sieht jeder Standorteigentümer auch den Fortschritt der anderen Standorte.

Die Fortschrittsanzeige zeigt die verstrichene Zeit sowie die vom Worker gemeldete CPU-Auslastung, den höchsten RAM-Verbrauch, temporären Speicher und Datenübertragungen. Unter **Aktivitäten im Arbeitsbereich** finden Eigentümer im Dashboard das seitenweise abrufbare Aktionsprotokoll. Es enthält erfolgreiche An- und Abmeldungen sowie verweigerte Zugriffe identifizierter Nutzer. [Messgrößen und Umfang des Protokolls](observabilite.md#worker-resources-and-network-traffic)

<a id="search-the-scientific-catalogue"></a>

## Im wissenschaftlichen Katalog recherchieren

In der wissenschaftlichen Beratung kann jedes Mitglied einen medizinischen Avatar für den eigenen Arbeitsbereich wählen und die Antworten lesen oder anhören. [Avatar auswählen und Sprachausgabe nutzen](scientific-avatars.md)

Wählen Sie Aufgabe, Bildformat und bei Bedarf eine Architektur. Die Katalogsuche mit PostgreSQL und Qdrant verknüpft die installierten timm- und SMP-Einträge mit offiziellen Modellkarten, Dokumentation und archivierten Publikationen. Die Verweise unterscheiden Originalarbeiten zur Architektur, Angaben zu Gewichten, Modellfamilien, Modulbibliografien und verwandte Verfahren. Bei CSATv2 verweist der Katalog auf verwandte Frequenzverfahren. Die geprüfte Originalarbeit zu MA-Net erschien bei IEEE. [CSATv2](https://huggingface.co/docs/timm/main/models/csatv2) · [MA-Net](https://ieeexplore.ieee.org/document/9201310)

Wählen Sie für eine erste Suche Segmentierung, lassen Sie das Architekturfeld frei und geben Sie `polyp segmentation` unter **Öffentliche Suchbegriffe für die Forschung** ein. Öffnen Sie eine Studienkarte und folgen Sie einem Textbeleg zur zitierten PDF-Seite. Die Abschnitte für arXiv und PubMed zeigen aktuelle Suchtreffer. Stimmt ein Treffer mit einem Katalogzitat überein, nennt der Katalog auch den Dienst, der ihn gefunden hat. Ein konfigurierter privater Ollama-Server kann Kandidaten anhand der vom Dienst geprüften Zitatkennungen ordnen. Vergleichen Sie die ausgewählten Modelle an unabhängigen Patienten und möglichst auch an Daten einer anderen Klinik. [Suchstatus und Athena-Import](knowledge.md#verify-a-running-search) · [Korpus und Tracing](observabilite.md) · [Metrics Reloaded](https://doi.org/10.1038/s41592-023-02151-z)

So aktualisieren Sie die öffentlichen Referenzen im Verzeichnis `imaging/`.

```sh
uv run --locked python tools/refresh_cards.py
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

[Ein Beispiel annotieren und einen Bereich segmentieren](image-annotation.md).
