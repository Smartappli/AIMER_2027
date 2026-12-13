<a id="longitudinal-imaging-benchmarks"></a>

# Bildgebungsmodelle im Zeitverlauf vergleichen

[English](../benchmark.md) · [Français](../fr/benchmark.md) · [Nederlands](../nl/benchmark.md) · **Deutsch**

Für die Artikelbibliothek prüft ein eigener Benchmark, wie zuverlässig sich veröffentlichte Kennzahlen aus digitalen und gescannten PDF-Seiten auslesen lassen. [Auswertung für PDFium und Docling](pdf-extraction.md)

Halten Sie die Antworten fest und lassen Sie sie von zwei Personen unabhängig bewerten. Die [lokale Quellenprüfung](../plans/decisions-atelier.fr.md) unterscheidet den Beleg für die gesamte Aussage vom Beitrag jeder zitierten Passage. Fehlende Bewertungen, Aussagen ohne Zitat und unbeantwortete Fragen bleiben sichtbar. Bewahren Sie die Bewertungsbögen vor Ort auf.

Der Bildgebungsworkflow prüft an synthetischen Daten, ob Modelle Vordergrundmasken erzeugen, ganzen Bildern eine Klasse zuweisen und einzelne Objekte lokalisieren und zählen können. Die Tests laufen offline auf der CPU mit den im Projekt festgelegten Paketversionen. Die Klassifikation lässt sich über die Kommandozeile und in der CI testen. Klassifikationsmodelle finden Sie auch im wissenschaftlichen Katalog des Portals. [Workshop-Architektur](architecture.md#from-an-image-to-a-result)

<a id="segmentation-and-classification"></a>

## Segmentierung und Klassifizierung

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json
```

Jeder Lauf trainiert auf 24 synthetischen Bildfeldern. Für die Auswertung erzeugt ein anderer Zufallsstartwert 18 weitere Felder, je sechs mit leerem Hintergrund, einer Zelle oder einem Marker. Die Masken stammen aus den Formannotationen. Beide Aufgaben nutzen die Vorverarbeitung für Bilder und Masken mit Albumentations. Für die Segmentierung kommt das SMP U-Net des Workshops mit einem ResNet18-Encoder aus timm zum Einsatz. Der Klassifikator nutzt ein ResNet18 aus timm mit Gruppennormalisierung und drei Ausgängen. Beide Modelle starten mit reproduzierbar initialisierten Gewichten und trainieren fünf Epochen auf einem CPU-Thread. Die 18 Testfelder bleiben der Auswertung vorbehalten.

| Kennzahl | Festgelegter Referenzwert für die synthetischen Daten | Grenze gegenüber der Referenz und dem vorherigen vergleichbaren Commit |
| --- | ---: | --- |
| Mittlerer Dice-Koeffizient / IoU des Vordergrunds bei nicht leeren Referenzmasken | 0.9494 / 0.9040 | Maximaler absoluter Rückgang um 0.04 / 0.05 |
| Leere Referenzbilder mit vorhergesagtem Vordergrund | 0 / 6 | Jeder Anstieg lässt die Prüfung fehlschlagen |
| Genauigkeit / ausgewogene Genauigkeit / Makro-F1 für die Bildklassifikation | 1.0 / 1.0 / 1.0 | Maximaler absoluter Rückgang um jeweils 0.04 |

Die ausgewogene Genauigkeit ist der Mittelwert des Recalls aller Klassen. Beim Makro-F1 zählt jede Klasse gleich viel. Wird eine Klasse nie vorhergesagt, sinkt der Wert. In der Konfusionsmatrix stehen die tatsächlichen Klassen in den Zeilen, die vorhergesagten in den Spalten. Die Reihenfolge lautet jeweils `empty`, `cell`, `marker`. Mit diesen kleinen synthetischen Aufgaben lassen sich Änderungen an der Software prüfen. Für eine medizinische Bewertung brauchen Sie eine unabhängige Zielpopulation.

Das GitHub-Actions-Artefakt `benchmark-segmentation-classification` enthält `run.json`, `comparison.json`, `history.json` und `summary.md` aus `reports/segmentation-classification/`. Es dokumentiert Commit, Softwareversionen, Hardware, Prüfsummen der Datenaufteilung und Trainingskonfiguration. Nach dem Aufwärmen misst der Benchmark die Inferenzzeit für den ganzen Batch und protokolliert Einzelmessungen, Median und 95. Perzentil. Vergleichen Sie Laufzeiten auf vergleichbarer Hardware. Bei geänderten Auswertungsdaten oder Trainingsparametern muss die Referenz erneut geprüft werden. Einen früheren Verlauf können Sie mit `--history path/to/history.json` einlesen. [Versionierte Referenz](../../imaging/benchmarks/vision_reference.json)

<a id="compare-training-augmentation-and-explain-a-prediction"></a>

### Datenaugmentation vergleichen und eine Vorhersage erklären

Führen Sie beide Befehle in `imaging/` mit demselben Commit aus. Der erste startet den Kontrolllauf. Der zweite verwendet eine eigene versionierte Referenz und speichert die Ergebnisse unter `augmentation/`.

```sh
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json --explain-case 1
uv run --locked python -m benchmarks.vision --augmentation --control reports/segmentation-classification/run.json --baseline benchmarks/augmentation_reference.json --explain-case 1
```

Für den Lauf mit Augmentation wird aus jedem Trainingsfeld mit festem Zufallsstartwert eine Variante erzeugt. Das Bild kann dabei um bis zu 8 % verschoben werden. Helligkeit und Kontrast können ebenfalls variieren. Die Maske wird genauso verschoben wie das Bild, mit Nearest-Neighbor-Interpolation. Ausgangsfälle, Testbilder, Klassen, Initialisierung und Epochenzahl sind in beiden Läufen identisch. Die CI speichert den Verlauf beider Varianten und die paarweisen Qualitätsunterschiede. Auf den synthetischen Daten stieg Dice von 0.9494 auf 0.9510 und IoU von 0.9040 auf 0.9067. Beide Klassifikatoren erkannten alle 18 Testfelder richtig. Die Bewertung an Patientendaten erfordert eine gesonderte Prüfung mit klinisch geeigneten Transformationen. [Referenz mit Augmentation](../../imaging/benchmarks/augmentation_reference.json) · [Transformationen für das Training](../../imaging/workshop_ml/training.py)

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

## Öffentlichen Referenzlauf wiederholen

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.count --baseline benchmarks/reference.json
```

Die acht Bildfelder enthalten insgesamt 18 annotierte Formen aus zwei Klassen. Sie decken unter anderem ein leeres Feld, benachbarte Objekte und überlappende Kacheln ab. Der kleine Ultralytics-Detektor wurde auf separaten synthetischen Bildern trainiert. Testdaten, Annotationen, Architektur, Modellgewichte im safetensors-Format und Referenzergebnisse sind versioniert. Standardmäßig folgen auf die Aufwärmphase fünf Messläufe auf der CPU. Mit `--repeats` und `--threads` können Sie die Zahl der Wiederholungen und Threads ändern.

| Kennzahl | Definition |
| --- | --- |
| MAE | Mittlerer absoluter Unterschied zwischen vorhergesagter und annotierter Objektzahl pro Feld |
| MAE je Klasse und Makro-MAE | Fehler je Klasse über alle Felder sowie Mittelwert über die Klassen |
| RMSE und Anteil exakt gezählter Felder | Wurzel des mittleren quadrierten Zählfehlers sowie Anteil der Felder mit korrekter Gesamtzahl, einschließlich leerer Felder |
| Bias je Klasse | Mittlere Differenz zwischen vorhergesagter Objektzahl und Referenzwert unter Berücksichtigung des Vorzeichens |
| Präzision, Recall, FP und FN | Eindeutige Zuordnung innerhalb derselben Klasse nach absteigender Konfidenz bei einer IoU der Begrenzungsrahmen von mindestens 0.5 |
| Median und p95 der Laufzeit | Zeit für Einlesen, Inferenz, Entfernen doppelter Vorhersagen und Ausgabe des gesamten Batches nach Laden und Aufwärmen des Modells |

Im Referenzlauf fand der Detektor alle 18 Objekte und meldete zusätzlich ein Objekt fälschlich. In sieben der acht Felder stimmte die Gesamtzahl. Der MAE betrug **0.125 Objekte pro Feld**, der RMSE **0.354**. Sehen Sie sich auch falsch positive und übersehene Objekte einzeln an. Beide Fehler können sich in der Gesamtzahl ausgleichen. [Referenz für die Objektzählung](../../imaging/benchmarks/reference.json)

<a id="read-the-history"></a>

## Messverlauf auswerten

Der Bildgebungsworkflow startet bei Pushes und Pull Requests. Für den Verlauf eines Benchmarks ruft er höchstens die 60 jüngsten erfolgreichen Läufe des Referenzbranches ab. Aus diesem Fenster berücksichtigt er die bis zu sechs jüngsten Läufe, die per Push oder manuell gestartet wurden. Ältere Läufe außerhalb des Fensters bleiben auch dann unberücksichtigt, wenn weniger als sechs infrage kommen. Der Workflow übernimmt das erste gefundene Artefakt mit einer nicht leeren `history.json` und ergänzt die Messwerte für den getesteten Commit. Ohne passenden Verlauf dient die versionierte Referenz als Ausgangspunkt. Das Artefakt `benchmark-comptage` bleibt 90 Tage verfügbar.

| Datei unter `reports/benchmark/` | Inhalt |
| --- | --- |
| `run.json` | Ergebnisse je Klasse, einzelne Laufzeitmessungen, Versionen, CPU, Threads, Commit, UTC-Zeit und Prüfsummen von Daten und Modellgewichten |
| `comparison.json` | Änderungen gegenüber einem vergleichbaren früheren Commit und der festgelegten Referenz |
| `history.json` | Bisherige Messwerte, mit einem Eintrag je Kombination aus Commit und Protokoll |
| `summary.md` | Menschenlesbare Ergebnisse und Regressionen |

```sh
uv run --locked python -m benchmarks.count --history reports/benchmark/history.json --baseline benchmarks/reference.json
```

Für einen Qualitätsvergleich müssen Bilder, Gewichte, Auflösung, Kachelüberlappung und Schwellenwerte identisch sein. Die Prüfung schlägt fehl, wenn MAE oder RMSE um mehr als 0.125 steigen, der Anteil exakt gezählter Felder um mehr als 0.125 sinkt oder Präzision oder Recall um mehr als 0.03 zurückgehen. Aus älteren Läufen fließen die jeweils erfassten Kennzahlen ein. Ändert sich die Referenz, müssen das Testprotokoll bewusst neu erzeugt und die Änderungen geprüft werden. Vergleichen Sie Laufzeiten auf vergleichbaren Rechnern mit vergleichbarem Betriebssystem und gleicher Threadzahl. Auch die Auslastung gemeinsam genutzter Runner kann die Laufzeiten beeinflussen.

<a id="evaluate-a-private-dataset"></a>

## Einen privaten Datensatz auswerten

Annotieren Sie die Fälle unabhängig von den Modellvorhersagen. Listen Sie die Klassen in der Reihenfolge des Checkpoints auf. Geben Sie die Rahmen in Koordinaten des Originalbilds als `[class, left, top, right, bottom]` an. Die rechte und die untere Grenze sind ausgeschlossen. Ein 2D-Bild hat eine Ebene.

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

Bewahren Sie private Ergebnisse am Standort auf. Verwenden Sie für dasselbe Protokoll eine frühere `run.json` als Referenz. Für den Vergleich verschiedener Checkpoints werten Sie beide auf denselben unabhängigen Prüffällen aus und dokumentieren den geänderten Fingerabdruck. Trennen Sie Trainings- und Prüfdaten nach Patienten und berichten Sie die Ergebnisse je Klinik, um Standortunterschiede untersuchen zu können. [Metrics Reloaded](https://doi.org/10.1038/s41592-023-02151-z)

<a id="regenerate-the-synthetic-checkpoint"></a>

## Synthetischen Checkpoint neu erzeugen

Führen Sie in `imaging/` den Befehl `uv run --locked python benchmarks/train_fixture.py` aus. Mit dem Zufallsstartwert 274 erzeugt er 96 Trainings- und 24 Validierungsfelder, trainiert den kompakten Detektor für 80 Epochen und schreibt die synthetischen Modellgewichte in `benchmarks/` neu. Beginnen Sie bei geänderten Gewichten eine neue Messreihe.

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

V3 erkannte in 10 der 20 Testreihen weniger Vorfälle als V2, in 3 gleich viele und in 7 mehr. V3 löste in 15 Testreihen weniger Fehlalarme aus, in 3 gleich viele und in 2 mehr.

Die Tabelle **Paired changes across panels** zeigt für jede simulierte Testreihe die Rate von V3 abzüglich der Rate von V2. Ein positiver Unterschied bei der Erkennung bedeutet mehr erkannte Vorfälle. Ein negativer Unterschied bei den Fehlalarmen bedeutet weniger gemeldete unauffällige Runden. Jede auswertbare Testreihe zählt einmal für den Median und für die Anzahl der niedrigeren, gleichen und höheren Raten. Testreihen ohne auswertbare Runden entfallen für diese Kennzahl. Der Gesamtunterschied gewichtet die Testreihen nach der Anzahl auswertbarer Runden. Minimum und Maximum beschreiben die beobachteten Testreihen. Bei aufeinanderfolgenden Startwerten wird ein Zufallsstrom in unterschiedlichen Rollen wiederverwendet. Die Spannweite ist deshalb deskriptiv zu lesen. Die Werte nach Startwert stehen in `run.json` unter `panel_deltas_pp`. Zur Interpretation wiederholter Simulationen siehe [Morris, White und Crowther (2019)](https://doi.org/10.1002/sim.8086). [NumPy zu überlappenden Zufallsströmen](https://numpy.org/doc/stable/reference/random/parallel.html#sequence-of-integer-seeds)
