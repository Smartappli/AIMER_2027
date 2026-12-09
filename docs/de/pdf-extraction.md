<a id="extracting-evidence-from-research-pdfs"></a>

# Extraktion von Forschungsergebnissen PDFs

[English](../pdf-extraction.md) · [Français](../fr/pdf-extraction.md) · [Nederlands](../nl/pdf-extraction.md) · **Deutsch**

Der Workshop verwendet PDFium für native Passagen und einen separaten Docling Arbeiter für gescannte Seiten und überprüfte Beweistabellen. Die gepaarte Bewertung unten informierte diese Routing-Entscheidung. [Artikelindexierung](knowledge.md#watch-retrieve-and-index-research-pdfs)

<a id="what-was-measured"></a>

## Was gemessen wurde

Beide Engines lesen die gleichen fünf vollständigen Dokumente, insgesamt 34 Seiten. Die drei veröffentlichten Papiere verwenden ihre ursprüngliche Paginierung. Ein viertes Dokument enthält einen synthetischen Zwei-Krankenhaus-Würfeltisch und zwei kurze Textspalten. Wenn Sie dieses Dokument bei 216 dpi abspielen, entsteht das fünfte Dokument, ein reines Bild PDF. Alle Modelle liefen lokal auf CPU mit getrenntem Netzwerk.

| Dokument | Referenz für die Prüfung der Leistung |
| --- | --- |
| The Medical Segmentation Decathlon, 13 Seiten | Artikeltitel und DOI auf der physischen Seite 1 [Veröffentlicht PDF](https://pmc-oa-opendata.s3.amazonaws.com/PMC9287542.1/PMC9287542.1.pdf#page=1) |
| PraNet 11 Seiten | Vier mittlere Dice- und IoU-Ergebnisse für U-Net auf ColonDB und U-Net++ auf ETIS, Tabelle 2 auf der physikalischen Seite 7. [arXiv v4](https://arxiv.org/pdf/2006.11392v4#page=7) |
| UNet++, 8 Seiten | Vier IoU-Ergebnisse für U-Net, Wide U-Net und UNet++ mit und ohne tiefe Überwachung, Tabelle 3 auf der physischen Seite 7. [arXiv v1](https://arxiv.org/pdf/1807.10165v1#page=7) |
| Synthetische native Seite und ihr gescannter Zwilling | Vier Modell-, Krankenhaus- und Würfelkombinationen pro Dokument plus vier Wörter mit einer definierten Spaltenlesereihenfolge. [Anbringung und Referenzwerte](../../imaging/benchmarks/pdf_extraction.py) |

Die automatisierte Partitur erfordert die genaue gedruckte Dezimalzahl auf der erwarteten Seite. Die Attributionsüberprüfung erfordert zusätzlich, dass ein Leser die korrekte Modellvariante, Population, Metrik und Wert aus der Ausgabe auf dieser Seite wiederherstellt. Es verwendet die Beschriftung, Zeilenüberschriften, Kohortenbeschriftungen und Spaltenreihenfolge. Die Rezension verwendete die vollständige extrahierte Seite. Eine abgerufene 1,200-Zeichenpassage kann weniger Kontext enthalten. Alle Referenzwerte wurden vor dem Laufen angegeben Docling.

<a id="findings"></a>

## Feststellungen

| Überprüfung | Workshop PDFium | Docling mit Tesseract |
| --- | ---: | ---: |
| Titel und DOI auf der erwarteten Seite | 2/2 | 2/2 |
| Vorgewählte Werte, die auf den beiden veröffentlichten Ergebnisseiten zuzurechnen sind | 8/8 | 8/8 |
| Vorgewählte Werte, die auf der nativen synthetischen Seite zuzurechnen sind | 4/4 | 4/4 |
| Vorgewählte Werte, die auf den gescannten Zwilling zurückzuführen sind | 0/4 | 4/4 |
| Synthetische Dokumente mit korrekter zweispaltiger Lesereihenfolge | 0/2 | 0/2 |

| CPU Kosten für den vollständigen 34-seitigen Korpus | PDFium 5.15.2 | Docling 2.157.0 |
| --- | ---: | ---: |
| Warmpass, Summe der Konvertierungszeiten pro Dokument | 0.474 s | 60.943 s |
| Gesamtwandzeit, frischer Prozess und zwei Durchgänge | 1.143 s | 134.284 s |
| Prozessbaum mit Peak-Probenahme RSS bei beiden Durchgängen | 160.8 MiB | 3,212.9 MiB |

Bei den Messungen wurde ein Intel Core Ultra 7 255H unter Linux/WSL2, Python 3.15.2, CPU PyTorch 2.15.0, Heron Layout, TableFormer accurate und Tesseract 5.5.0 English OCR verwendet. Dependency Installation und Modell-Downloads gingen dem Timing voraus. Zwei Pässe gaben identische automatisierte Ergebnisse zurück. Diese Timings beschreiben eine Maschine. [Maschinenlesbare Baseline](../../imaging/benchmarks/pdf_extraction_baseline.json)

Docling zurückgegebene Tabellenzellen mit expliziten Zeilen und Spalten. Zum Beispiel behielt die UNet++ Tabelle den Unterschied zwischen **33.45%** IoU ohne tiefe Überwachung und **32.12%** mit ihr für Dickdarmpolypen bei. Beide Werte blieben auch aus PDFium Text wiederherstellbar. Auf dem Scan gab PDFium eine leere Seite zurück und Docling stellte beide Modellnamen, beide Krankenhäuser und alle vier Dice-Werte wieder her. [UNet++ Tabelle 3](https://arxiv.org/pdf/1807.10165v1#page=7)

Bei einer weiteren Inspektion wurde ein Fehler außerhalb der vorgegebenen Zellen festgestellt. Auf derselben PraNet-Seite, Docling Platziert drei methodennamen in einer zelle der tabelle. 3 und ließ die nächsten beiden methodenzellen leer. Die Zahlenwerte überlebten. PDFium behielt jeden dieser Namen neben seinen Figuren. Eine Zahl zu fördern, die nur auf dem Aussehen einer strukturierten Tabelle basiert, könnte das Ergebnis eines anderen Modells einer Empfehlung zuweisen. [PraNet-Tabelle 3](https://arxiv.org/pdf/2006.11392v4#page=7)

Die Probe enthält drei englischsprachige Artikel und einen sauberen synthetischen Scan. Es misst Extraktion und Zuordnung auf ausgewählten Seiten. Es wurden keine Patienten, degradierte Scans, andere Sprachen, Retrieval-Rankings oder Chatbot-Antworten ausgewertet. Die Attributionsüberprüfung hatte einen einzigen Rezensenten.

<a id="indexing-decision"></a>

## Indexierungsentscheidung

PDFium veröffentlicht zuerst nativen Text. Der Indexierungsagent stellt einzelne gescannte Seiten und die genauen Seiten, auf die von überprüften metrischen Zellen verwiesen wird, in Warteschlangen. Der Docling Worker holt die archivierten Bytes ab SHA-256, isoliert eine physische Seite und führt lokal Tesseract, Heron und TableFormer aus. PostgreSQL zeichnet die physische Seite, die gedruckte Tabellennummer, eine basierte Zeile und Spalte einschließlich Kopfzeilen, überprüfte Etiketten, beobachtete Beschriftung und Verifizierungsstatus auf. Ein fusioniertes Modelllabel oder eine Fehlanpassung lässt die Zelle zur Überprüfung markiert.

Der Seitenarbeiter überprüfte die elf kuratierten Metriken der Originalausgaben von fünf Artikeln. Es bestätigte acht, einschließlich der beiden UNet++ Kohorten, vier PraNet-Vergleiche, ResNet-18 top-1 Fehler und YOLO mAP. In der U-Net-Elektronenmikroskopie-Tabelle enthielt die extrahierte dritte Reihe die Ergebnisse der folgenden Methode. Alle drei Zellen wurden zur Überprüfung markiert. Die Karten behalten ihre ursprünglich überprüften Werte und physischen Koordinaten bei. [U-Net Tabelle 1, Seite 6](https://arxiv.org/pdf/1505.04597v1#page=6)

Der native Reader erlaubt 40 Sekunden pro Dokument und setzt unter Linux ein 768 MiB-Adressraumlimit. Der Docling Container erhält zwei CPUs und 5 GiB, mit einer 180 zweiten Subprozess-Frist pro Seite. Sein angeheftetes Modell gewichtet Schiff im Bild. Docling Graph betrifft die nachfolgende Extraktion von Entitäten und Beziehungen [Grenzwerte für Arbeitnehmer](../../imaging/workshop_ml/pdf_text.py) · [Konvertierungsoptionen dotieren](https://docling-project.github.io/docling/usage/advanced_options/) · [Docing-Diagramm](https://docling-project.github.io/docling-graph/).

Die Standardverteilung Docling 2.157.0 deklariert auch `pypdfium2` als Abhängigkeit. Wenn Sie den Parser der Anwendung auf diese Distribution umschalten, werden immer noch PDFium Bindungen installiert. [Angeheftete Paket-Metadaten](https://github.com/docling-project/docling/blob/v2.157.0/pyproject.toml)

<a id="repeat-the-comparison"></a>

## Wiederholen Sie den Vergleich

Verwenden Sie einen isolierten Linux-Checkout mit Python 3.15.2, die gesperrte CPU Imaging-Umgebung des Workshops, eine C/C++ Toolchain für Pakete, die als Quelle verteilt sind, und Tesseract 5.5 mit Englisch- und Orientierungsdaten. Speichern Sie die drei oben als `msd.pdf`, `pranet.pdf` und `unetplusplus.pdf` verlinkten exakten PDFs in einem lokalen Verzeichnis. Das Geschirr überprüft ihre Hashes. Die Papiere und extrahierten Volltexte bleiben in diesem Verzeichnis.

```sh
cd imaging
uv sync --locked --extra rag
uv pip install --python .venv/bin/python 'docling==2.157.0'
export DOCLING_ARTIFACTS_PATH="$PWD/reports/docling-models"
.venv/bin/hf download docling-project/docling-layout-heron model.safetensors config.json preprocessor_config.json \
  --revision 8f39ad3c0b4c58e9c2d2c84a38465abf757272d8 --local-dir "$DOCLING_ARTIFACTS_PATH/docling-project--docling-layout-heron"
.venv/bin/hf download docling-project/docling-models model_artifacts/tableformer/accurate/tableformer_accurate.safetensors model_artifacts/tableformer/accurate/tm_config.json \
  --revision fc0f2d45e2218ea24bce5045f58a389aed16dc23 --local-dir "$DOCLING_ARTIFACTS_PATH/docling-project--docling-models"
export HF_HUB_OFFLINE=1 OMP_NUM_THREADS=2 OMP_THREAD_LIMIT=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
.venv/bin/python -m benchmarks.pdf_extraction prepare /path/to/papers
.venv/bin/python -m benchmarks.pdf_extraction run /path/to/papers --repeats 2
```

Jeder Motor erhält einen neuen Prozess. Der erste Durchlauf beinhaltet die Modellinitialisierung und der zweite verwendet sie wieder. Das Elternsystem tastet das Resident-Gedächtnis des Prozesses und seine Nachkommen alle 20 ms ab, einschließlich OCR Subprozesse. Geteilte Seiten können in mehr als einem Prozess gezählt werden. `run.json` enthält pro Dokument Zeiten und Seitenwerte, `resources.json` zeichnet die Gesamtwandzeit und den abgetasteten Peak-Speicher auf und `inputs.json` identifiziert die verglichenen Bytes. Verwenden Sie die pro-Seiten-Review-Dateien für die Zuordnung. [Harnstoff](../../imaging/benchmarks/pdf_extraction.py)
