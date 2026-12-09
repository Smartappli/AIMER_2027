<a id="imaging-workshop-guide"></a>

# Imaging Workshop Guide

[English](../workshop.md) · [Français](../fr/workshop.md) · [Nederlands](../nl/workshop.md) · **Deutsch**

<a id="institutions-departments-and-teams"></a>

## Institutionen, Abteilungen und Teams

Erstellen Sie auf der Public Domain ein aktives Konto in **Accounts** und öffnen Sie dann **Website → Institutionen → Add**. Wählen Sie **Krankenhaus **, **Forschungszentrum ** oder **Universität ** und geben Sie dessen Namen, Subdomain und Eigentümer ein. Eine Schnecke wie `north-hospital` erzeugt den Host `north-hospital.localhost` und das Schema `north_hospital`. Verwenden Sie den Schemanamen für das Worker-Token. Der Zentralverwalter kann den Institutionstyp später ändern. Seine Teams erben, dass ändern und behalten ihre Domains, Mitglieder und Studien. Bestehende Institutionen beginnen als Krankenhäuser.

Eigentümer melden sich in der Subdomain ihrer Institution an. Sie können bestehende Konten hinzufügen, Einladungen senden, erneut senden und stornieren oder Mitglieder entfernen. Eine Person, die zu mehreren Institutionen gehört, hat in jedem einzelne Berechtigungen und Sitzungen. Mitglieder können den wissenschaftlichen Katalog durchsuchen. Stellenausschreibungen, Fortschritte, Downloads und Studienmanagement erfordern das Besitzerkonto des aktuellen Arbeitsbereichs.

1. Melden Sie sich als Eigentümer von `alpha.localhost:8000` an. Fügen Sie den zukünftigen Teambesitzer bei Bedarf der Institution hinzu.
2. Wählen Sie **Ein Team erstellen** in den klinischen Abteilungen, Labors oder Fakultäten des Dashboards. Eine Schnecke von `radiology` produziert `radiology.alpha.localhost:8000`. Eine andere Institution kann die gleiche Schnecke verwenden.
3. Melden Sie sich in der Teamdomäne an, um seine Mitglieder zu verwalten und Imaging-Jobs zu erstellen. Der Eigentümer der Institution kann das Team umbenennen oder das Eigentum übertragen. Bestehende Jobs bleiben in dem Arbeitsbereich, der sie eingereicht hat.

<a id="prepare-images-and-annotations"></a>

## Bereiten Sie Bilder und Anmerkungen vor

| Format | Verarbeitungseinheit | Bezeichnung der binären Segmentierung |
| --- | --- | --- |
| PNG flach TIFF | 2D-Bild | Angeordnete binäre Maske |
| DICOM `.dcm` | Einfache Graustufen oder RGB Frame | Maske mit gleichen Pixelabmessungen |
| NIfTI `.nii` oder `.nii.gz` | Native-Grid-Scheibe entlang der z-Achse | Volumen mit passender Form und Affinität |
| OpenSlid-kompatibel SVS oder pyramidenförmig TIFF | Fliesen mit Null-Niveau | Zum Gleitraster ausgerichtete Maske |

DICOM Dekodierung gilt Modalität Rescaling und Ehrungen MONOCHROME1. Konvertieren Sie Multiframe-Dateien oder nicht unterstützte komprimierte Codierungen vor dem Hochladen. Intensitäten außerhalb des 8-Bit-Bereichs werden pro Feld skaliert. Bei Studien, die von einem bestimmten physikalischen Fenster abhängen, wenden Sie zuerst das Fensterprotokoll der Studie an. Bilder und Masken nach Dateinamen-Stamm, wie `scan.dcm` und `scan.png`. Positive Maskenwerte stellen den Vordergrund dar. Jeder Upload akzeptiert bis zu 64 Fälle.

<a id="train-a-segmentation-model"></a>

## Trainieren eines Segmentierungsmodells

