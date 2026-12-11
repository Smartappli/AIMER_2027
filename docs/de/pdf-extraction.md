<a id="extracting-evidence-from-research-pdfs"></a>

# Forschungsergebnisse aus PDF-Artikeln auslesen

[English](../pdf-extraction.md) · [Français](../fr/pdf-extraction.md) · [Nederlands](../nl/pdf-extraction.md) · **Deutsch**

Der Workshop nutzt PDFium für eingebetteten Text und einen separaten Docling-Worker für gescannte Seiten und geprüfte Ergebnistabellen. Grundlage dieser Aufteilung ist der folgende Vergleich beider Verfahren an denselben Dokumenten. [Artikel indexieren](knowledge.md#watch-retrieve-and-index-research-pdfs)

<a id="what-was-measured"></a>

## Was gemessen wurde

Beide Verfahren lasen dieselben fünf Dokumente mit insgesamt 34 Seiten. Drei davon sind veröffentlichte Artikel mit ursprünglicher Seitennummerierung. Das vierte enthält eine synthetische Tabelle mit Dice-Werten aus zwei Kliniken und einen kurzen zweispaltigen Text. Daraus entstand durch Rastern mit 216 dpi das fünfte Dokument, ein reines Bild-PDF. Alle Modelle liefen lokal auf der CPU ohne Netzwerkverbindung.

| Dokument | Referenz für die Prüfung der Leistung |
| --- | --- |
| The Medical Segmentation Decathlon, 13 Seiten | Artikeltitel und DOI auf der physischen Seite 1 [Veröffentlicht PDF](https://pmc-oa-opendata.s3.amazonaws.com/PMC9287542.1/PMC9287542.1.pdf#page=1) |
| PraNet 11 Seiten | Vier mittlere Dice- und IoU-Ergebnisse für U-Net auf ColonDB und U-Net++ auf ETIS, Tabelle 2 auf der physikalischen Seite 7. [arXiv v4](https://arxiv.org/pdf/2006.11392v4#page=7) |
| UNet++, 8 Seiten | Vier IoU-Ergebnisse für U-Net, Wide U-Net und UNet++ mit und ohne tiefe Überwachung, Tabelle 3 auf der physischen Seite 7. [arXiv v1](https://arxiv.org/pdf/1807.10165v1#page=7) |
| Synthetische Originalseite und gescannte Fassung | Je Dokument vier Kombinationen aus Modell, Klinik und Dice-Wert sowie vier Wörter mit vorgegebener Lesereihenfolge über zwei Spalten. [Testdaten und Referenzwerte](../../imaging/benchmarks/pdf_extraction.py) |

Die automatische Auswertung prüft, ob der exakt gedruckte Dezimalwert auf der erwarteten Seite erscheint. Für die inhaltliche Zuordnung musste eine prüfende Person daraus zusätzlich die richtige Modellvariante, Population, Kennzahl und den Wert ablesen können. Dafür nutzte sie Tabellenbeschriftung, Zeilentitel, Kohortenbezeichnungen und Spaltenreihenfolge auf der vollständig extrahierten Seite. Ein einzelner Suchtreffer von 1.200 Zeichen kann weniger Kontext enthalten. Alle Referenzwerte standen vor dem Docling-Lauf fest.

<a id="findings"></a>

## Ergebnisse

| Überprüfung | Workshop PDFium | Docling mit Tesseract |
| --- | ---: | ---: |
| Titel und DOI auf der erwarteten Seite | 2/2 | 2/2 |
| Vorgewählte Werte, die auf den beiden veröffentlichten Ergebnisseiten zuzurechnen sind | 8/8 | 8/8 |
| Vorgewählte Werte, die auf der nativen synthetischen Seite zuzurechnen sind | 4/4 | 4/4 |
| Vorgewählte Werte, die auf den gescannten Zwilling zurückzuführen sind | 0/4 | 4/4 |
| Synthetische Dokumente mit korrekter zweispaltiger Lesereihenfolge | 0/2 | 0/2 |

| CPU-Laufzeit und Speicher für alle 34 Seiten | PDFium 5.15.2 | Docling 2.157.0 |
| --- | ---: | ---: |
| Summe der Konvertierungszeiten je Dokument im zweiten Durchlauf | 0.474 s | 60.943 s |
| Verstrichene Gesamtzeit bei neuem Prozess und zwei Durchläufen | 1.143 s | 134.284 s |
| Höchster gemessener residenter Speicher (RSS) des Prozessbaums in beiden Durchläufen | 160.8 MiB | 3,212.9 MiB |

Gemessen wurde auf einem Intel Core Ultra 7 255H unter Linux/WSL2 mit Python 3.15.2, der CPU-Version von PyTorch 2.15.0, Heron Layout, TableFormer accurate und Tesseract 5.5.0 mit englischer Texterkennung. Abhängigkeiten und Modelle waren vor der Zeitmessung installiert. In beiden Durchläufen ergab die automatische Prüfung identische Werte. Die Laufzeiten gelten für diesen Rechner. [Maschinenlesbare Referenz](../../imaging/benchmarks/pdf_extraction_baseline.json)

Docling gab Tabellenzellen mit Zeilen- und Spaltenzuordnung zurück. Bei UNet++ blieb für Kolonpolypen beispielsweise der Unterschied zwischen **33.45%** IoU ohne Deep Supervision und **32.12%** mit Deep Supervision erkennbar. Beide Werte ließen sich auch aus dem PDFium-Text ablesen. Beim Scan lieferte PDFium eine leere Seite. Docling erkannte beide Modellnamen, beide Kliniken und alle vier Dice-Werte. [UNet++, Tabelle 3](https://arxiv.org/pdf/1807.10165v1#page=7)

Bei der weiteren Sichtprüfung fiel ein Fehler außerhalb der vorab ausgewählten Zellen auf. Auf derselben PraNet-Seite setzte Docling in Tabelle 3 drei Methodennamen in eine Zelle und ließ die nächsten beiden Namenszellen leer. Die Zahlen blieben erhalten. Bei PDFium stand jeder Name neben den zugehörigen Zahlen. Wer einen Wert allein aufgrund der Tabellenstruktur übernimmt, kann ihn dadurch dem falschen Modell zuschreiben. [PraNet, Tabelle 3](https://arxiv.org/pdf/2006.11392v4#page=7)

Die Stichprobe umfasst drei englischsprachige Artikel und einen gut lesbaren synthetischen Scan. Untersucht wurden Extraktion und Zuordnung auf ausgewählten Seiten. Die Prüfung deckte weder Patientendaten, schwer lesbare Scans oder andere Sprachen noch Suchrankings oder Chatbot-Antworten ab. Die inhaltliche Zuordnung prüfte eine Person.

<a id="indexing-decision"></a>

## Auswahl des Verfahrens bei der Indexierung

PDFium stellt zuerst den eingebetteten Text bereit. Der Indexierungsagent reiht gescannte Seiten und solche mit bereits geprüften Tabellenwerten zur weiteren Verarbeitung ein. Der Docling-Worker lädt das archivierte Dokument anhand seiner SHA-256-Prüfsumme, isoliert die betreffende PDF-Seite und führt Tesseract, Heron und TableFormer lokal aus. PostgreSQL erfasst die physische Seite, die gedruckte Tabellennummer, Zeile und Spalte (ab 1, einschließlich Kopfzeilen), die geprüften Bezeichnungen, die gelesene Tabellenbeschriftung und den Prüfstatus. Zusammengeführte Modellnamen oder andere Abweichungen werden zur Nachprüfung markiert.

Der Worker prüfte elf kuratierte Kennzahlen aus den Originalausgaben von fünf Artikeln. Acht wurden bestätigt, darunter beide UNet++-Kohorten, vier PraNet-Vergleiche, der Top-1-Fehler für ResNet-18 und die mAP für YOLO. In der Elektronenmikroskopie-Tabelle von U-Net enthielt die dritte extrahierte Zeile Werte der nachfolgenden Methode. Alle drei Zellen wurden zur Nachprüfung markiert. Die Katalogkarten behalten ihre ursprünglich geprüften Werte und Koordinaten auf der PDF-Seite. [U-Net, Tabelle 1 auf Seite 6](https://arxiv.org/pdf/1505.04597v1#page=6)

Für PDFium gelten 40 Sekunden pro Dokument und unter Linux ein Adressraumlimit von 768 MiB. Der Docling-Container erhält zwei CPUs und 5 GiB. Für den Unterprozess gilt je Seite eine Frist von 180 Sekunden. Die Modellgewichte in den festgelegten Versionen sind im Image enthalten. Docling Graph dient der nachgelagerten Extraktion von Entitäten und Beziehungen. [Grenzwerte für Worker](../../imaging/workshop_ml/pdf_text.py) · [Docling-Konvertierungsoptionen](https://docling-project.github.io/docling/usage/advanced_options/) · [Docling Graph](https://docling-project.github.io/docling-graph/)

Die Standardverteilung Docling 2.157.0 deklariert auch `pypdfium2` als Abhängigkeit. Wenn Sie den Parser der Anwendung auf diese Distribution umschalten, werden immer noch PDFium Bindungen installiert. [Angeheftete Paket-Metadaten](https://github.com/docling-project/docling/blob/v2.157.0/pyproject.toml)

<a id="repeat-the-comparison"></a>

## Vergleich wiederholen

Verwenden Sie einen isolierten Linux-Checkout mit Python 3.15.2, der festgelegten CPU-Umgebung des Workshops, einer C/C++-Werkzeugkette für Pakete aus dem Quellcode sowie Tesseract 5.5 mit Daten für englische Schrift- und Orientierungserkennung. Speichern Sie die drei oben verlinkten PDF-Fassungen als `msd.pdf`, `pranet.pdf` und `unetplusplus.pdf` in einem lokalen Verzeichnis. Das Testprogramm prüft deren Hashwerte. Artikel und extrahierte Volltexte bleiben in diesem Verzeichnis.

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

Jedes Verfahren läuft in einem neuen Prozess. Der erste Durchgang umfasst die Modellinitialisierung, der zweite verwendet das bereits geladene Modell. Der übergeordnete Prozess erfasst alle 20 ms den residenten Speicher des Prozessbaums einschließlich der OCR-Unterprozesse. Gemeinsam genutzte Speicherseiten können mehrfach gezählt werden. `run.json` enthält Laufzeiten je Dokument und Messwerte je Seite, `resources.json` die verstrichene Gesamtzeit und den höchsten gemessenen Speicherverbrauch. `inputs.json` identifiziert die verwendeten Eingabedateien. Für die inhaltliche Zuordnung stehen Prüfdateien je Seite bereit. [Testprogramm](../../imaging/benchmarks/pdf_extraction.py)
