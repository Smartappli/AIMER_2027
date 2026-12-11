<a id="train-across-hospitals"></a>

# Bildgebungsmodelle gemeinsam an mehreren Kliniken trainieren

[English](../federation.md) · [Français](../fr/federation.md) · [Nederlands](../nl/federation.md) · **Deutsch**

Der Workshop unterstützt die unabhängige Feinabstimmung, das sequenzielle Training und die föderierte Mittelung mit Flower. Der Eigentümer jedes Standorts gibt das lokale Training frei. Der Worker liest die Annotationen aus dem am Standort eingebundenen Verzeichnis.

Wie Portal, lokale Worker und drei unabhängige Prüfstellen zusammenarbeiten, erläutert die Architekturübersicht. [Standortübergreifendes Training und Freigabe](architecture.md#cross-institution-training-and-release)

<a id="start-a-cross-hospital-study"></a>

## Standortübergreifende Studie starten

1. Trainieren Sie im Workshop für Bildgebung ein Segmentierungs- oder Zählmodell. Auch das Ergebnis eines abgeschlossenen föderierten Segmentierungstrainings kann als Ausgangsmodell dienen. Ein Zählbericht enthält die erkannten Objekte. Für das Training benötigen Sie den Modell-Checkpoint.
2. Öffnen Sie unter **Einrichtungsübergreifende Studien** das Formular zum Teilen eines trainierten Modells. Wählen Sie Ausgangsmodell, Trainingsmodus und Schutzprofil. Geben Sie die Domains der teilnehmenden Kliniken, Forschungszentren, Universitäten oder Teams in der vorgesehenen Reihenfolge ein. Das Portal legt eine private, schreibgeschützte Kopie der Modellgewichte an.
3. Die Teilnehmenden melden sich auf der eingeladenen Subdomain an und öffnen die Studie. Der Eigentümer des jeweiligen Arbeitsbereichs trägt den Namen des vorbereiteten lokalen Datensatzes und die Zahl der Epochen ein. Die Studienseite zeigt den Fortschritt aller Standorte. Schlägt eine Phase fehl, kann der zuständige Standorteigentümer sie erneut starten.

Klappen Sie den Vergleich auf, um die Ergebnisse für dieselben 20 synthetischen Testreihen zu sehen. V2 erkannte 719 von 960 Vorfällen und löste in 960 unbelasteten Runden 118 Fehlalarme aus. V3 erkannte 700 Vorfälle bei 84 Fehlalarmen. Das Profil gilt für alle Teilnehmenden und Runden. Die Studienleitung kann es bis zum ersten Trainingsauftrag ändern. Bestehende Studien behalten ihre bisherigen Regeln, sofern die Studienleitung vor Trainingsbeginn kein Profil auswählt. Jede Klinik muss die ausgewählten Regeln vor der Validierung des Ausgangsmodells genehmigen. [Profile einrichten](model-validation.md#study-poisoning-profiles) · [Benchmark](benchmark.md#three-hospital-poisoning-detection)

| Modus | Startgewichte an Standort B | Startgewichte an Standort C | Wer kann das Ergebnis herunterladen? |
| --- | --- | --- | --- |
| Unabhängige Anpassung | Ursprünglicher Checkpoint von A | Derselbe ursprüngliche Checkpoint | Jeder Eigentümer kann seine eigene Version herunterladen und ausdrücklich für eine neue Studie freigeben. |
| Sequenzielles Training | Ursprünglicher Checkpoint von A | Fertige Version von B | Initiator und eingeladene Standorte erhalten nach Abschluss der letzten Phase den gemeinsamen Checkpoint. |
| Föderierte Mittelung mit Flower | Ausgangsmodell in Runde eins, danach das Aggregat der Vorrunde | Dieselben Startgewichte wie an Standort B in dieser Runde | Initiator und Teilnehmende erhalten das gemeinsame Modell nach der festgelegten Anzahl von Runden. |

Im **Beitragsverlauf** sehen Sie für jeden erfassten Trainings- oder Aggregationsauftrag die zuständige Einrichtung und den aktuellen Status. Beim sequenziellen Training folgen die Schritte der Reihenfolge der Einladungen. In einer Flower-Studie zeigt jede Runde die lokalen Trainingsaufträge und anschließend den Aggregationsauftrag, sobald dieser angelegt wurde. Diese Unterscheidung entspricht den lokalen Aktualisierungen und der wiederholten Mittelung bei McMahan und Kollegen. Ein erneuter Versuch aktualisiert dieselbe Zeile. Die zuständigen Standorteigentümer können die Validierungskarte öffnen, sobald für das fertige oder unter Quarantäne gestellte Modell ein Bericht vorliegt. [McMahan et al., AISTATS 2017](https://proceedings.mlr.press/v54/mcmahan17a.html)

Für eine lokale Demonstration kann das Portal den Mittelwert von Modelldateien berechnen. Der organisierende Rechenknoten kann dabei die einzelnen Beiträge lesen. Wählen Sie für eine vertrauliche Zusammenarbeit **Föderiertes Training** und registrieren Sie drei unabhängige Prüfstellen. [Verschlüsselte Aggregation](secure-aggregation.md)

Vor dem ersten Training kann die Studienleitung Modell, Modus, Teilnehmende und Reihenfolge ändern. Eingeladene Standorte können eine offene Einladung ablehnen. Beim Abbruch einer Studie werden wartende und laufende Aufträge widerrufen und weitere Trainingsläufe gesperrt. Die Studienseite zeigt den Fortschritt pro Standort. Berechtigte Mitarbeitende können Studien in der zentralen Django-Verwaltung einsehen, Teilnehmende prüfen und ausgewählte Studien abbrechen.

Der Worker einer Klinik kann Uploads ihrer Abteilungen verarbeiten. Für lokal eingebundene Trainingsdaten benötigt das Team einen eigenen Worker, ein eigenes Token und eine eigene Verzeichniseinbindung. Die Standorte tauschen in diesen Studien ausschließlich Modelltensoren aus. Über die signierte Eingabe-URL kann der zugewiesene Worker den ausgewählten Checkpoint abrufen. Für Bilder, Annotationen, Fallmanifest und privaten Auftragsdownload der Ursprungsklinik gelten weiterhin die jeweiligen Zugriffsbeschränkungen.

<a id="prepare-a-dataset-at-each-participating-site"></a>

## Datensätze an den teilnehmenden Standorten vorbereiten

<a id="reserve-a-training-device"></a>

### Trainingsgerät reservieren

Im Workshop für Bildgebung oder bei der Anmeldung eines Standorts zur Studie wählt der Eigentümer **Automatisch**, **CPU**, **GPU** oder **NPU**. Jede Klinik kann für dieselbe Studie ein anderes Gerät wählen. Die Wahl bleibt für spätere Flower-Runden erhalten. Unter **Rechenkapazität** sehen Sie die lokale Warteschlange, laufende Aufträge und die von berechtigten Workern gemeldeten Geräte. Abteilungen sehen auch gemeinsam nutzbare Kapazitäten ihrer Einrichtung für Uploads.

Die automatische Auswahl bevorzugt einen verfügbaren Beschleuniger mit möglichst viel gemeldetem freien Speicher. Ist am selben Standort ein Beschleuniger frei, überlässt ihm ein reiner CPU-Knoten das automatische Training. Sind die Beschleuniger eines Hosts belegt, bleibt das automatische Training dort in der Warteschlange. Explizite GPU- oder NPU-Anfragen warten auf ein passendes Gerät. Der Scheduler übernimmt den ältesten ausführbaren Auftrag. Aufträge für andere freie Geräte können also auch dann starten, wenn eine ältere Anfrage noch wartet. Für Zählberichte und Checkpoint-Aggregation steht ein eigener CPU-Platz zur Verfügung.

Der Worker erkennt über PyTorch CUDA- und ROCm-GPUs, Intel-XPU-GPUs, Apple-Metal-GPUs und Ascend-NPUs. Intel-OpenVINO-NPUs werden für die Inferenz angezeigt. Geräte, die unter Windows oder Linux nur über den Treiber sichtbar sind, erhalten im Inventar einen eigenen Status. Der Worker startet einen isolierten Prozess je Trainingsplatz, begrenzt durch die für den Prozess verfügbare CPU-Anzahl und `WORKER_MAX_JOBS` (Standardwert 8). Meldet das Backend freien Speicher, gilt `WORKER_MIN_FREE_MIB` (Standardwert 512). Der tatsächliche Speicherbedarf hängt von Modell, Batchgröße und Eingabeabmessungen ab. [PyTorch CUDA](https://docs.pytorch.org/docs/stable/cuda.html) · [Intel XPU](https://docs.pytorch.org/docs/stable/notes/xpu.html) · [Apple Metal](https://docs.pytorch.org/docs/stable/notes/mps.html) · [Ascend PyTorch](https://github.com/Ascend/pytorch) · [OpenVINO NPU](https://docs.openvino.ai/2026/openvino-workflow/running-inference/inference-devices-and-modes/npu-device.html)

Die Standardumgebungen für Linux und Windows enthalten die festgelegten CPU-Pakete. Für beschleunigtes Training mit Docker installieren Sie zunächst den passenden Hosttreiber und geben dem Worker nur die Geräte der jeweiligen Klinik frei. Bauen Sie ihn anschließend mit der passenden PyTorch-Variante neu. Setzen Sie beispielsweise `ALPHA_TORCH_ACCELERATOR=cu134` für NVIDIA CUDA oder `xpu` für Intel und bauen Sie `alpha-worker` neu. Das Image installiert die zum Projekt passenden PyTorch- und torchvision-Pakete aus dem offiziellen Wheel-Index. Bei einer nativen Installation wird das passende Paketpaar in der Worker-Umgebung installiert. Ascend benötigt zusätzlich eine kompatible CANN-Laufzeit und eine PyTorch-Erweiterung. [Offizieller PyTorch-Wheel-Index](https://download.pytorch.org/whl/)

Das folgende Compose-Override weist auf einem NVIDIA-Host die GPU 0 dem Standort Alpha zu.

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

Für einen Funktionstest mit einem synthetischen Bild setzen Sie `AIMER_TEST_TRAIN_DEVICE` auf eine vom Worker angezeigte Gerätekennung, etwa `xpu:0`. Führen Sie in derselben Umgebung im Verzeichnis `imaging/` den Befehl `python -m unittest discover -s tests -p test_worker.py` aus. Der Segmentierungstest trainiert ein timm/SMP-Modell und öffnet anschließend den gespeicherten Checkpoint.

Auf dem Windows-Verifizierungshost trainierte PyTorch 2.15.0+xpu ein SMP U-Net mit einem timm ResNet-18 Encoder für eine Epoche auf zwei synthetischen 128 × 128 Bildern. Der Intel Arc 140T meldete eine Spitzenzuweisung von 277.84 MiB. OpenVINO 2026.5 entdeckte auch den Intel AI Boost NPU und führte eine separate Prüfung der synthetischen Inferenz durch. Der Workshop präsentiert das NPU nur als Inferenz.

<a id="mount-the-local-training-data"></a>

## Lokale Trainingsdaten einbinden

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

Legen Sie an jedem Standort eine private `manifest.json` in `FEDERATION_DATA_DIR` ab. Compose bindet `sites/alpha/federation/`, `sites/beta/federation/` und `sites/gamma/federation/` am jeweiligen Worker ein. Verwenden Sie an allen Standorten dieselbe Studienkennung.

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

Der Transporttest startet einen gRPC-Koordinator und drei Klinikprozesse über die Loopback-Schnittstelle. Er prüft, ob Alpha, Beta und Gamma jeweils lokal trainieren und anschließend dieselben aggregierten Gewichte erhalten. Starten Sie den Test in `imaging/` mit `uv run --locked python -m unittest discover -s tests -p test_federation_transport.py`.
