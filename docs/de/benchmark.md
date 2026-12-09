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

## Drei-Krankenhaus-Vergiftung Nachweis

Führen Sie das Folgende aus `imaging/` aus, um die gefrorene synthetische Segmentierungskohorte wiederzugeben und ihre MLflow Geschichte zu öffnen.

```sh
uv run --locked python -m benchmarks.poisoning
uv run --locked --extra tracking-server mlflow ui --backend-store-uri sqlite:///reports/poisoning/mlflow.db
```

Alpha, Beta und Gamma jeweils drei eingereichte Kandidaten und das Aggregat in jeder Runde. Die 96 Runden liefern 1,152 Reviewer-Beobachtungen. Der Bewerter liest aggregierte Klassenzählungen, relative Aktualisierungsnormen und gepaarte Holdout-Verwirrung zählt gegen eine feste Richtlinie. Es wendet die Klassendrift-, Update-Norm-, Dice-Regressions- und Release-Regeln des Workshops an und schließt sich dann einem unabhängig gespeicherten Beurteilungsbuch an. Signatur, Inventaridentität und Aggregationsintegrität sind Voraussetzungen für diese Qualitätswiedergabe. Die Software-Integrationssuite übt diese Voraussetzungen aus. [Freigabeprotokoll](model-validation.md)

Ein Vorfall zählt als erkannt, wenn der Kandidat eines teilnehmenden Ursprungs oder das Aggregat unter Quarantäne gestellt wird. Das Blockieren eines nicht verwandten Ursprungs zählt allein als Fehlschlag. Jede Quarantäne in einer sauberen Runde ist falsch positiv. Pro-Krankenhaus-Raten verwenden die Einreichungen dieses Ursprungs, und ein aggregiertes Veto trägt keine individuelle Zuordnung. Der Bericht enthält TP, FN, FP, TN, Nenner und beschreibende Wilson-Intervalle 95%. Subtile und koordinierte Untergruppen überschneiden sich.

| Gefrorene synthetische Reihen | Veranstaltungen/anrechenbare Runden | Satz |
| --- | ---: | ---: |
| Festgestellte Vorfälle | 31 / 48 | 64.6% |
| Aufgespürte subtile Vorfälle | 19 / 36 | 52.8% |
| Gefundene koordinierte Vorfälle | 19 / 24 | 79.2% |
| Aufgespürte subtile koordinierte Vorfälle | 7 / 12 | 58.3% |
| Falsche Ausschreibungen in sauberen Runden | 10 / 48 | 20.8% |
| Falsche Warnmeldungen während gutartiger Fall-Mix-Änderungen | 9 / 16 | 56.2% |

Interpretieren Sie die Zahlen als Regressionsmessungen auf synthetischen aggregierten Beweisen. Beurteilen Sie die Krankenhausleistung separat auf einer prospektiv definierten, unabhängig beurteilten Kohorte. Die Case-Mix-Schicht misst, wie oft eine legitime Änderung die Überprüfung auslöst. Eine Kategorie-Frequenzänderung und eine Codierungsänderung mit erhaltenen Frequenzen werden separat bewertet.

Jeder erfolgreiche Lauf schreibt `run.json`, `history.json` und `summary.md` in `reports/poisoning/`. MLflow speichert für jeden vergleichbaren Commit die Raten pro Klinik und Untergruppe, die Intervalle und die zugrunde liegenden Fallzahlen. Ändern sich Regeln, Beobachtungen, Kennzeichnungen oder die Bewertung, beginnt eine neue Reihe. Das GitHub-Artefakt `benchmark-anti-poisoning` bewahrt den Verlauf 90 Tage auf. Über die Repository-Variable `MLFLOW_BENCHMARK_TRACKING_URI` und bei Bedarf das Secret `MLFLOW_BENCHMARK_TRACKING_TOKEN` können Ergebnisse an den MLflow-Server der Einrichtung gesendet werden. Dies gilt für Pushes auf `main` und Prüfungen eines Commits auf `main` nach dem Zusammenführen. Pull Requests speichern ihre Ergebnisse in einer lokalen SQLite-Datenbank.

Für ein unabhängig beurteiltes Gremium mit drei Standorten: Pass `--cohort /site/panel --output /site/results`. Verwenden Sie die Header in der versionierten Fixture, undurchsichtige Runde IDs, einen Beitrag pro Ursprung plus das Aggregat und feste Referenzzahlen pro Runde für jede Überprüfungsseite. Geben Sie separate `policy.json`, `observations.csv` und `adjudication.csv` Dateien an. Halten Sie diesen Output vor Ort. Externe Kohorten verwenden standardmäßig ein separates MLflow Experiment und eine lokale Datenbank. Ein explizites `--tracking-uri` wählt ein anderes Ziel aus. [Gefrorene Kohorte](../../imaging/benchmarks/poisoning_cohort) · [MLflow SQL-Tracking](https://mlflow.org/docs/latest/ml/tracking/tutorials/local-database/)
