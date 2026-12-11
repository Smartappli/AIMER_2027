<a id="longitudinal-imaging-benchmarks"></a>

# Referenzwerte für die Längsbildgebung

[English](../benchmark.md) · [Français](../fr/benchmark.md) · [Nederlands](../nl/benchmark.md) · **Deutsch**

Für die Artikelbibliothek vergleicht der PDF Extraktions-Benchmark die Wiederherstellung veröffentlichter Metriken von nativen und gescannten Seiten. [PDFium und Docling Auswertung](pdf-extraction.md)

Der Imaging-Workflow misst drei verschiedene Vorhersagen zu synthetischen Daten. Die Segmentierung prognostiziert eine Vordergrundmaske, die Klassifizierung weist einem ganzen Bild ein Label zu und das Zählen lokalisiert einzelne Objekte. Alle drei laufen auf CPU mit den gesperrten Abbildungsabhängigkeiten und arbeiten offline. Das Klassifikationsexperiment läuft von der Kommandozeile und CI. Das Portal bietet Klassifikationsmodelle in seinem wissenschaftlichen Katalog an. [Workshop-Architektur](architecture.md#from-an-image-to-a-result)

<a id="segmentation-and-classification"></a>

## Segmentierung und Klassifizierung

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json
```

Jeder Lauf führt Züge auf 24 erzeugten Feldern und wertet 18 getrennte Felder aus, jeweils sechs für leeren Hintergrund, eine Zelle und einen Marker. Getrennte Samen erzeugen die beiden Sätze. Die Masken stammen aus den Shape Annotations. Beide Aufgaben nutzen die Albumentations image/mask Vorverarbeitung des Workshops. Der Segmentierungs-Benchmark schult das SMP U-Net des Workshops mit einem timm ResNet18-Encoder. Der Ganzbildklassifikator trainiert ein timm ResNet18 mit Gruppennormalisierung und drei Ausgängen. Beide beginnen mit ausgesäten Gewichten, laufen fünf Epochen auf einem CPU Faden und verwenden die ausgehaltenen Felder nur zur Auswertung.

| Was der Score einfängt | Gefrorene synthetische Referenz | Gate gegen die Referenz und den vorherigen vergleichbaren Commit |
| --- | ---: | --- |
| Mittelwert Vordergrund Würfel / IoU über nicht leere Referenzmasken | 0.9494 / 0.9040 | Maximaler absoluter Abfall von 0.04 / 0.05 |
| Anteil leerer Referenzbilder mit einem vorhergesagten Vordergrund | 0 / 6 | Jede Erhöhung schlägt fehl |
| Ganzbildgenauigkeit / ausgewogene Genauigkeit / Makro-F1 | 1.0 / 1.0 / 1.0 | Maximaler absoluter Abfall von 0.04 für jeden |

Ausgewogene Genauigkeitsdurchschnitte pro Klasse Rückruf. Makro-F1 gibt jeder Klasse das gleiche Gewicht und bestraft eine unvorhergesehene Klasse. Die Verwechslungsmatrix listet tatsächliche Klassen nach Zeilen und vorhergesagte Klassen nach Spalten in der Reihenfolge `empty` `cell`, `marker` auf. Diese kleinen synthetischen Aufgaben machen Softwareänderungen messbar. Beurteilen Sie die medizinische Leistung separat an einer unabhängigen Zielpopulation.

Das `benchmark-segmentation-classification` Aktionen Artefakt enthält `run.json`, `comparison.json`, `history.json` und `summary.md` aus `reports/segmentation-classification/`. Es zeichnet den Commit, Softwareversionen, Hardware, geteilte Fingerabdrücke und Trainingsrezept auf. Die Zeitpunkte decken die Vollchargen-Inferenz nach dem Aufwärmen mit Median, p95 und Einzelproben ab. Vergleichen Sie Timings auf passender Hardware. Ein anderer Bewertungsfingerabdruck oder ein anderes Rezept erfordert eine überprüfte Referenz. Pass `--history path/to/history.json` um einen Längsschnittvergleich zu reproduzieren. [gefrorene Referenz](../../imaging/benchmarks/vision_reference.json)

<a id="compare-training-augmentation-and-explain-a-prediction"></a>

### Vergleichen Sie die Trainingserweiterung und erklären Sie eine Vorhersage

Führen Sie beide Befehle aus `imaging/` auf dem gleichen Commit aus. Die erste ist die Kontrolle. Die zweite verwendet eine separat versionierte Referenz und schreibt ihre Ergebnisse unter `augmentation/`.

```sh
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json --explain-case 1
uv run --locked python -m benchmarks.vision --augmentation --control reports/segmentation-classification/run.json --baseline benchmarks/augmentation_reference.json --explain-case 1
```

Die Behandlung wendet eine gesäte Trainingsansicht pro Feld an, wobei eine Übersetzung von bis zu 8% plus optionale Helligkeits- und Kontraständerungen verwendet wird. Das Bild und seine Maske teilen die gleiche räumliche Transformation. Masken verwenden Interpolation nach dem nächstgelegenen Nachbarn. Die Original-Fälle, ausgehaltene Bilder, Klassenetiketten, Initialisierung und Epochenzahl sind zwischen den Armen identisch. CI behält sowohl die Historie als auch die gepaarte Änderung der Qualitätswerte bei. Bei der synthetischen Referenz bewegte sich Dice von 0.9494 nach 0.9510 und IoU von 0.9040 nach 0.9067. Beide Klassifikatoren sind mit Feldern 18 von 18 korrekt gekennzeichnet. Die Leistung bei einer Patientenpopulation erfordert eine separate Bewertung mit klinisch geeigneten Transformationen [Erweiterte Referenznummer](../../imaging/benchmarks/augmentation_reference.json) · [Ausbildungstransformationen](../../imaging/workshop_ml/training.py)

Jeder `run.json` enthält gepoolte Pixelpräzision, Empfindlichkeit und Spezifität sowie Präzision, Empfindlichkeit, Spezifität, F1 und Unterstützung für jede Klassifikatorklasse. Präzision wird als Null aufgezeichnet, wenn eine Klasse keine Vorhersagen hat. Die pro-Klasse Spezifität verwendet alle anderen Klassen als Negative. Untersuchen Sie die Verwirrungsmatrix neben diesen Werten. Die erwärmte mittlere Batchzeit ergibt Durchsatz in Feldern pro Sekunde. CPU RAM und temporäre Dateisystemmessungen werden neben der Modellqualität aufgezeichnet. [Ressourcendefinitionen](observabilite.md#worker-resources-and-network-traffic)

`--explain-case 1` wählt das zweite Feld aus. Das `class-explanation/` Verzeichnis enthält das Feld, seine Okklusionskarte und die gemessenen Wahrscheinlichkeitsänderungen für die ursprüngliche vorhergesagte Klasse. [Wie man die Erklärung interpretiert](model-validation.md#explain-a-case-locally)

<a id="low-contrast-images-and-tiled-object-localization"></a>

## Kontrastarme Bilder und Objektlokalisierung mit überlappenden Kacheln

Bei jedem Pull Request führt der Bildgebungsworkflow zwei zusätzliche CPU-Benchmarks mit synthetischen Bildern aus. Die gespeicherten Referenzwerte beschreiben diese Testdaten. Die klinische Leistung muss gesondert beurteilt werden.

`benchmark-low-contrast` trainiert einen ResNet-18-Klassifikator und ein U-Net zur Segmentierung auf 24 Bildfeldern. Bei 18 separaten Testfeldern, sechs je Klasse, wird der Kontrast um den mittleren Grauwert auf 60 % reduziert. Der Bericht enthält die Konfusionsmatrix, den Makro-F1-Wert und den Mehrklassen-Brier-Score für die Klassifikation sowie Dice, IoU und den Kontur-F1-Wert mit einem Pixel Toleranz für die Segmentierung. Zusätzlich zu den bestehenden Prüfungen schlägt die CI fehl, wenn der Brier-Score um mehr als 0,05 steigt oder der Kontur-F1-Wert um mehr als 0,05 fällt.

`benchmark-localization` prüft den festgelegten YOLO-Detektor anhand von acht Bildfeldern mit insgesamt 18 annotierten Objekten, darunter ein leeres Feld. Die 128 Pixel breiten Kacheln überlappen sich um 64 Pixel. Präzision und Recall werden bei IoU 0,50 und 0,75 unabhängig mit eindeutigen Zuordnungen innerhalb derselben Klasse berechnet. Der Bericht nennt die mittlere Box-IoU und den mittleren Abstand der Mittelpunkte für Treffer bei 0,50 sowie den mittleren absoluten Zählfehler für Felder mit null, ein bis zwei oder mindestens drei Objekten. Die CI toleriert einen Rückgang um 0,05 bei Präzision oder Recall am strengeren Schwellwert, um 0,03 bei der mittleren IoU, einen Anstieg um 0,5 Pixel beim Mittelpunktabstand und um 0,5 beim Zählfehler je Dichteklasse.

Die Standardreferenz für kontrastarme Bilder stammt vom AMD-EPYC-Runner von GitHub. Die Referenzdatei enthält auch die Messung der Intel-Workstation. Historische Vergleiche verwenden dieselbe CPU-Konfiguration und dieselben Bibliotheksversionen, da sich die Konturen beim erneuten Training des U-Net auf einem anderen Prozessor verändern können.

Führen Sie beide Befehle in `imaging/` aus. GitHub Actions bewahrt die Berichte samt Verlauf 90 Tage auf. Laufzeiten dienen der Information.

```bash
uv run --locked --extra rag python -m benchmarks.vision --low-contrast --baseline benchmarks/contrast_reference.json
uv run --locked --extra rag python -m benchmarks.count --localization --overlap 64 --baseline benchmarks/localization_reference.json --output reports/imaging-challenges/localization
```

<a id="reproduce-the-public-baseline"></a>

## Reproduzieren Sie die öffentliche Baseline

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.count --baseline benchmarks/reference.json
```

Acht Felder enthalten 18 kommentierte Formen in zwei Klassen, einschließlich eines leeren Feldes, benachbarter Objekte und überlappender Kacheln. Ein kleiner Ultralytics Detektor wurde auf separaten synthetischen Bildern trainiert. Die Armaturen, Anmerkungen, Architektur, gefrorene safetensors Gewichte und Baseline sind versioniert. Der CPU Lauf verwendet ein Warm-up, gefolgt von fünf gemessenen Durchläufen standardmäßig. Änderung `--repeats` und `--threads` je nach Bedarf.

| Metrisch | Definition |
| --- | --- |
| MAE | Mittlere absolute Differenz zwischen vorhergesagten und kommentierten Zählungen pro Feld |
| Pro Klasse MAE und Makro-MAE | Fehler für jede Klasse über Felder, dann der Mittelwert über Klassen |
| RMSE und exakte Zählrate | Root mittlerer quadrierter Zählfehler und Bruchteil von Feldern mit genau korrekter Gesamtsumme, einschließlich leerer Felder |
| Bias pro Klasse | Mittlere signierte Differenz zwischen vorhergesagten und Referenzzählungen |
| Präzision, Rückruf FP und FN | Eins-zu-eins-Matching der gleichen Klasse in absteigender Konfidenzordnung mit Feld IoU von mindestens 0.5 |
| Median und p95-Latenz | Vollständiger Batch-Lesevorgang, Inferenz, Deduplizierung und Ausgabezeit nach dem Laden des Modells und Aufwärmen |

Die versionierte Zählbasis hat alle 18 Objekte und eines falsch positiv gefunden. Sieben von acht Feldern haben die genaue Anzahl, das MAE ist **0.125 Objekte pro Feld** und das RMSE ist **0.354**. Korrekte Gesamtzählungen können ein verpasstes Objekt und ein falsch positives verbergen, also inspizieren Sie beide. [Referenz für die gefrorene Zählung](../../imaging/benchmarks/reference.json)

<a id="read-the-history"></a>

## Lesen Sie die Geschichte

Der Imaging-Workflow läuft auf Pushes und Pull Requests. Es importiert die neueste verfügbare erfolgreiche Baseline-Verzweigungshistorie, fügt den getesteten Commit hinzu und behält das `benchmark-comptage` Artefakt für 90 Tage. Jedes neue Artefakt trägt vorherige Punkte voran. Wenn frühere Artefakte abgelaufen sind, liefert die versionierte Referenz die Baseline.

| Datei unter `reports/benchmark/` | Inhalt |
| --- | --- |
| `run.json` | Ergebnisse pro Klasse, Roh-Timings, Versionen, CPU, Threads, Commit, UTC Time und data/weight Hashes |
| `comparison.json` | Änderungen gegenüber einem vergleichbaren früheren Commit und der eingefrorenen Baseline |
| `history.json` | Historische Punkte dedupliziert durch Commit und Protokoll |
| `summary.md` | Menschenlesbare Ergebnisse und Regressionen |

```sh
uv run --locked python -m benchmarks.count --history reports/benchmark/history.json --baseline benchmarks/reference.json
```

Qualitätsvergleiche erfordern identische Bilder, Gewichte, Auflösung, Kachelüberlappung und Schwellenwerte. Eine MAE oder RMSE Erhöhung größer als 0.125, eine exakte Zählrate sinkt größer als 0.125, oder eine Präzisions- oder Rückrufabnahme größer als 0.03 versagt das Tor. Frühere Geschichtseinträge tragen die von ihnen aufgezeichneten Metriken bei. Das Ändern der Referenz erfordert eine bewusste Regeneration und Überprüfung des Protokolls. Timing-Vergleiche erfordern vergleichbare Maschinen, Betriebssysteme und Thread Counts. Shared-Runner-Load kann Timings beeinflussen.

<a id="evaluate-a-private-dataset"></a>

## Auswerten eines privaten Datensatzes

Annotate Fälle unabhängig von Inferenz. Listen Sie Klassen in der Reihenfolge des Checkpoints und Boxen im Originalbild mit exklusiven rechten und unteren Grenzen auf. Jede Box ist `[class, left, top, right, bottom]`. Ein 2D-Bild hat eine Ebene.

```json
{
  "classes": ["cell", "marker"],
  "cases": [
    {"image": "field.png", "planes": [[[0, 12, 14, 30, 32], [1, 50, 42, 64, 56]]]}
  ]
}
```

```sh
uv run --locked python -m benchmarks.count --weights /site/count.pt --manifest /site/evaluation/manifest.json --tile 640 --overlap 128 --output /site/reports/counting
```

Halten Sie private Outputs vor Ort. Verwenden Sie eine vorherige `run.json` als Basis für dasselbe Protokoll. Um verschiedene Checkpoints zu vergleichen, bewerten Sie beide auf den gleichen ausgehaltenen Fällen und notieren Sie den geänderten Fingerabdruck. Split nach Patienten und berichten Krankenhaus-spezifische Ergebnisse, um Unterschiede zwischen den Standorten zu untersuchen. [Metriken Reloaded](https://doi.org/10.1038/s41592-023-02151-z)

<a id="regenerate-the-synthetic-checkpoint"></a>

## Regenerieren Sie den synthetischen Checkpoint

Ab `imaging/` laufen `uv run --locked python benchmarks/train_fixture.py`. Mit Seed 274 erstellt es 96 Trainingsfelder und 24 Validierungsfelder, trainiert den Kompaktdetektor für 80 Epochen und schreibt die synthetischen Gewichte in `benchmarks/` um. Starten Sie eine neue Messreihe, wenn sich die Gewichte ändern.

<a id="three-hospital-poisoning-detection"></a>

## Modellvergiftung in drei Kliniken erkennen

Alpha, Beta und Gamma prüfen die drei eingereichten Modelle und das daraus berechnete gemeinsame Modell jeweils mit ihren eigenen, für die Prüfung zurückgehaltenen Daten. Jede Testreihe umfasst 48 simulierte Vorfälle und 48 unbelastete Runden. V1 und V2 erhalten innerhalb einer Reihe dieselben Klassenhäufigkeiten, Update-Normen und Messwerte. Erst nach der Entscheidung des Detektors werden die unabhängig gespeicherten Referenzurteile zur Auswertung herangezogen.

Bei V1 kann jede Klinik ein Modell sperren, sobald ein strenger Grenzwert überschritten wird. Bei V2 gilt dieses Veto weiterhin. Zusätzlich wird das Modell gesperrt, wenn mindestens zwei Kliniken unabhängig voneinander eine kleinere Verschlechterung derselben Messgröße feststellen. Zwei Scanner in einer Klinik ergeben eine Stimme. Das alternative Benchmarkprofil verwendet das 1,5-Fache des bisherigen Grenzwerts für Änderungen der Klassenhäufigkeit und das 1,25-Fache für die Update-Norm. Die strengen Dice-Grenzwerte gelten weiterhin. Führt man nur die Abstimmung ein und behält alle bisherigen Grenzwerte bei, erkennt der Detektor in der historischen Reihe 38 von 48 Vorfällen und löst in 11 von 48 unbelasteten Runden einen Fehlalarm aus.

| Messgröße | Historische Reihe V1 | Historische Reihe V2 | Wiederholung V1 | Wiederholung V2 |
| --- | ---: | ---: | ---: | ---: |
| Erkannte Vorfälle | 31 / 48 | 36 / 48 | 32 / 48 | 41 / 48 |
| Erkannte unauffällige Vorfälle | 19 / 36 | 24 / 36 | 20 / 36 | 29 / 36 |
| Erkannte koordinierte Vorfälle | 19 / 24 | 20 / 24 | 18 / 24 | 22 / 24 |
| Fehlalarme in unbelasteten Runden | 10 / 48 | 8 / 48 | 5 / 48 | 1 / 48 |

Ein Vorfall zählt als erkannt, wenn das Modell einer betroffenen Klinik oder das gemeinsame Modell gesperrt wird. Wird ausschließlich eine unbeteiligte Klinik gesperrt, gilt der Vorfall als übersehen. Jede Sperre in einer unbelasteten Runde ist ein Fehlalarm. Unauffällige und koordinierte Vorfälle können sich überschneiden. Für die Wiederholung erzeugt derselbe Generator mit dem Startwert `20270413` neue Beobachtungen. Die klinische Aussagekraft muss mit unabhängig beurteilten Krankenhausdaten überprüft werden.

Führen Sie in `imaging/` beide Regelwerke aus und öffnen Sie anschließend die gemeinsame MLflow-Datenbank.

```sh
uv run --locked python -m benchmarks.poisoning --policy benchmarks/poisoning_cohort/policy.json --output reports/poisoning/v1 --tracking-uri sqlite:///poisoning-comparison.sqlite
uv run --locked python -m benchmarks.poisoning --policy benchmarks/poisoning_cohort/policy-corroborated.json --output reports/poisoning/v2 --compare-baseline reports/poisoning/v1/run.json --tracking-uri sqlite:///poisoning-comparison.sqlite
uv run --locked --extra tracking-server mlflow ui --backend-store-uri sqlite:///poisoning-comparison.sqlite
```

Ergänzen Sie für die Wiederholung **beide** Benchmarkbefehle um `--replication-seed 20270413`. Verwenden Sie `reports/poisoning/replication/v1` und `reports/poisoning/replication/v2` als Ausgabeverzeichnisse und übergeben Sie die neu erzeugte V1-Datei `run.json` an `--compare-baseline`.

Öffnen Sie in MLflow das Experiment `aimer/benchmark/poisoning`. Der V2-Lauf speichert die Kennung des V1-Laufs, Fallzahlen nach Klinik und Untergruppe, Raten, 95%-Wilson-Intervalle und gepaarte Unterschiede. Die JSON- und Markdown-Berichte liegen im gewählten Ausgabeverzeichnis. Die CI bewahrt das Artefakt `benchmark-anti-poisoning` für 90 Tage auf. Um Ergebnisse von `main` im MLflow-System der Einrichtung zu veröffentlichen, setzen Sie die Repository-Variable `MLFLOW_BENCHMARK_TRACKING_URI` und bei Bedarf das Secret `MLFLOW_BENCHMARK_TRACKING_TOKEN`.

Für unabhängig beurteilte Krankenhausdaten verwenden Sie `--cohort /site/panel --output /site/results` mit getrennten Dateien für `policy.json`, `observations.csv` und `adjudication.csv` gemäß den Beispielspalten. Bewahren Sie die Ergebnisse vor Ort auf. Externe Kohorten verwenden ein eigenes MLflow-Experiment. [Beispieldaten](../../imaging/benchmarks/poisoning_cohort) · [Prüfung vor der Freigabe](model-validation.md)

### Zwanzig gepaarte Wiederholungen

Alle drei Regelwerke erhielten in jeder der 20 neuen synthetischen Testreihen (Startwerte 937100 bis 937119) dieselben Beobachtungen. V3 verwendet die strengen Grenzwerte von V2. Beim selben Modell muss der Dice-Wert in zwei Kliniken um mehr als zwei Drittel des jeweiligen strengen Grenzwerts sinken oder in allen drei Kliniken um mehr als ein Drittel.

| Messgröße | Historisches V1 | Benchmarkstandard V2 | Optionales V3 |
| --- | ---: | ---: | ---: |
| Erkannte Vorfälle | 591 / 960 (61,6 %) | 719 / 960 (74,9 %) | 700 / 960 (72,9 %) |
| Erkannte unauffällige Vorfälle | 364 / 720 (50,6 %) | 483 / 720 (67,1 %) | 465 / 720 (64,6 %) |
| Erkannte koordinierte Vorfälle | 378 / 480 (78,8 %) | 414 / 480 (86,3 %) | 409 / 480 (85,2 %) |
| Erkannte zugleich unauffällige und koordinierte Vorfälle | 151 / 240 (62,9 %) | 178 / 240 (74,2 %) | 174 / 240 (72,5 %) |
| Fehlalarme in unbelasteten Runden | 142 / 960 (14,8 %) | 118 / 960 (12,3 %) | 84 / 960 (8,8 %) |
| Fehlalarme bei unbedenklich veränderter Patientenzusammensetzung | 124 / 320 (38,8 %) | 87 / 320 (27,2 %) | 70 / 320 (21,9 %) |

V3 löste 34 Fehlalarme weniger aus als V2 und erkannte 19 Vorfälle weniger, darunter 18 unauffällige Vorfälle. V2 bleibt das Standardprofil des synthetischen Benchmarks. Jede Klinik wählt ihr Regelwerk für eine Studie ausdrücklich und registriert es. Führen Sie den folgenden Befehl in `imaging/` aus, um den Vergleich zu wiederholen, und öffnen Sie das Experiment `aimer/benchmark/poisoning-replications` in MLflow.

```sh
uv run --locked python -m benchmarks.poisoning_replications --first-seed 937100 --replications 20 --tracking-uri sqlite:///poisoning-comparison.sqlite
```