In **Imaging Workshop** wählen Sie Segmentierungstraining, Bilder, Masken, Encoder, Decoder und Epochenzahl. Albumentations wendet die gleiche räumliche Transformation auf Bild und Maske an und normalisiert das Bild. SMP baut das Netzwerk mit einem timm Encoder auf. Das Training verwendet AdamW und binäre Cross-Entropie mit Logits. Laden Sie das trainierte State Dictionary im safetensors Format herunter. Das Formular bietet die erprobten Trainingsarchitekturen. Der wissenschaftliche Katalog umfasst weitere Kandidaten [Timm-Encoder](https://huggingface.co/docs/timm/main/reference/models) · [SMP-Modelle](https://smp.readthedocs.io/en/latest/models.html) · [Gemeinsame Transformationen](https://albumentations.ai/docs/3-basic-usage/semantic-segmentation/)

<a id="train-and-use-an-instance-counter"></a>

## Trainieren und Verwenden eines Instanzzählers

Ein Site-Betreiber liefert einen vertrauenswürdigen lokalen `count.pt` Detektor oder Instanzsegmenter. Notieren Sie die Klassen, Konfidenzschwelle, Kacheleinstellungen und das Bewertungsprotokoll. Sie können einen lokalen Startdetektor mit Ultralytics trainieren.

```sh
uv run --locked yolo detect train model=yolo11n.yaml data=/site/annotations/data.yaml pretrained=False
```

Zum Beispiel Masken, Verwendung `yolo segment train model=yolo11n-seg.yaml` und Polygon-Annotationen. Befestigen Sie den ausgewählten Kontrollpunkt im richtigen Krankenhaus. Um es über das Portal zu verfeinern, wählen Sie **Zügenzählmodell** und den Namen des kommentierten lokalen Datensatzes. Abgeschlossene Segmentierungs- und Zählmodelle können über ein [Krankenhausübergreifende Untersuchung](federation.md) geteilt werden.

Wählen Sie für die Inferenz **Instance Counting** und laden Sie Bilder hoch. Der Arbeiter kachelt große Bilder, bildet Vorhersagen in das ursprüngliche Koordinatensystem ab und entfernt Duplikate in überlappenden Kacheln. Das JSON Ergebnis zeichnet den Checkpoint Hash, die Schwellenwerte, die Anzahl der Pro-Bilder und pro-Ebenen, Klasse, Konfidenz und Koordinaten auf. Überprüfen Sie falsch positive und verpasste Objekte mit unabhängigen Annotationen. [Benchmark-Zählung](benchmark.md)

<a id="follow-a-job"></a>

## Folge einem Job

Der Besitzer kann den Fortschritt verfolgen und ein abgeschlossenes Ergebnis aus dem Workshop auf der gleichen Subdomain herunterladen. Ein Arbeitnehmer erneuert seinen Mietvertrag während der Berechnung. Nach einem abgelaufenen Leasing kann der Job mit einem neuen Versuchs- und Ausgabeschlüssel erneut beansprucht werden. In einer klinikübergreifenden Studie kann jeder Besitzer auch die teilnehmenden Standorte und ihren Fortschritt sehen.

Die Fortschrittsanzeige umfasst die verstrichene Zeit, CPU, Peak RAM, Scratch-Speicher und gemessene Netzwerkübertragungen, wenn der Mitarbeiter sie meldet. Öffnen Sie die **Workspace-Aktivität** auf dem Dashboard für den fortlaufenden, besitzerspezifischen Verlauf der Benutzeraktionen in diesem Workspace. Es umfasst erfolgreiche Anmeldungen, Anmeldungen und Berechtigungsverweigerungen für identifizierte Benutzer. [Messdefinitionen und Journalumfang](observabilite.md#worker-resources-and-network-traffic)

<a id="search-the-scientific-catalogue"></a>

## Durchsuchen Sie den wissenschaftlichen Katalog

Im wissenschaftlichen Berater kann jedes Mitglied einen medizinischen Avatar für seinen eigenen Arbeitsbereich auswählen, die Antwort anhören oder im Text fortfahren. [Wählen Sie eine Anleitung und verwenden Sie Voice Playback](scientific-avatars.md)

Wählen Sie die Aufgabe, das Bildformat und die optionale Architektur. Ein Hybridkatalog PostgreSQL und Qdrant verbindet installierte timm/SMP Einträge mit offiziellen Modellkarten, Dokumentationen und archivierten Publikationen. Links identifizieren Architekturpapiere, Gewichtskarten, Modellfamilien, Modulbibliographien und verwandte Methoden. CSATv2 hat einen kontextuellen Bezug zu Frequenzmethoden. Das verifizierte Original MA-Net wird veröffentlicht von IEEE [CSATv2](https://huggingface.co/docs/timm/main/models/csatv2) · [MA-Netz](https://ieeexplore.ieee.org/document/9201310)

Wählen Sie für eine erste Suche **Segmentation**, lassen Sie die Architektur leer und geben Sie `polyp segmentation` in **Public research keywords** ein. Öffnen Sie eine Studienkarte und folgen Sie einer Passage zu der zitierten PDF Seite. Die arXiv und PubMed Abschnitte zeigen aktuelle Entdeckungen. In einem passenden Katalogzitierzitat wird der Anbieter benannt, der es auch gefunden hat. Bei der Konfiguration kann ein privater Ollama-Server Kandidaten mithilfe des vom Dienst verifizierten Zitats IDs ordnen. Bewerten Sie die in der engeren Auswahl stehenden Modelle für separate Patienten und, wenn möglich, für Daten eines anderen Krankenhauses. [Suchstatus und Athena Import](knowledge.md#verify-a-running-search) · [Korpus und Rückverfolgung](observabilite.md) · [Metriken Reloaded](https://doi.org/10.1038/s41592-023-02151-z)

Erfrischen Sie die öffentlichen Referenzen aus `imaging/`.

```sh
uv run --locked python tools/refresh_cards.py
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

[Ein Beispiel annotieren und einen Bereich segmentieren](image-annotation.md).
