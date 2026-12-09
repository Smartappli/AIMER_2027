<a id="train-across-hospitals"></a>

# Zug quer durch Krankenhäuser

[English](../federation.md) · [Français](../fr/federation.md) · [Nederlands](../nl/federation.md) · **Deutsch**

Der Workshop bietet unabhängige Feinabstimmung, sukzessive Schulungen und Flower föderierte Mittelwertbildung. Jeder Eigentümer genehmigt lokale Schulungen. Der Site Worker liest Anmerkungen aus seinem eigenen Mounted Directory.

Das [Architekturführer](architecture.md#cross-institution-training-and-release) bildet die Rollen des Portals, der Site-Mitarbeiter und der drei unabhängigen Modellbewerter ab.

<a id="start-a-cross-hospital-study"></a>

## Starten Sie eine Cross-Hospital-Studie

1. Trainieren Sie ein Segmentierungs- oder Zählmodell im Imaging Workshop. Ein abgeschlossener föderierter Segmentierungslauf kann auch das Startmodell sein. Ein Zählbericht enthält Erkennungen und kann nicht als Kontrollpunkt dienen.
2. Öffnen Sie unter **Einrichtungsübergreifende Studien** das Formular zum Teilen eines trainierten Modells. Wählen Sie Ausgangsmodell, Trainingsmodus und Schutzprofil. Geben Sie die Domains der teilnehmenden Kliniken, Forschungszentren, Universitäten oder Teams in der vorgesehenen Reihenfolge ein. Das Portal legt eine private, schreibgeschützte Kopie der Modellgewichte an.
3. Jeder Teilnehmer meldet sich in der eingeladenen Subdomain an und öffnet die Studie. Sein Besitzer gibt den Namen eines vorbereiteten lokalen Datensatzes und die Anzahl der Epochen ein. Die Studienseite zeigt den Fortschritt jeder Site. Eine fehlgeschlagene phase kann vom besitzer dieser website erneut versucht werden.

Klappen Sie den Vergleich auf, um die Ergebnisse für dieselben 20 synthetischen Testreihen zu sehen. V2 erkannte 719 von 960 Vorfällen und löste in 960 unbelasteten Runden 118 Fehlalarme aus. V3 erkannte 700 Vorfälle bei 84 Fehlalarmen. Das Profil gilt für alle Teilnehmenden und Runden. Die Studienleitung kann es bis zum ersten Trainingsauftrag ändern. Bestehende Studien behalten ihre bisherigen Regeln, sofern die Studienleitung vor Trainingsbeginn kein Profil auswählt. Jede Klinik muss die ausgewählten Regeln vor der Validierung des Ausgangsmodells genehmigen. [Profile einrichten](model-validation.md#study-poisoning-profiles) · [Benchmark](benchmark.md#three-hospital-poisoning-detection)

| Modus | Startgewichte an Stelle B | Startgewichte an Stelle C | Wer kann das Ergebnis herunterladen |
| --- | --- | --- | --- |
| Einzelversionen | A ursprünglicher Kontrollpunkt | Derselbe ursprüngliche Checkpoint | Jeder Besitzer lädt seine eigene Version herunter und kann diese explizit in einer neuen Studie teilen. |
| Aufeinander folgendes gemeinsames Modell | A ursprünglicher Kontrollpunkt | Vollständige Version von B | Der Absender und die eingeladenen Seiten können den letzten gemeinsamen Checkpoint nach der letzten Phase herunterladen. |
| Flower föderierte Mittelwertbildung | Der Seed in Runde eins, dann das vorherige Aggregat | Die Anfangsgewichte der gleichen Runde | Der Absender und die Teilnehmer laden das gemeinsame Modell nach den angeforderten Runden herunter. |

Für eine lokale Demonstration kann das Portal den Mittelwert von Modelldateien berechnen. Der organisierende Rechenknoten kann dabei die einzelnen Beiträge lesen. Wählen Sie für eine vertrauliche Zusammenarbeit **Föderiertes Training** und registrieren Sie drei unabhängige Prüfstellen. [Verschlüsselte Aggregation](secure-aggregation.md)

Der Organisator kann das Modell, den Modus, die Teilnehmer und die Reihenfolge vor Beginn des Trainings bearbeiten. Eingeladene können eine ausstehende Einladung ablehnen. Das Abbrechen einer Studie widerruft Warteschlangen und laufende Jobs und verhindert neue Schulungen. Die Studienseite aktualisiert den Fortschritt für jede Site. Mitarbeiter mit Erlaubnis können Studien durchsuchen, Teilnehmer inspizieren und ausgewählte Studien in der zentralen Django-Administration absagen.

Ein Krankenhausangestellter kann Uploads verarbeiten, die von seinen Abteilungen eingereicht werden. Ein Team, das auf einem gemounteten Datensatz trainiert, benötigt einen eigenen Worker, ein eigenes Token und ein eigenes Mount. In diesen Studien werden nur Modelltensoren ausgetauscht. Die signierte Eingabe URL gewährt dem zugewiesenen Arbeiter Zugang zum ausgewählten Checkpoint. Die Bilder, Anmerkungen, das Fallmanifest und der private Job-Download des Quellkrankenhauses bleiben eingeschränkt.

<a id="prepare-a-dataset-at-each-participating-site"></a>

## Bereiten Sie einen Datensatz an jedem teilnehmenden Standort vor

<a id="reserve-a-training-device"></a>

### Reservieren Sie ein Trainingsgerät

Der Eigentümer wählt **Automatic **, **CPU**, **GPU** oder **NPU** in der Imaging-Werkstatt oder bei der Registrierung einer Website aus. Jedes Krankenhaus kann seine eigene Wahl für die gleiche Studie treffen. Spätere Flower Runden behalten die Wahl der Website. Öffnen Sie die **Rechenkapazität** in der Imaging-Werkstatt, um die lokale Warteschlange, die Ausführung von Aufträgen und die von autorisierten Mitarbeitern gemeldeten Geräte zu sehen. Eine Abteilung kann auch die gemeinsame Kapazität ihrer Mutterinstitution für Uploads sehen.

Die automatische Auswahl bevorzugt einen kostenlosen Trainingsbeschleuniger mit dem am häufigsten gemeldeten freien Speicher. Ein CPU-only Knoten liefert automatisches Training für einen im Leerlauf beschleunigten Knoten am gleichen Standort. Ein Host, dessen Beschleuniger beschäftigt sind, hält das automatische Training in der Warteschlange. Explizite GPU oder NPU Anforderungen warten, bis diese Klasse von Trainingsgeräten verfügbar ist. Der Scheduler nimmt den ältesten förderfähigen Job an. Eine unbefriedigte Anfrage lässt kompatible Jobs hinter sich. Zählberichte und Checkpoint-Aggregation haben einen separaten CPU Slot.

Der Worker entdeckt CUDA und ROCm GPUs, Intel XPU GPUs, Apple Metal GPUs und Ascend NPUs über seine PyTorch-Laufzeiten. Intel OpenVINO NPUs sind für Inferenz aufgeführt. Unter Windows und Linux hat ein Gerät, das nur durch seinen Treiber sichtbar ist, einen separaten Status im Inventar. Der Worker startet einen isolierten Prozess pro Trainingsplatz, bis zum Prozess CPU zählen und `WORKER_MAX_JOBS` (Standard 8). `WORKER_MIN_FREE_MIB` ist standardmäßig 512 und gilt, wenn das Backend freien Speicher meldet. Tatsächliches Modell, Chargen- und Eingabeabmessungen bestimmen den erforderlichen Speicher [PyTorch CUDA](https://docs.pytorch.org/docs/stable/cuda.html) · [Intel XPU](https://docs.pytorch.org/docs/stable/notes/xpu.html) · [Apfelmetall](https://docs.pytorch.org/docs/stable/notes/mps.html) · [Ascend PyTorch](https://github.com/Ascend/pytorch) · [OpenVINO NPU](https://docs.openvino.ai/2026/openvino-workflow/running-inference/inference-devices-and-modes/npu-device.html)

Die Standard-Linux- und Windows-Umgebungen verwenden die gesperrten CPU Räder. Um die Beschleunigung für einen Docker-Arbeiter zu ermöglichen, installieren Sie den passenden Hosttreiber, legen nur die Geräte dieses Krankenhauses frei und bauen Sie den Arbeiter mit seiner PyTorch-Verteilung auf. Zum Beispiel setzen `ALPHA_TORCH_ACCELERATOR=cu134` für NVIDIA CUDA oder `xpu` für Intel und rekonstruieren `alpha-worker`. Das Bild installiert die Beschleunigervarianten der PyTorch- und Fackelvision-Versionen des Projekts aus dem offiziellen Radindex. Bei nativen Installationen wird das passende Radpaar in der Arbeitsumgebung angewendet. Eine Ascend-Installation erfordert auch eine kompatible CANN Laufzeit und PyTorch-Erweiterung. [Radkennzahl des Abfackels](https://download.pytorch.org/whl/)

Ein Beispiel Compose override für einen NVIDIA Host ordnet GPU 0 Alpha zu.

```yaml
services:
  alpha-worker:
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              device_ids: ["0"]
              capabilities: [gpu]
```

Für Intel unter Linux, übergeben Sie den Render-Knoten der Site durch Compose `devices`, zum Beispiel `/dev/dri/renderD128:/dev/dri/renderD128`, mit der Erlaubnis, ihn zu öffnen. Verwenden Sie einen eindeutigen `WORKER_NODE_ID` für jeden physischen Knoten im Pool einer Site. Worker-Prozesse, die sich einen Gerätenamensraum teilen, verwenden denselben Knoten ID. Weisen Sie disjunkte physische Geräte zu, um Krankenhäuser zu trennen, und halten Sie die Ordnung des sichtbaren Geräts über Repliken hinweg stabil. Überprüfen Sie nach dem Start eines Mitarbeiters den Trainingsstatus des Geräts in **Rechenkapazität**. [GPU-Reservierungen zusammenstellen](https://docs.docker.com/compose/how-tos/gpu-support/) · [Ressourcenmetriken](observabilite.md#worker-resources-and-network-traffic)

Um eine beschleunigte Installation mit einem synthetischen Bild zu überprüfen, das `AIMER_TEST_TRAIN_DEVICE` auf einen vom Arbeiter angezeigten Identifikator gesetzt wird, wie `xpu:0`. Ab `imaging/` laufen `python -m unittest discover -s tests -p test_worker.py` in dieser Umgebung. Der Segmentierungstest trainiert ein timm/SMP Modell und öffnet seinen gespeicherten Checkpoint.

Auf dem Windows-Verifizierungshost trainierte PyTorch 2.15.0+xpu ein SMP U-Net mit einem timm ResNet-18 Encoder für eine Epoche auf zwei synthetischen 128 × 128 Bildern. Der Intel Arc 140T meldete eine Spitzenzuweisung von 277.84 MiB. OpenVINO 2026.5 entdeckte auch den Intel AI Boost NPU und führte eine separate Prüfung der synthetischen Inferenz durch. Der Workshop präsentiert das NPU nur als Inferenz.

<a id="mount-the-local-training-data"></a>

### Montage der lokalen Trainingsdaten

Montieren Sie eine private Dataset-Root und setzen `SITE_DATASETS_DIR` auf diesen Worker. Compose verwendet `/site/datasets`. Ein Besitzer, der eintritt `histology` auswählt `/site/datasets/histology/`. Jedes Krankenhaus kann einen anderen lokalen Namen verwenden.

Für timm/SMP Segmentierung, legen Sie diese `manifest.json` in das ausgewählte Verzeichnis. Verwenden Sie Pfade relativ zu diesem Verzeichnis.

```json
{"cases": [{"image": "images/field-01.png", "mask": "masks/field-01.png"}]}
```

Zur Ultralytics-Erkennung oder Instanzsegmentierung `data.yaml`, ein Bildverzeichnis und die entsprechenden YOLO Textbeschriftungen angeben. Verwenden Sie Begrenzungsboxen für die Erkennung und Polygone zum Beispiel Segmentierung. Der Trainings-Split und die Klassenreihenfolge müssen mit der vertrauenswürdigen Detektorarchitektur des Standorts in `COUNT_WEIGHTS` übereinstimmen. Sites tauschen safetensors Checkpoints aus. Konstruieren Sie das Modell aus der lokalen vertrauenswürdigen Vorlage.

```yaml
train: images/train
names: [cell, marker]
```

Legen Sie die Bilder in `images/train/` und ihre Beschriftungen in `labels/train/`. Im Workshop erzeugt das **Zügenzählmodell** einen gemeinsam nutzbaren Checkpoint aus diesem Datensatz. `COUNT_TRAIN_SIZE` setzt die lokale Trainingsauflösung und -standards auf 640 Pixel.

<a id="standalone-flower-grpc-deployment"></a>

## Eigenständiger Flower gRPC-Einsatz

Jede Klinik trainiert ein U-Net von SMP mit einem ResNet-18-Encoder von timm auf eigenen Bildern. In einer verschlüsselten Studie prüfen die befugten Stellen die drei vorgeschlagenen Modelle. Die Koordination erhält verschlüsselte Beiträge und die für die Mittelung erforderlichen Angaben. Alle drei Kliniken müssen das Ergebnis freigeben. Jeder Rechenknoten speichert dasselbe freigegebene Modell.

Bereiten Sie einen privaten `manifest.json` in `FEDERATION_DATA_DIR` an jedem Standort vor. Zusammensetzen von Halterungen `sites/alpha/federation/`, `sites/beta/federation/` und `sites/gamma/federation/` an ihren jeweiligen Arbeitern. Geben Sie den gemeinsamen Studienbezeichner an.

```json
{
  "study": "segmentation-pilot",
  "cases": [{"image": "images/slice-001.png", "mask": "masks/slice-001.png"}]
}
```

Starten Sie den Koordinator für diese Studie.

```sh
docker compose --profile federation up -d flower
```

Jede verantwortliche Person öffnet **Föderiertes Training**, wählt `resnet18 / unet`, trägt die Zahl der lokalen Epochen ein und lässt das Uploadfeld leer. Es müssen genau drei Kliniken teilnehmen. Stellen Sie `FLOWER_ROUNDS` auf die im Studienregister vereinbarte Rundenzahl ein. Jede neue Runde beginnt mit dem freigegebenen gemeinsamen Modell.

Ein Klinikbetrieb erfordert TLS und ein vertrauenswürdiges Teilnehmerregister. Für eine isolierte Demonstration mit synthetischen Daten kann die Administration Beiträge im Klartext mit `FLOWER_DEMO_INSECURE=1` ausdrücklich aktivieren. Setzen Sie `FLOWER_CA` bei den Workern sowie `FLOWER_CA`, `FLOWER_CERT`, `FLOWER_KEY` bei der Koordination. `FLOWER_ADDRESS` ist das Ziel der Worker und `FLOWER_LISTEN` die lokale Bindeadresse. [Verschlüsselte Aggregation und Schlüsselverwaltung durch drei Kliniken](secure-aggregation.md).

Der Transporttest führt einen echten gRPC-Koordinator und drei Krankenhausprozesse im Loopback durch. Es überprüft, ob Alpha, Beta und Gamma jeweils ein lokales Training abschließen und identische Gesamtgewichte erhalten. Ab `imaging/` laufen `uv run --locked python -m unittest discover -s tests -p test_federation_transport.py`.
