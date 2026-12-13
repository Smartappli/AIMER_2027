<a id="scientific-search-and-the-athena-vocabulary"></a>

# Wissenschaftliche Suche und das Athena-Vokabular

[English](../knowledge.md) · [Français](../fr/knowledge.md) · [Nederlands](../nl/knowledge.md) · **Deutsch**

Welche Modelle kommen für eine Studie infrage, und welche Publikation belegt den Einsatz? Der Katalog verknüpft öffentlich zugängliche Arbeiten mit den installierten Modellen von timm, SMP und Ultralytics. Der Wissensdienst verwaltet Titel, Abstracts, Kennungen, Quellen- und Lizenzangaben, Modelle und die Bedeutung jedes Literaturverweises in einer eigenen PostgreSQL-19-Datenbank. Qdrant speichert pro Publikation eine UUID und einen dichten Vektor. Eine eigene Neo4j-Community-Datenbank bildet die Beziehungen zwischen Publikationen und Fachbegriffen für lokales GraphRAG ab. Die Datenbanken der Einrichtungen und der Speicher für medizinische Objekte werden getrennt betrieben.

<a id="choosing-models-for-a-study"></a>

## Modelle für eine Studie auswählen

Öffnen Sie den **Wissenschaftlichen Katalog** und beschreiben Sie Ihr Studienziel. Für die Frage *Welche Modelle könnten kolorektale Polypen auf Koloskopiebildern segmentieren?* wählen Sie Segmentierung, 2D-Bilder und Pixelmasken. Für die öffentliche Literaturrecherche können Sie zusätzlich `polyp segmentation colonoscopy` freigeben. Eine Modellkennung ist optional.

Unter **Modelle zum Vergleich** erscheinen bis zu drei Kandidaten, für deren konkretes Katalogmodell eine geprüfte Studie vorliegt. Im Beispiel wurden U-Net und U-Net++ auf CVC-ColonDB untersucht. Der Datensatz umfasst 380 Bilder aus 15 Sequenzen. Die Publikation dokumentiert einen für die Auswertung zurückgehaltenen Datensatz. Ob die Ergebnisse auf eine andere Klinik übertragbar sind, bedarf weiterer Belege. Öffnen Sie die verlinkte Textstelle, um Population und Kennzahlen beider Modelle zu prüfen. [Ausgewertete Studie, Seite 7](https://arxiv.org/pdf/2006.11392v4#page=7)

Die gewählte Perspektive bestimmt die Anschlussfrage und hebt ein Feld derselben Studie hervor. In der klinischen Perspektive steht die Studienpopulation im Vordergrund, in der Forschung die externe Validierung und in der Datenanalyse die berichteten Kennzahlen. Für Studienteams werden die Annotationen hervorgehoben. Die vollständige Studienkarte ist in jeder Ansicht verfügbar. Bei Klassifikationsstudien mit ImageNet und Detektionsstudien mit PASCAL VOC bleibt die ursprüngliche Datenbasis angegeben.

| Schritt | Ergebnis im Workshop |
| --- | --- |
| Aufgabe klären | Fragen auf Englisch, Französisch, Niederländisch oder Deutsch klären, ob Pixelmasken, Bildklassen, Objektbegrenzungsrahmen oder Polygone vorliegen. Bei unbekanntem Annotationstyp ist die Auswahlliste vorläufig. Passen die Annotationen nicht zur Aufgabe, bittet das Portal um Klärung. |
| Studien finden | Die lokale Suche verarbeitet die vollständige Forschungsfrage. PubMed sucht freigegebene Begriffe in Titeln und Abstracts, arXiv in Abstracts. Bleibt die Suche eines Agenten ohne Treffer, darf er sie einmal erweitern. Für private Quellen gilt die separate Passagensuche mit Zugriffsprüfung. |
| Modelle vergleichen | Der optionale lokale Generator vergleicht die bereitgestellten öffentlichen Nachweise passend zur Aufgabe. Der Server prüft die genannten Kennungen. Für einen Modellvorschlag ist eine geprüfte Studie zum konkreten Modell erforderlich. Für den Abgleich erkannter Fachbegriffe behandelt der Dienst den Studientitel und die Angaben zu Annotationen und Population als gemeinsamen Text. Ein Begriff kann also allein in den Annotationen vorkommen. Prüfen Sie in der Studienkarte, ob die Population zu Ihrer Frage passt und welche Annotationen die Studie tatsächlich verwendet hat. Der Dienst kontrolliert gesondert, ob der angeforderte Annotationstyp zur Aufgabe passt. Auch bei unbekanntem Thema oder abweichender Population kann das Portal Literatur für die weitere Recherche anzeigen. |

Für alle Ansichten gelten dieselben Anforderungen an die Belege. Treffer einer Live-Recherche erscheinen in der Antwort zur jeweiligen Anfrage. Die gemeinsame Literaturbibliothek wird separat über die konfigurierten Themen der Literaturüberwachung gepflegt. Erst wenn die Zuordnung zwischen Studie und Modell geprüft ist, können die Ergebnisse einen Modellvorschlag stützen. Das Register enthält acht geprüfte Modell-Studien-Paare für vier Modelle aus fünf Publikationen. Die Reihenfolge kennzeichnet Kandidaten für einen Vergleich in der Forschung. Welches Modell bei einer neuen Kohorte besser abschneidet, muss die Studie zeigen.

### Ergebnisse der öffentlichen Literatursuche lesen

Öffnen Sie unter einer Quelle die **Suchstrategie**. Dort sehen Sie den ersten Suchausdruck, eine eventuelle Erweiterung, die Filter der Quelle und das Ergebnis jedes Versuchs. Eine erfolgreiche Antwort kann aus dem Cache stammen. Bei einer leeren Auswahl liegen dem Portal für diesen Versuch keine anzeigbaren Datensätze vor. War die Quelle belegt oder die Antwort nicht verfügbar, ist die Trefferzahl unbekannt. Nach einer erfolgreichen PubMed-Suche öffnet **Diese Suche in PubMed fortsetzen** den erfassten öffentlichen Suchausdruck über die von PubMed dokumentierte Such-URL. [PubMed-Hilfe, permanenter Suchlink](https://pubmed.ncbi.nlm.nih.gov/help/#get-permalink)

Jeder Suchversuch fordert bis zu vier Datensätze von der Quelle an. Metadatenprüfung und Dublettenbereinigung können die Auswahl verkleinern. Die angezeigte Zahl beschreibt die Auswahl des Portals. Die Anzeige des genauen Suchausdrucks jeder Quelle folgt Punkt 8 von PRISMA-S. Für eine systematische Suche empfiehlt PRISMA-S unter Punkt 15, die Gesamtzahl der gefundenen Datensätze für jede Quelle zu erfassen. Die arXiv-API unterscheidet die Gesamtzahl der Treffer von der Zahl der Datensätze auf der zurückgegebenen Seite. [PRISMA-S, Punkte 8 und 15](https://doi.org/10.1186/s13643-020-01542-z) · [Handbuch zur arXiv-API, §3.3.1](https://info.arxiv.org/help/api/user-manual.html#331-feed-metadata)

### Ergebnisse derselben Studie vergleichen

Suchen Sie im Segmentierungskatalog nach `unet`. Wenn für zwei Modelle geprüfte Werte in derselben Spalte einer veröffentlichten Tabelle zur selben Studie vorliegen, erscheint ein Vergleich. Die Tabelle übernimmt das Maß und die Modellvarianten der Autoren. Folgen Sie dem Link in der Tabellenüberschrift zur Quellseite und öffnen Sie die Studienkarte für Angaben zur Population und zu den Grenzen der Validierung. ASU–Mayo gibt die IoU in Prozent an. CVC-ColonDB weist den mittleren Dice-Wert und die mittlere IoU getrennt aus. [ASU–Mayo, Tabelle 3](https://arxiv.org/pdf/1807.10165v1#page=7) · [CVC-ColonDB, Tabelle 2](https://arxiv.org/pdf/2006.11392v4#page=7)

Wenn die Frage ein Maß und eine externe Validierung vorgibt, zeigt der Vergleich nur dieses Maß aus den dafür ausgewählten Studien.

<a id="profile-the-input-data-on-site"></a>

### Eingabedaten vor Ort beschreiben

Wählen Sie für einen Probelauf **Fiktives Eingabeprofil herunterladen (JSON)**. Laden Sie die Datei hoch und prüfen Sie sie für die Segmentierung. Der Bericht weist eine Maske für zwei Trainingsbilder aus. Für den Validierungsfall fehlt ein Pseudonym, daher lässt sich seine Überschneidung mit der Trainingsgruppe nicht beurteilen.

Die Abdeckung gibt an, wie viele der analysierten Bilder die erwartete Annotation besitzen. Bei der Zählung sind das Bilder mit Objektannotationen. Bei Profilen der Versionen 2 und 3 beziehen sich Bildabmessungen und Abdeckung auf die Trainingsbilder. Gemischte Formate, falsch ausgerichtete Segmentierungsmasken und fehlende Annotationen können gemeinsam auftreten.

Wählen Sie **Profil ohne Suche prüfen**, bevor Sie Suchtext eingeben. Der Bericht erscheint im Portal und Ihre Auswahl bleibt erhalten. Wählen Sie für eine anschließende Suche das Profil erneut und geben Sie etwaige Suchbegriffe oder den Modellnamen noch einmal ein. Geben Sie bei ausgewählter privater Wissensbasis auch die private Frage ein und wählen Sie **Suchen**.

Das Formular akzeptiert ein aggregiertes JSON-Profil der Version 1, 2 oder 3 mit höchstens 4.096 Byte. Bei einem abgelehnten Upload erklärt die Meldung neben der Dateiauswahl, wie Sie die Eingabe korrigieren können. Gültige Auswahlwerte bleiben beim Austausch der Datei ausgewählt.

Erstellen Sie ein lokales Manifest mit der Liste `cases`. Jeder Fall enthält einen relativen `image`-Pfad. Optional sind eine `mask`, eine Klasse für das gesamte Bild (`label`) oder Referenzrahmen je Ebene (`planes`) im [Format für den Zählbenchmark](benchmark.md#evaluate-a-private-dataset). Führen Sie den folgenden Befehl in der Bildgebungsumgebung aus und fügen Sie die erzeugte JSON-Datei dem Katalogformular bei.

```sh
uv run --locked python -m workshop_ml.input_profile /site/study/manifest.json > input-profile.json
```

Das lokale Profiling erfasst Bildanzahl, Format, Spannweiten der Breite, Höhe und Schichtzahl sowie Abdeckung durch Annotationen und Ausrichtung von Bildern und Masken. Es nutzt dieselben Leser und Ausrichtungsprüfungen wie das Segmentierungstraining. Beim Upload akzeptiert das Portal nur das versionierte Schema mit numerischen Aggregaten. Für die Kataloganfrage bestimmt das Profil die Annotationskategorie und den Prüfstatus. Es überschreibt die Formatwahl im Formular, wenn die Bilder ein einziges Format haben. Gemischte Formate, unvollständige Referenzannotation oder verschobene Masken lösen eine Aufforderung zur Datenprüfung aus. Klassennamen, Pfade, Pixel und DICOM-Kennungen bleiben vor Ort. Korrektheit der Annotationen und Unabhängigkeit der Kohorte müssen gesondert beurteilt werden.

#### Patientengruppen vor der Modellierung vergleichen

Verwenden Sie für jede Partition ein eigenes Manifest. Tragen Sie für jeden Fall ein lokales Pseudonym als Text im Feld `patient` ein. Verwenden Sie für dieselbe Person in allen verglichenen Dateien dasselbe Pseudonym. Geben Sie eines oder beide der optionalen Manifeste an.

```sh
uv run --locked python -m workshop_ml.input_profile /site/train/manifest.json --validation-manifest /site/validation/manifest.json --test-manifest /site/test/manifest.json > input-profile.json
```

Die Angaben zu Formaten und Annotationen beziehen sich auf die Trainingsbilder. Der Bericht in Version 2 ergänzt für jede angegebene Partition die Anzahl der Fälle, der verschiedenen angegebenen Pseudonyme und der Fälle ohne Pseudonym. Für jedes Partitionspaar zählt er die gemeinsamen Pseudonyme. Der Katalog zeigt diese aggregierten Angaben lokal an. Profile der Version 1 bleiben lesbar.

Ergänzen Sie den Befehl für getrennte Manifeste um `--compare-files`, um ein Profil der Version 3 zu erstellen. Das Werkzeug liest die Bilddateien vor Ort vollständig und zählt für jedes Partitionspaar die unterschiedlichen gemeinsamen SHA-256-Werte. Nur die Anzahlen stehen in `file_overlaps`. Prüfen Sie Kopien vor der Auswertung. Null bedeutet, dass keine exakte Kopie gefunden wurde. Neu kodierte Bilder können unentdeckt bleiben. Bei älteren Profilen fehlt diese Prüfung.

Mit `--compare-pixels /site/review/pixels.json` im Befehl für getrennte Manifeste finden Sie identische Pixel auch bei unterschiedlichen Dateimetadaten. Wählen Sie eine neue Datei in einem vorhandenen lokalen Verzeichnis. `pixel_overlaps` zählt für jedes Partitionspaar die unterschiedlichen dekodierten Pixelfelder, die in beiden vorkommen. Bewahren Sie diesen Bericht vor Ort auf. Das Profil auf der Standardausgabe bleibt unverändert. Die Dekodierung aller Bilder kostet Zeit. Andere Ansichten, Ausschnitte oder verlustbehaftete Kompression können der Prüfung entgehen. [Methode und Grenzen (Französisch)](../plans/decisions-atelier.fr.md)

Falls Kopien gedreht oder gespiegelt wurden, verwenden Sie `--compare-pixels /site/review/pixels.json --compare-orientations`. Der lokale Bericht erhält Version 2. `orientation_overlaps` fasst das Original, Drehungen in 90-Grad-Schritten und Spiegelungen zu einer Gruppe zusammen. Bei einem Volumen müssen alle Schichten in derselben Reihenfolge mit derselben Transformation übereinstimmen. Enthalten beide Partitionen ein Bild und sein davon abweichendes Spiegelbild, zählt `pixel_overlaps` zwei Bilder und `orientation_overlaps` eine Gruppe. Addieren Sie diese Zahlen nicht. Diese Prüfung durchläuft die Pixel achtmal.

Zwei Trainingsbilder und ein Testbild von Patient `A` ergeben beispielsweise ein gemeinsames Pseudonym. Bei einem fehlenden oder leeren Pseudonym lässt sich die Überschneidung für diesen Fall nicht bestimmen. Der Vergleich unterscheidet Groß- und Kleinschreibung und ignoriert Leerraum am Anfang und Ende. Verschiedene Pseudonyme für dieselbe Person können eine Überschneidung verdecken. Die Prüfung vergleicht die Angaben in den Manifesten. Für die Aufteilung und die Beurteilung der Unabhängigkeit der Kohorten ist das Studienprotokoll maßgeblich. CLAIM verlangt die Angabe der Ebene, auf der die Partitionen voneinander getrennt sind. [CLAIM 2024, item 20](https://rsna.github.io/claim/item-20.html)

**Eine automatische Auswertung zur Prüfung anhalten**

Mit einem Validierungs- oder Testmanifest stoppt `--fail-on-overlap` die Verarbeitung bei gemeinsamen Patientenpseudonymen oder einem Treffer in einem aktivierten Bildvergleich. Mit `--require-pseudonyms` stoppt sie bei fehlenden oder leeren Pseudonymen. Beide Optionen lassen sich einzeln verwenden. Der folgende Befehl prüft Pseudonyme und exakte Dateikopien im Verzeichnis `imaging/`.

```sh
uv run --locked python -m workshop_ml.input_profile /site/train/manifest.json --test-manifest /site/test/manifest.json --compare-files --fail-on-overlap --require-pseudonyms > input-profile.json
```

Starten Sie den nächsten Schritt nur bei Rückgabecode `0`. Code `3` bedeutet, dass mindestens eine der gewählten Bedingungen verletzt wurde. Das JSON-Profil und der gegebenenfalls angeforderte lokale Pixelbericht bleiben verfügbar. Die Fehlerausgabe nennt die betroffenen Partitionen und Prüfungen. Andere Rückgabecodes weisen auf einen Fehler hin. Eine erfolgreiche Prüfung garantiert keine Trennung auf Patientenebene.

**Bilder aus zwei Zeiträumen vor Ort vergleichen**

Vergleichen Sie im Verzeichnis `imaging/` zwei Kohorten ohne gemeinsame Patientenpseudonyme. Geben Sie für jeden Fall `image` und `patient` an. Verwenden Sie dieselbe Aufnahmemodalität und Intensitätsskala.

```sh
uv run --locked python -m workshop_ml.image_drift /site/reference/manifest.json /site/current/manifest.json
```

Im lokalen JSON-Bericht zählt jede Person gleich viel. Der Bericht vergleicht Intensität und Kontrast je Kanal vor der Normalisierung für das Modell. `change` gibt den aktuellen Mittelwert abzüglich des Referenzmittelwerts an. `wasserstein` kann auch bei gleichen Mittelwerten Unterschiede aufzeigen. Bewahren Sie den Bericht vor Ort auf. Prüfen Sie die Modellleistung gesondert. [Methode und Rechenbeispiel auf Französisch](../plans/derive-imagerie.fr.md)

Für die automatische Prüfung können Sie `--min-patients` je Kohorte sowie `--max-intensity-w1` oder `--max-contrast-w1` je Kanal angeben. Jeder Grenzwert ist optional. Legen Sie die Werte vor Ort fest, bevor Sie den aktuellen Zeitraum auswerten. Bei einer Grenzwertverletzung schreibt der Befehl den Bericht mit den Gründen unter `review.outside_limits` und endet mit Code `3`. Code `2` weist auf einen Eingabe- oder Aufruffehler hin. Code `0` bezieht sich nur auf die angeforderten Prüfungen.

Mit `--by-site-device` vergleichen Sie jeden Standort und jedes Gerät am jeweiligen Standort. Geben Sie je Fall feste Kürzel für `site` und `device` an, etwa `nord` und `scope1`. Sie erscheinen im lokalen Bericht. Vermeiden Sie Namen und Seriennummern. Der Wert `null` beim Gerät kennzeichnet die Standortbilanz. Gruppen mit fehlendem Zeitraum oder inkompatiblen Bildformaten bleiben sichtbar. Bei aktiven Grenzwerten lösen sie auch bei stabilem Standortmittelwert eine Prüfung aus.

Ergänzen Sie für die binäre Segmentierung `--by-site-device` um `--with-segmentation`. Geben Sie auf der obersten Ebene beider Manifeste dieselben Werte für `checkpoint_sha256` und `protocol_sha256` sowie für jeden Fall die Dateien `mask` und `prediction` an. Der Befehl vergleicht die angegebenen Prüfsummen. Er ermittelt den Dice-Wert für positive Fälle, den Anteil positiver Fälle ohne Überlappung und den Anteil negativer Fälle mit Fehlalarm. Geben Sie für `--max-dice-drop`, `--max-no-overlap-rise` oder `--max-fp-rise` absolute Änderungen zwischen 0 und 1 an. Eine fehlende Differenz erhält den Wert `null` und erfordert bei aktivem Grenzwert eine Prüfung. `--min-patients` prüft auch jede Referenzklasse einzeln.

[Acht Rätsel mit synthetischen Bildern](drift-lab.md). Zwei Kameras verändern sich in entgegengesetzte Richtungen. Der Wert des Standorts bleibt gleich. Welche Kamera prüfen Sie?

<a id="watch-retrieve-and-index-research-pdfs"></a>

## Neue Publikationen verfolgen, PDFs abrufen und indexieren

PDFium indexiert zuerst den eingebetteten Text. Docling verarbeitet Seiten, bei denen ein Scan vermutet wird, und Tabellen, auf die geprüfte Studienkarten verweisen. [Vergleich der PDF-Extraktion](pdf-extraction.md)

Der optionale Dienst `literature-watch` pflegt eine gemeinsame Bibliothek wiederverwendbarer wissenschaftlicher PDFs. Er läuft beim Start und anschließend standardmäßig einmal täglich. Konfigurieren Sie `LITERATURE_OBJECT_ACCESS_KEY` und `LITERATURE_OBJECT_SECRET_KEY` für den eigenen RustFS-Dienst. Hinterlegen Sie als `UNPAYWALL_EMAIL` einen institutionellen Kontakt, um bei Bedarf über die DOI nach einer offenen Fassung zu suchen. Vor der Auslieferung eines archivierten PDFs prüft das Portal die Mitgliedschaft.

In `.env` legt `LITERATURE_SOURCES` die öffentlichen Quellen fest. Die Voreinstellung lautet `arxiv,pubmed`. Mit `LITERATURE_SOURCES=arxiv,pubmed,europepmc,doaj,openalex,crossref` aktivieren Sie alle fünf Suchdienste und die Prüfung auf Aktualisierungen über Crossref.

Europe PMC durchsucht biomedizinische Zeitschriftenartikel. DOAJ findet Beiträge aus Open-Access-Zeitschriften mit öffentlich beschriebenem Begutachtungsverfahren. OpenAlex erschließt Zeitschriften aus verschiedenen Fachgebieten und kann einen optionalen `OPENALEX_API_KEY` verwenden. Das Portal kennzeichnet Zeitschriftenartikel, im DOAJ indexierte Artikel und von OpenAlex als zurückgezogen gekennzeichnete Publikationen. Prüfen Sie den Publikationstyp und die Angaben der Zeitschrift, um die Begutachtung eines einzelnen Artikels zu bestätigen. [Europe PMC](https://europepmc.org/RestfulWebService) · [DOAJ-Aufnahmekriterien](https://doaj.org/apply/guide/) · [OpenAlex](https://help.openalex.org/data/works/attributes/)

Bei aktiviertem arXiv-Dienst prüft die Literaturüberwachung bekannte arXiv-Kennungen auch dann, wenn die Artikel bei der Stichwortsuche nicht mehr erscheinen. Neue Fassungen gelangen in die Warteschlange für den PDF-Abruf. Bei aktiviertem Crossref-Dienst sucht die Überwachung für die gespeicherten DOI nach gemeldeten Korrekturen und Rücknahmen. Die gemeinsame Bibliothek lädt eine PDF-Datei herunter, wenn eine Kopie mit einer zugelassenen Lizenz vorliegt. [Aktualisierungen bei Crossref](https://www.crossref.org/documentation/crossmark/)

```sh
docker compose --profile literature-watch up -d --build knowledge knowledge-rustfs literature-watch document-indexer
docker compose logs literature-watch document-indexer
```

| Agent | Eingabe und Übergabe |
| --- | --- |
| Literaturüberwachung | Erfasst arXiv-, PubMed- und DOI-Referenzen aus dem Katalog anhand ihrer Kennung. Die Themensuche ergänzt bis zu vier aktuelle Treffer je aktiviertem Dienst und öffentlichem Thema. Standardthemen sind Segmentierung, Klassifikation und Zählung. |
| Artikelabruf | Prüft die Lizenzmetadaten der arXiv-Version oder ermittelt anhand der PMID den offiziellen Datensatz in PMC Open Data. Über DOI und Unpaywall lassen sich weitere offene Fassungen finden. Der Agent lädt das PDF über HTTPS, speichert es unter seiner SHA-256-Prüfsumme in RustFS und dokumentiert Quell-URL und Lizenznachweis. |
| Artikelindexierung | Liest die gespeicherte Datei, prüft die Prüfsumme und extrahiert den Text in einem ressourcenbegrenzten Unterprozess. PostgreSQL speichert die Textstellen mit Seitenangabe, Qdrant die zugehörigen Vektoren für die aktive Katalogprojektion. Nach einem Neuaufbau des Katalogs können bereits erfasste Dokumente erneut indexiert werden. |
| Seitenverarbeitung mit Docling | Verarbeitet einzelne Seiten aus der Warteschlange des nativen Indexers. Tesseract erkennt Text auf Rasterseiten. Der Tabellenleser gleicht Tabellennummer, Wert, Modellzeile, Spaltenüberschrift und gegebenenfalls Kohortenbezeichnung mit der geprüften Ausgabe ab. Bei einem Fehler kann die betroffene Seite einzeln erneut verarbeitet werden. |

Unter **Studiennachweise → Berichtete Kennzahlen** finden Sie zu jeder Kennzahl die PDF-Seite, die gedruckte Tabellennummer sowie Zeile und Spalte. Die Zählung beginnt bei eins und schließt Kopfzeilen ein. Über die Zelle gelangen Sie zur Originalseite. Für eine Bestätigung durch Docling müssen SHA-256-Prüfsumme und Tabellenkoordinaten exakt mit der geprüften Ausgabe übereinstimmen. Bei mehrdeutigen Zellen bleibt das geprüfte Zitat erhalten und die Zelle wird zur Nachprüfung markiert. Normale OCR-Textstellen sind in den PDF-Suchergebnissen gekennzeichnet.

Die Literaturüberwachung stellt auch die Kennungen bereits geprüfter Publikationen für den lizenzkonformen Abruf in die Warteschlange. Wenn eine autorisierte lokale Kopie der geprüften Ausgabe vorliegt, kontrolliert der folgende Befehl deren Tabellen. Er speichert nur die Beobachtungen zu den Kennzahlen in PostgreSQL. Die lokale PDF-Datei bleibt außerhalb des gemeinsamen Volltextarchivs.

```sh
docker compose --profile literature-watch run --rm -v "/site/papers:/papers:ro" document-indexer \
  python -m workshop_ml.pdf_enrichment --evidence-pdf /papers/article.pdf
```

Das Worker-Image enthält OCR-Daten für Deutsch, Englisch, Französisch und Niederländisch. Mit `DOCLING_OCR_LANGUAGES` wählen Sie eine kommagetrennte Teilmenge von `eng,fra,nld,deu`. Bereits erfasste Dokumente mit oder ohne eingebetteten Text werden im nächsten Indexierungslauf erneut betrachtet. `kb.pdf_enrichment` erfasst ausstehende Seiten und den jeweils letzten Fehler. `kb.metric_extraction` dokumentiert jede Zellprüfung anhand der Dokumentprüfsumme und der Koordinaten. [Geprüfte Kennzahlendefinitionen](../../imaging/evidence/study-cards.json)

Tragen Sie die öffentlichen Suchbegriffe kommagetrennt in `LITERATURE_WATCH_TOPICS` ein und das Prüfintervall in Sekunden in `LITERATURE_WATCH_INTERVAL`. Die Überwachung erfasst eine begrenzte Auswahl neuer Treffer. Mit `docker compose --profile literature-watch run --rm literature-watch python -m workshop_ml.literature_watch --topic "polyp segmentation" --limit 4` starten Sie einen einzelnen Durchlauf. `LITERATURE_LIVE=0` pausiert den Abruf. Bereits indexierte Passagen bleiben lokal durchsuchbar.

Mit `docker compose --profile literature-watch run --rm literature-watch python -m workshop_ml.literature_watch --catalog-only --limit 4` indexieren Sie den vorhandenen öffentlichen Katalog ohne Themensuche. Pro Durchlauf versucht der Dienst bis zu vier Downloads und indexiert bis zu vier geeignete PDFs. Weitere Durchläufe setzen die Warteschlange fort und verwenden bereits gespeicherte PDFs wieder. Vor dem Download prüft der Dienst die Lizenz der neuesten nummerierten PMC-Version.

Für die automatische Aufnahme in die gemeinsame Bibliothek sind Kopien unter CC0, CC BY und CC BY-SA zugelassen. Der Abrufdienst prüft HTTPS-Ziele und Weiterleitungen gegen die konfigurierten wissenschaftlichen Hosts. Einen institutionellen Repository-Host können Sie bei Bedarf in `LITERATURE_PDF_HOSTS` ergänzen. Führt der Link zu einer Verlagsanmeldung oder lässt sich die DOI nicht auflösen, bleibt der Abruf offen. Für fehlende Kopien ist nach sieben Tagen, bei vorübergehenden Fehlern nach einer Stunde ein neuer Versuch im nächsten Zyklus möglich. Jeder Worker sperrt jeweils einen Warteschlangeneintrag. Der Bearbeitungsstand bleibt über Neustarts erhalten. [arXiv-Lizenzen](https://info.arxiv.org/help/license/index.html) · [Verteilung und Lizenzen bei PMC](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/) · [Unpaywall](https://unpaywall.org/products/api)

Findet der Katalog passende PDF-Textstellen, kann er daraus eine Zusammenfassung erstellen. Jede Aussage verweist auf den zugehörigen Auszug und die Seite der archivierten Datei. Der Beleg nennt die veröffentlichte Version, sofern bekannt, oder die SHA-256-Prüfsumme der Datei. Ist die Generierung nicht verfügbar, zeigt der Katalog die gefundenen Auszüge an.

Suchen Sie im Katalog nach einem Thema und öffnen Sie **Passagen aus der wissenschaftlichen PDF-Bibliothek**. Jeder Auszug nennt die Seite und verlinkt auf das archivierte PDF. Prüfen Sie vor dem Anlegen einer Studienkarte das Studiendesign. Aus Schlüsselwörtern allein lassen sich weder Annotationsverfahren noch Kennzahlen oder eine externe Validierung des Modells ableiten. PDFs ohne extrahierbaren Text tragen den Status `no_text`. Sichern Sie RustFS-Bucket, PostgreSQL und Qdrant gemeinsam. Den Bearbeitungsstand können Sie in PostgreSQL abfragen.

```sql
SELECT status, count(*) FROM kb.literature_watch GROUP BY status ORDER BY status;
SELECT pid, doi, license, sha256, indexed_at, last_error FROM kb.literature_watch ORDER BY seen_at DESC LIMIT 20;
```

<a id="workspace-knowledge-bases"></a>

## Wissensbasen im Arbeitsbereich

Bei einer ungültigen Eingabe bleibt der Einstellungsbereich geöffnet. Über die Links in der Fehlerübersicht gelangen Sie zu den betroffenen Feldern. Korrigieren Sie diese und speichern Sie erneut. Während der Korrektur gelten die zuvor gespeicherten Zugriffsrechte.

Wählen Sie unter **Forschungsquellen** ein Format und dann **Quellen filtern**, um die aktuellen Texte oder PDF-Ausgaben anzuzeigen. Jede Seite enthält bis zu 20 Quellen, sortiert nach Titel und bei gleichem Titel nach Dokument-ID. Die Links zur vorigen und zur nächsten Seite behalten das gewählte Format bei. Die Liste verwendet Titel, Kennungen und PDF-Versionsnummern. Private Fragen werden getrennt über das Suchformular gesendet. Das GOV.UK Design System empfiehlt Links zur vorigen und nächsten Seite für die Navigation durch mehrere Seiten. [GOV.UK Design System, Pagination](https://design-system.service.gov.uk/components/pagination/)

Melden Sie sich auf der Subdomain Ihres Krankenhauses oder Teams an und öffnen Sie **Wissenschaftlicher Katalog → Wissensbasen des Arbeitsbereichs**. Jedes Mitglied kann eine Wissensbasis mit der Sichtbarkeit **Persönlich** oder **Gruppe** erstellen. Nur der Ersteller hat Zugriff auf eine persönliche Wissensbasis. Für eine Gruppenbasis wählt der Ersteller die Leser aus den aktiven Mitgliedern des Arbeitsbereichs aus. Nur der aktuelle Eigentümer kann eine Wissensbasis mit der Sichtbarkeit **Gesamter Arbeitsbereich** erstellen und verwalten. Alle Mitglieder können sie lesen. Wer zwei Krankenhäusern angehört, hat in jedem eigene Wissensbasen und Zugriffsrechte.

Sie können auch ein PDF mit durchsuchbarem Text (bis zu 24 MiB) in eine Wissensbasis des Arbeitsbereichs hochladen. Beim Ersetzen entsteht eine neue Version. Die Suche verwendet die aktuelle Version. Jeder zitierte Satz verlinkt auf die Seite im verschlüsselten Original. Frühere Belege öffnen weiterhin ihre ursprüngliche Version, solange der Leser Zugriff hat.

Öffnen Sie neben einem PDF-Zitat die **Versionsdetails**. Dort sehen Sie, ob die zitierte Fassung aktuell ist oder ersetzt wurde. Der Versionsverlauf verlinkt die verfügbaren Fassungen dieser PDF-Datei in derselben Wissensbasis. Jede Fassung behält ihren Link zur zitierten Seite und ihren SHA-256-Prüfwert. Der Verlauf greift auf Dokumentmetadaten zu und lädt keine weiteren PDF-Dateien. Damit übertragen wir die W3C-Empfehlungen zur Versionskennzeichnung und zum Versionsverlauf auf Quellen in privaten Arbeitsbereichen. [W3C-Empfehlung 7](https://www.w3.org/TR/dwbp/#VersioningInfo) · [W3C-Empfehlung 8](https://www.w3.org/TR/dwbp/#VersionHistory)

Um eine Textstelle aus der Quellenansicht zu zitieren, kopieren Sie die Adresse des Links **Textstelle 2** über das Kontextmenü des Browsers. Das Fragment bezeichnet die Textstelle in der geöffneten Fassung. Bei einer PDF-Datei öffnet **PDF-Seite 5** die beim Einlesen erfasste physische Seite. Die erste physische Seite zählt als Seite 1. Fehlt die Seitenangabe, erscheint **PDF-Seite nicht verfügbar** und der Link zur extrahierten Textstelle bleibt zugänglich. Zum Öffnen des kopierten Links ist Zugriff auf die Wissensbasis erforderlich. [RFC 3986, § 3.5](https://www.rfc-editor.org/rfc/rfc3986#section-3.5) · [RFC 8118, § 3](https://www.rfc-editor.org/rfc/rfc8118#section-3)

Für eine generierte Zusammenfassung innerhalb einer Wissensbasis setzen Sie `WORKSPACE_SYNTHESIS_URL` auf den Ollama-Server der Einrichtung und `WORKSPACE_SYNTHESIS_MODEL` auf ein dort installiertes Modell. Das Portal verwendet Textstellen, auf die der Leser Zugriff hat. Bei Standardeinstellungen oder wenn das Modell nicht erreichbar ist, zeigt es die ausgewählten Sätze mit dem jeweiligen Quellenbeleg.

Dasselbe Modell prüft jede Aussage anhand ihrer einzelnen Belegstelle und bestimmt die Sprache der Aussage. Das Portal übernimmt Aussagen, die das Modell in der gewünschten Sprache als belegt einstuft. Besteht keine Aussage die Prüfung oder fällt der Dienst aus, zeigt das Portal die Originalsätze mit ihren Quellen.

1. Legen Sie beim Erstellen den Namen und die Sichtbarkeit fest. Bei einer Gruppenbasis kann der Ersteller unter **Einstellungen der Wissensbasis → Lesezugriff für Gruppenmitglieder** jederzeit Leser hinzufügen oder entfernen. Nach dem Speichern gilt die Änderung beim nächsten Öffnen der Basis, beim Lesen einer Quelle oder bei einer Suche.
2. Wählen Sie **Forschungsquelle hinzufügen**. Geben Sie einen Titel ohne personenbezogene Angaben und Forschungstext ein, den Sie teilen dürfen. Pro Quelle sind bis zu 16.000 Zeichen und 64 Passagen möglich. Die institutionelle Verschlüsselung bindet den unveränderlichen Text an Mandant, Wissensbasis und Dokument-UUID. Beim Kopieren des verschlüsselten Texts in eine andere Basis schlägt die Prüfung fehl. PostgreSQL speichert den verschlüsselten Text mit den Quellenmetadaten. Richten Sie vor dem Hinzufügen von Quellen dieselben institutionellen Schlüssel ein wie für medizinische Objekte. [Verschlüsselung und Signaturprüfung](architecture.md#how-medical-records-are-encrypted-and-signed)
3. Stellen Sie eine private Frage in der Wissensbasis oder wählen Sie die Basis im wissenschaftlichen Katalog aus. Das Portal führt die Ranglisten für Wörter, Zeichentrigramme und, sofern aktiviert, semantische Treffer mit BGE-M3 zusammen. Der lokale Embedding-Server erhält die Frage oder den Quelltitel und die zu indexierende Passage. Qdrant speichert Vektoren mit 1.024 Dimensionen, deren Koordinaten mit dem Schlüssel der Wissensbasis transformiert werden. Die Antwort zitiert bis zu drei Sätze aus Quellen, auf die der Leser Zugriff hat.
4. Öffnen Sie ein Zitat und vergleichen Sie es mit dem Quelltext. Bei jedem Quellenabruf und jeder Suche prüft das Portal die aktuelle Mitgliedschaft im Mandanten und das Leserecht für die Wissensbasis. Eine zurückgezogene Quelle verschwindet sofort aus Leseansicht, Zitaten und Wortsuche. Bei einem Qdrant-Ausfall funktioniert die Wortsuche weiterhin. Führen Sie im Portal `python manage.py sync_workspace_knowledge` aus, um ausstehende Vektoren zu schreiben und zurückgezogene Einträge zu bereinigen. Verwenden Sie nach dem Wiederherstellen der privaten Vektorsammlung `--rebuild`. Eine leere Basis lässt sich entfernen, sobald alle zurückgezogenen Einträge bereinigt sind.

Gruppenleser können die Wissensbasis durchsuchen und zitierte Quellen öffnen. Der Ersteller verwaltet die Leserliste, fügt Quellen hinzu oder zieht sie zurück und kann den Zugriff auch während einer Sitzung entziehen. Jede weitere Anfrage prüft die gespeicherten Rechte, auch beim Aufruf eines direkten Zitatlinks. Bearbeiten Sie die Leserliste auf der Subdomain des Krankenhauses oder Teams, dem die Wissensbasis gehört.

Aktivieren Sie die private semantische Suche unabhängig von der Textgenerierung über `WORKSPACE_EMBEDDING_URL` im Portal. Tragen Sie die interne Adresse des institutionellen Ollama-Servers ein, auf dem `bge-m3:567m` installiert ist. Wenden Sie die Migrationen an und führen Sie im Portal `python manage.py sync_workspace_knowledge` aus, um bestehende Quellen zu indexieren und ausstehende Vorgänge fortzusetzen. Bei leerer Adresse bleiben die Wortsuche in PostgreSQL und die Trigrammsuche in Qdrant aktiv. Fällt Qdrant aus, kann PostgreSQL weiterhin Worttreffer liefern.

Qdrant speichert undurchsichtige Quellen- und Passagenkennungen, Zugriffsbereiche, schlüsselabhängige dünn besetzte Trigrammvektoren und optional dichte BGE-M3-Vektoren mit je Wissensbasis transformierten Koordinaten. Schützen Sie die Indizes als vertrauliche abgeleitete Daten. Zur Wiederherstellung benötigen Sie zusammengehörige Sicherungen von Datenbank, Schlüsselregister und Vektoren. [Eingeschränkter Abruf](../../website/workspace_search.py) · [Drei-Krankenhaus-Isolations- und Erholungstests](../../website/test_workspace_knowledge.py)

In der Quellenliste öffnet **Quelle zurückziehen** eine Bestätigungsseite mit der Wissensbasis und dem Titel. Die Rücknahme betrifft die gewählte Textquelle oder sämtliche Ausgaben der PDF-Reihe in dieser Wissensbasis. Links zu den betroffenen Quelleneinträgen, Textstellen und PDFs funktionieren danach nicht mehr. Wählen Sie **Abbrechen**, um mit demselben Formatfilter zur vorherigen Listenseite zurückzukehren, oder **Rücknahme bestätigen**, um fortzufahren. Das Portal prüft die Verwaltungsrechte bei der Bestätigung erneut. Dieser Schritt folgt der W3C-Empfehlung zum Löschen gespeicherter Datensätze. [WCAG 2.2, Kriterium 3.3.4](https://www.w3.org/WAI/WCAG22/Understanding/error-prevention-legal-financial-data.html)

<a id="how-retrieval-works"></a>

## Wie der Katalog Quellen findet

Die [Architektur der Literatursuche](architecture.md#scientific-search-and-evidence) zeigt, wie die lokalen Datenbanken, die beiden öffentlichen Suchdienste und der optionale lokale Generator zu einer Antwort beitragen.

1. Bei einem Architekturnamen sucht das Portal direkt im installierten Modellkatalog. Bei einem Forschungsthema durchsucht PostgreSQL Titel und Abstracts per Volltextsuche. Qdrant ordnet dieselben Publikationen nach Kosinusähnlichkeit. Die latente semantische Indexierung bestimmt aus den Texten eine Basis mit 64 Dimensionen, bei kleineren Korpora auch weniger. Die Berechnung läuft lokal ohne Zugangsdaten für einen externen Embedding-Dienst.
2. Ist ein Vokabular installiert, ordnet der Dienst normalisierte Ausdrücke, Synonyme und Codes den OMOP-Konzepten zu. Eine parametrisierte Cypher-Abfrage in Neo4j verfolgt direkte Erwähnungen, unmittelbare Unterbegriffe aus SNOMED CT oder aktive `Maps to`-Beziehungen und anschließend die Zitation vom Artikel zum Modell. Die Antwort nennt Publikation, Ausgangs- und Zielcode, Beziehung und Vokabularversion. Ob eine Erwähnung einen Studienbefund stützt, lässt sich erst im Zusammenhang beurteilen.
3. Die reziproke Rangfusion führt Treffer aus Volltext-, Vektor- und Graphensuche zusammen. Bei einer Frage zu einem bestimmten Begriff lässt sich der lokale Pfad im Graphen nachvollziehen. Für eine Übersicht über gemeinsame Themen aller Publikationen wären übergreifende Zusammenfassungen nötig. Der Benchmark misst den Abruf für einzelne Forschungsfragen. [GraphRAG-Abfragemodi](https://microsoft.github.io/graphrag/query/overview/) · [Hybridsuche mit Qdrant](https://qdrant.tech/documentation/search/hybrid-queries/)
4. Parallel zum Katalogagenten arbeitet für jeden aktivierten Suchdienst ein eigener LangChain-Agent. Jeder öffentliche Agent kann eine erfolgreiche Suche ohne Treffer einmal erweitern. arXiv durchsucht Abstracts, PubMed Titel und Abstracts. Jeder hat eine 16-Sekunden-Gesamtfrist. Der Evidenzagent vergleicht die gespeicherten Studienkarten mit der freigegebenen Quelldatei. Wenn eine aktuelle Suche keine überprüften Ergebnisse enthält, sucht der Katalog nach kuratierten Studien und priorisiert verifizierte Karten. Öffentliche Entdeckungen erscheinen unter ihrem Anbieter mit kanonischen Links.

Findet die Live-Suche dieselbe Publikationskennung wie der Katalog, kennzeichnet der Evidenzagent die Fundstelle. Die Kennung belegt den Suchweg. Für die Eignung des Modells zählen die untersuchte Population und die in der Studienkarte belegten Ergebnisse. Neu entdeckte Arbeiten benötigen eine geprüfte Modellzuordnung, bevor sie eine Empfehlung stützen.

### Automatische Agentenauswahl

`/recommend` verwendet standardmäßig RAG und nennt den gewählten Agenten in `route`. Bei *Welche Modelle für Polypen mit externer Validierung und Dice?* durchsucht KAG den Katalog und die Ontologie. Jede angeforderte Angabe muss für dasselbe Modell in derselben geprüften Studie belegt sein. Eine benannte Metrik erfordert eine zitierte Tabellenzelle.

Wenn `OLLAMA_URL` gesetzt ist, verwenden die RAG-Synthese und CAG standardmäßig das lokale Modell MedGemma 2 26B. Knowledge lädt das 26B-Modell beim Start im Hintergrund und hält es zwischen Anfragen im Speicher. Mit `OLLAMA_PRELOAD=0` wird es bei Bedarf geladen. Installieren Sie es mit `docker compose exec ollama ollama pull medgemma2:26b` auf dem Ollama-Server. Mit `OLLAMA_MODEL` können Sie ein anderes installiertes Modell auswählen. CAG kann Fragen wie *Vergleiche Dice und IoU* beantworten. Ollama verwendet den versionierten öffentlichen Leitfaden zu Dice, IoU, Präzision und Recall als wiederverwendbares Promptpräfix. Das Portal zeigt die ausgewählten Quellenpassagen. `guide.cached_tokens` enthält die von Ollama gemeldete Anzahl wiederverwendeter Tokens oder `null`. Bei einem Ausfall oder einer ungültigen Auswahl greift der Dienst auf RAG zurück und nennt den Grund in `cag_status`. Private Quellen und verblindete Vergleiche behalten ihren eigenen Suchweg. [Öffentlicher Leitfaden](../../imaging/evidence/method-guide.json)

Auf CPU-Systemen mit knappem Arbeitsspeicher kann `OLLAMA_CPU_REPACK=0` den Start beschleunigen. Das 26B-Modell bindet die Gewichte per Memory-Mapping ein und erzeugt zur Bereitschaftsprüfung ein Token. Das Portal sendet `Prefer: respond-async`. Bei aktiviertem Vorladen wartet jede Anfrage höchstens eine Sekunde auf die Rangfolge. Die Literaturliste bleibt sichtbar und weitere Abfragen verwenden dieselbe Berechnung auf Grundlage der öffentlichen Belege. Für das Katalogranking gelten 90 Sekunden im Hintergrund und 40 Sekunden bei synchronen API-Aufrufen. Startet Ollama während dieser Prüfung neu, fragt das Portal den Status nach den ersten beiden Fehlversuchen weiter ab. Vor jeder Wiederholung liegen drei Sekunden Pause. Ein dritter aufeinanderfolgender Fehlschlag meldet `unavailable`.

Eine allgemeine Forschungsfrage wie *Ulzera bei der Koloskopie* verwendet RAG. Lässt sich das Ziel keiner geprüften Studienpopulation zuordnen, erhält das Modell eine kurze Liste öffentlicher Studienpopulationen oder Publikationstitel. Die vollständigen Referenzen bleiben abrufbar. `no_selection` bedeutet, dass das Modell keine belegte Auswahl getroffen hat. `advice.status=insufficient_evidence` bedeutet, dass die Studienkarten die Eignung für das angefragte Ziel nicht belegen.

Das Zeitlimit gilt pro Kataloganfrage. Bei `warming` erscheint die verfügbare Literaturliste sofort. Bei aktiviertem JavaScript prüft der Browser über `/modeles/synthese/`, ob eine neue öffentliche Antwort vorliegt. Das signierte Token ist an den Benutzer und die Einrichtung gebunden. Stimmen die öffentlichen Ergebnisse mit der geöffneten Ansicht überein, bestätigt das Portal, dass die Anzeige aktuell ist. Sobald die Antwort bereitsteht, können Sie **Aktualisierte Ergebnisse anzeigen** wählen. Bis dahin bleiben die aufgeklappten Studienkarten geöffnet. Private Suchergebnisse bleiben sichtbar. Wiederholen Sie die Suche, wenn JavaScript deaktiviert ist oder das Token nach 300 Sekunden abläuft. Die Zeit vom Klick bis zur Synthese umfasst auch das Laden des Modells. Die [Betriebsanleitung für Krankenhäuser](hospital-installation.md#local-inference) beschreibt Einrichtung, Diagnose und einen wiederholbaren Kaltstarttest.

Findet die Suche PDF-Passagen, kann ein synchroner Aufruf von `POST /recommend` die Synthese bereits in der ersten Antwort liefern, auch bei einem Kaltstart. Nach der Suche stehen dem Dienst insgesamt 240 Sekunden zur Verfügung, um das Modell zu laden, die Antwort zu formulieren und jede Aussage anhand der zitierten Passage zu überprüfen.

<a id="verify-a-running-search"></a>

## Eine Suche im laufenden System prüfen

Melden Sie sich auf der Subdomain Ihrer Klinik an und öffnen Sie den wissenschaftlichen Katalog. Wählen Sie **Segmentierung** und geben Sie unter **Öffentliche Suchbegriffe für die Forschung** `polyp segmentation` ein. Für einen direkten Vergleich mit der API öffnen Sie mit `docker compose -p aimer -f compose.knowledge.yaml exec knowledge python` eine Python-Shell im laufenden Dienst und führen das folgende Beispiel aus.

```python
import httpx

query = {
    "q": "Which models could segment colorectal polyps on colonoscopy images?",
    "goal": "segmentation", "format": "2d", "annotations": "masks", "audience": "researcher",
    "lang": "en", "public_query": "polyp segmentation colonoscopy",
}
response = httpx.post("http://127.0.0.1:8010/recommend", json=query, timeout=httpx.Timeout(300, connect=5))
response.raise_for_status()
answer = response.json()
print({key: answer[key] for key in ("catalog_status", "vector_status", "graph_status", "generation_status")})
print([(source["source"], source["status"], len(source["publications"])) for source in answer["literature"]])
print(answer["advice"]["status"], [entry["model"] for entry in answer["advice"]["candidates"]])
```

| Antwortfeld | Bedeutung |
| --- | --- |
| `advice` | Meldet `candidates`, `provisional`, `needs_annotations` oder `insufficient_evidence` und enthält die Rückfrage und die zitierten Studien. |
| `catalog_status` | Bei `ok` hat PostgreSQL geantwortet. Auch dann kann die Suche ohne passenden Modelltreffer enden. |
| `vector_status` | Bei `ready` ist die Vektorsuche abgeschlossen. Direkte Modellabfragen benötigen sie nicht und melden `not_requested`. Fällt Qdrant aus, bleiben die Ergebnisse aus PostgreSQL und die verfügbaren Ontologiepfade erhalten. |
| `graph_status` | Bei `ready` konnte die Suche den veröffentlichten Ontologiegraphen durchlaufen. Bei `no_match` enthält das Vokabular keinen passenden aktiven Begriff. `pending`, `no_vocabulary` und `unavailable` unterscheiden einen ausstehenden Aufbau, ein fehlendes Vokabular und einen nicht verfügbaren Graphen. |
| `literature` | Jeder abgefragte Literaturdienst meldet `ok`, `busy`, `unavailable` oder `local_only`. Eine Suche aus einer privaten Wissensbasis verwendet `literature_scope=local` und liefert eine leere Liste. Eine öffentliche Suche kann das Standardthema der Aufgabe verwenden. Bei deaktivierter Live-Suche oder wenn kein Dienst abgefragt wird, bleibt die Liste leer. |
| `generation_status` | `warming` bedeutet, dass das Modell startet oder eine Rangfolge im Hintergrund berechnet wird. Bei RAG bedeutet `applied`, dass mindestens ein ausgewählter Kandidat mit einer ihm zugeordneten Publikationskennung belegt ist. Bei CAG hat der Server überprüft, ob die gewählten Leitfadenpassagen die erfragten Themen abdecken. Dafür braucht CAG weder einen Modellkandidaten noch ein Publikationszitat. `no_selection` behält die Literaturliste nach einer leeren Auswahl bei. `disabled` bezeichnet die deaktivierte Generierung und `unavailable` einen fehlgeschlagenen Versuch. `not_requested` gilt für KAG und Anfragen ohne einzuordnende Kandidaten. |

Verblindete Vergleiche und Benchmarks benötigen alle für die jeweilige Methode vorgesehenen Suchverfahren. Fällt Qdrant bei einer thematischen Suche aus, erstellt der Dienst keinen Vergleich mit eingeschränkter Suche unter dem Namen der vollständigen Methode. Die zugehörigen Traces können Sie getrennt davon in Ihrem Langfuse-Projekt prüfen. [Langfuse konfigurieren](observabilite.md#langfuse-traces)

### Angezeigte Literaturangaben exportieren

Mit **Diese Literaturangaben herunterladen (CSL-JSON)** speichern Sie die angezeigten Einträge einer öffentlichen Quelle. Die Datei lässt sich in eine Literaturverwaltung wie Zotero importieren. Sie enthält Datumsangaben in der vorliegenden Genauigkeit, gelieferte DOIs, PubMed-Kennungen und gemeldete Rücknahmen. Fehlende Autoren und Datumsangaben entfallen. Der Download verwendet die bereits angezeigte Antwort und funktioniert auch ohne JavaScript. [CSL-JSON](https://github.com/citation-style-language/schema/blob/master/schemas/input/csl-data.json) · [Zotero](https://www.zotero.org/support/kb/importing_standardized_formats)

arXiv unterscheidet die Ersteinreichung vom Datum der abgerufenen Fassung. Wenn die Quelle eine Version angibt, verweisen das Portal und der Export auf diese Fassung. Der Export verwendet das Datum der Ersteinreichung. Bei älteren Antworten mit mehrdeutigem Datum entfällt diese Angabe. [arXiv API, § 3.3.2.1](https://info.arxiv.org/help/api/user-manual.html#3321-title-id-published-and-updated)

<a id="input-and-output-safeguards"></a>

## Schutz von Eingaben und Ausgaben

Das Portal sendet Suchanfragen per CSRF-geschütztem POST. Bevor der Wissensdienst Werkzeuge aufruft oder die Ablaufverfolgung startet, prüft er Feldnamen, Datentypen, Längen, normalisierten Text und zulässige Auswahlwerte. Doppelte Schlüssel, zu große Anfragen und erkennbare personenbezogene Angaben wie E-Mail-Adressen führen zur Ablehnung. Geben Sie nur Forschungsbegriffe ein. Anhand von Textmustern lässt sich keine Anonymisierung klinischer Freitexte nachweisen.

Nur Suchausdrücke, die vollständig aus freigegebenen wissenschaftlichen Begriffen bestehen, können die öffentlichen Literaturdienste erreichen. Enthält ein Ausdruck einen unbekannten Begriff, wird er ausschließlich lokal gesucht. Modellnamen und der Inhalt des lokalen Felds `q` bleiben im Haus. Ohne öffentliche Suchbegriffe kann der Dienst ein vordefiniertes öffentliches Thema für die gewählte Aufgabe verwenden. Für den Offlinebetrieb setzen Sie `LITERATURE_LIVE=0`.

Bei RAG wählt der optionale Generator Modell- und Publikationskennungen aus den gefundenen Belegen, bei CAG Passagenkennungen aus dem öffentlichen Leitfaden. Der Server stellt den angezeigten Text bereit und löst die Verweise auf. Langfuse protokolliert die Dauer der einzelnen Schritte, Anzahlen, den Status der Quellen und öffentliche Kennungen.

<a id="study-evidence"></a>

## Studiennachweise

Öffnen Sie unter einer Publikation **Studienbelege**. Für genau dieses Modell und diese Studie finden Sie dort die Annotationen, die untersuchte Population, die berichteten Kennzahlen und Angaben zur externen Validierung. Jede belegte Angabe verweist auf einen kurzen Textauszug, die Publikationsversion und die PDF-Seite. Sie unterscheidet mehrere Datensätze innerhalb einer Publikation ebenso wie die Ergebnisse verschiedener Modelle auf demselben Datensatz. Ungeprüfte Zusammenhänge und undokumentierte Angaben sind gekennzeichnet. Bei einem bislang ungesehenen Datensatz gilt die Aussage nur in dem Umfang, den die Quelle belegt.

Öffnen Sie die geprüfte Studienkarte im wissenschaftlichen Katalog und folgen Sie dem Downloadlink. Die UTF-8-JSON-Datei enthält die englischen Angaben des Registers, den Status fehlender Felder sowie die zitierten Passagen und Seiten. Messwerte behalten die Genauigkeit der veröffentlichten Tabelle. Der SHA-256-Wert in der Downloadadresse kennzeichnet die exportierte Datei. Der Wert `pdf_sha256` in der Datei kennzeichnet das Quell-PDF. Bewahren Sie die Datei mit dem Studienprotokoll auf, um die Quelle nach einer Katalogaktualisierung nachvollziehen zu können.

Wenn Sie eine Studie aufnehmen, ergänzen Sie in `imaging/evidence/study-cards.json` die Publikationsversion, Seitenangaben, kurzen Auszüge, das genaue Katalogmodell, die Studienkennung und die vier Nachweisfelder. Tragen Sie `null` ein, wenn die geprüften Passagen keine Angabe enthalten. Bauen Sie den Katalog anschließend in der Knowledge-Umgebung mit `python -m workshop_ml.catalog` neu auf. PostgreSQL verknüpft jede Studienkarte mit Modell und Publikation und bezieht sie in den Katalogfingerabdruck ein. Die Karten zu CVC-ColonDB verweisen beispielsweise auf unterschiedliche Tabellenzeilen für die Referenzergebnisse von U-Net und U-Net++. [PraNet, Tabelle 2](https://arxiv.org/pdf/2006.11392v4#page=7)

<a id="three-hospital-blinded-evaluation"></a>

## Verblindeter Vergleich in drei Kliniken

Öffnen Sie in der zentralen Django-Verwaltung **Verblindete Bewertungen von Empfehlungen** und wählen Sie **Hinzufügen**. Geben Sie Forschungsbegriffe und eine Aufgabe ein und wählen Sie drei verschiedene Kliniken. Für jeden Vergleich hält ein PostgreSQL-Snapshot bis zu drei Kandidaten je Methode fest. Eine Liste beruht auf lokaler Wort- und Vektorsuche, die andere auf graphengestützter Suche mit Prüfung der Studienbelege. Gespeichert werden die Quellversion und beide Listen. Ergebnisse der Live-Suche und optional erzeugte Rangfolgen gehen nicht in diesen Vergleich ein.

Öffnen Sie auf der Subdomain Ihrer Klinik im wissenschaftlichen Katalog **Verblindete Bewertungen von Empfehlungen**. Die Listen A und B erscheinen für jede Klinik in einer zufällig zugewiesenen, dann festen Reihenfolge. Über die drei Kliniken hinweg kommen beide Reihenfolgen vor. Die Prüfenden sehen Modellnamen, Studien und Textpassagen. Sie bewerten auf einer Skala von 1 bis 5, wie relevant und wie gut belegt die Empfehlungen sind. Pro Vergleich ist nur eine Abgabe je Klinik und je prüfender Person möglich. Nach der dritten Abgabe können alle drei Kliniken die Methoden und deren mittlere Bewertungen einsehen.

Filtern Sie die Einladungen Ihrer Klinik nach Status und Ziel. **Zur Bewertung freigegeben** zeigt an, dass die Stimme Ihrer Klinik noch aussteht. Nach der Abgabe kennzeichnet **Warten auf die anderen Kliniken** eine noch laufende Abstimmung. Bei **Ergebnisse verfügbar** öffnen Sie die Frage, um die Mittelwerte, das Ziel, das Eröffnungsdatum und den zu diesem Zeitpunkt festgehaltenen Quellenstand einzusehen. So erkennen Sie bereits in der Einladungsliste den nächsten möglichen Schritt. [Harley, Visibility of System Status, Nielsen Norman Group, 2018](https://www.nngroup.com/articles/visibility-system-status/)

Wählen Sie nach der dritten Stimmabgabe **Mittelwerte herunterladen (CSV)**. Die Datei `aimer-evaluation-<UUID>.csv` enthält eine Zeile je Methode. `panel_id` kennzeichnet die Bewertung, `method` enthält den festen Code `hybrid` oder `multiagent` und `hospitals` die Zahl der abgegebenen Stimmzettel (3). `mean_relevance` und `mean_evidence` geben die Mittelwerte für Relevanz und Beleglage auf der Skala von 1 bis 5 mit zwei Nachkommastellen an. Alle Kliniken erhalten dieselben UTF-8-Daten mit Komma als Spaltentrennzeichen und Dezimalpunkt. Die Freitextfrage, Identitäten und Einzelnoten verbleiben im Portal, damit nur aggregierte Ergebnisse übertragen werden. Kopfzeile und Datensätze folgen dem dokumentierten CSV-Format. [RFC 4180, § 2](https://www.rfc-editor.org/rfc/rfc4180#section-2)

Kopieren Sie `panel_id` aus der Datei in das Feld **Bewertungs-ID (UUID)** der Einladungsliste und wenden Sie die Filter an. Eine eingeladene Klinik erhält den Link zu ihrem eigenen Stimmzettel. Die Bewertungs-ID lässt sich mit Status und Ziel kombinieren. Alle drei Kliniken verwenden dieselbe UUID für diese Bewertung. [RFC 9562](https://www.rfc-editor.org/rfc/rfc9562)

<a id="import-a-licensed-athena-dump"></a>

## Einen lizenzierten Athena-Datenexport importieren

Sie benötigen einen institutionellen Athena-Export mit SNOMED CT. Eine berechtigte Person lädt das ZIP-Archiv in einen geschützten Speicher. Der Import verarbeitet das Originalarchiv oder ein Verzeichnis mit entpackten TSV-Dateien. Er liest fünf Vokabulartabellen aus OMOP CDM 5.4 ein: `VOCABULARY`, `CONCEPT`, `CONCEPT_SYNONYM`, `CONCEPT_RELATIONSHIP` und `CONCEPT_ANCESTOR`.

Der Import prüft die Spaltenüberschriften und das Vorhandensein eines datierten, aktiven SNOMED-Vokabulars. In einer PostgreSQL-Transaktion protokolliert er Version und SHA-256-Fingerabdruck und baut die Verweise auf Begriffe in öffentlichen Publikationen neu auf. Bei einem Fehler bleibt der bisherige Stand erhalten. Andere klinische Tabellen und Vokabulartabellen aus dem Export gehören nicht zum Suchschema. Die Sprachkennungen bleiben in `omop.concept_synonym` erhalten. Welche Sprachen abgedeckt sind, hängt vom Export ab. [OHDSI CDM 5.4](https://ohdsi.github.io/CommonDataModel/cdm54.html) · [Athena](https://athena.ohdsi.org/) · [SNOMED-Lizenz](https://www.snomed.org/get-snomed)

Hinterlegen Sie für `KNOWLEDGE_DB_PASSWORD`, `KNOWLEDGE_APP_PASSWORD`, `QDRANT_API_KEY` und `NEO4J_PASSWORD` jeweils ein eigenes Geheimnis in der Bereitstellungsumgebung. Die Wissensdienste können ohne das Portal starten. Verwenden Sie beim späteren Start des gesamten Workshops denselben Compose-Projektnamen.

```sh
docker compose -p aimer -f compose.knowledge.yaml up -d --build knowledge-graph-index
```

Für die Knowledge-API, den Graph-Indexer, PostgreSQL, Qdrant und Neo4j gilt die Neustartrichtlinie `unless-stopped`. Prüfen Sie nach einem Docker-Neustart mit `docker compose -p aimer -f compose.knowledge.yaml ps` den Zustand der Dienste. Wiederholen Sie anschließend die [Testsuche](#verify-a-running-search), um sicherzugehen, dass Katalog und Ontologie wieder erreichbar sind.

Setzen Sie `ATHENA_EXPORT_DIR` auf ein vorhandenes Verzeichnis, etwa `D:/OMOP` unter Windows. Legen Sie dort nur das zu importierende ZIP-Archiv ab. Der Importdienst bindet das Verzeichnis schreibgeschützt ein. Er wartet, bis sich die Datei nicht mehr ändert und ihr ZIP-Zentralverzeichnis lesbar ist. Beim Einlesen prüft er das Archiv. Nach erfolgreichem Import beendet sich der Dienst. Führen Sie für die nächste Vokabularversion denselben Befehl mit `--force-recreate athena-import` aus.

```sh
docker compose -p aimer -f compose.knowledge.yaml --profile vocabulary up -d athena-import
docker compose -p aimer -f compose.knowledge.yaml logs -f athena-import
```

Sie können den Importdienst auch direkt mit dem Pfad zu einer bestimmten Datei oder zu einem entpackten Verzeichnis im eingebundenen Volume starten.

```sh
docker compose -p aimer -f compose.knowledge.yaml run --rm athena-import python -m workshop_ml.terminology /athena/vocabulary.zip
docker compose -p aimer -f compose.knowledge.yaml exec knowledge-postgres psql -U aimer_knowledge -c 'SELECT version, imported_at, fingerprint FROM kb.vocabulary_release'
```

Bewahren Sie Archiv und Datenbanksicherungen in einem für diese Lizenz zugelassenen Speicher auf. Planen Sie für das PostgreSQL-Datenvolume Platz für unkomprimierte Tabellen, Indizes, Write-Ahead-Log (WAL) und temporäre Dateien ein. Die Containerports sind intern. Für den Betrieb auf mehreren Rechnern benötigen Sie ein geschütztes Netz und verschlüsselte Verbindungen.

Bauen Sie den Katalog bei Bedarf im Knowledge-Container mit `python -m workshop_ml.catalog` neu auf. Erst nach dem Hochladen der Vektoren und dem Prüfen der Metadaten schaltet der Dienst auf die neue Qdrant-Sammlung um. Bereits laufende Anfragen können die bisherige Sammlung zu Ende lesen. Sichern Sie PostgreSQL und Qdrant gemeinsam. Bevor Sie abgelöste oder unvollständige `aimer_papers_*`-Sammlungen entfernen, prüfen Sie den aktiven Namen in `kb.catalog`, warten Sie das Ende laufender Lesezugriffe ab und prüfen Sie die Sicherung.

<a id="neo4j-projection-and-recovery"></a>

## Neo4j-Projektion und Wiederherstellung

Der Dienst `knowledge-graph-index` gleicht einmal pro Minute die Fingerabdrücke von Katalog und Vokabular ab. Er veröffentlicht nur den Teil des Graphen, den der Artikelbestand benötigt. Modell-, Publikations- und Begriffsknoten haben je Edition eigene Kennungen. `CITES` und `MENTIONS` verknüpfen die Nachweise. Mit `HAS_CHILD` und `MAPS_TO` kann die Suche einer Beziehung zum nächsten Knoten folgen. Die Abfrage prüft die Gültigkeitsdaten der Zuordnungen und ob die Begriffe aktiv sind. PostgreSQL liefert Namen, Art der Literaturverweise und Versionsangaben.

```mermaid
flowchart LR
    Model["Modell"] -->|CITES| Paper["Artikel"]
    Paper -->|MENTIONS| Concept["Begriff"]
    Parent["Oberbegriff"] -->|HAS_CHILD| Concept
    Source["Quelle"] -->|MAPS_TO| Concept
```

Der Dienst schreibt eine neue Edition in Neo4j, prüft jeden Datenblock und veröffentlicht anschließend die Editionskennung in `kb.graph_release`. Bei einem unterbrochenen Aufbau bleibt die zuletzt veröffentlichte Edition verfügbar. Die Suche verwendet sie nur, wenn beide Fingerabdrücke übereinstimmen. Ist die passende Edition noch im Aufbau oder nicht verfügbar, meldet die API dies in `graph_status` und sucht mit PostgreSQL und Qdrant weiter. Direkte Modellabfragen kommen ohne den Graphen aus. Mit `docker compose exec knowledge python -m workshop_ml.graph` starten Sie den Abgleich sofort. Schützen Sie das Neo4j-Datenvolume. Es lässt sich aus einem wiederhergestellten PostgreSQL-Katalog samt Vokabular neu aufbauen. Entfernen Sie ältere Editionen erst, wenn alle laufenden Lesezugriffe beendet sind und Sie `kb.graph_release` geprüft haben. [Neo4j Query API](https://neo4j.com/docs/query-api/current/query/)

<a id="compare-retrieval-over-time"></a>

## Suchqualität im Zeitverlauf vergleichen

Die Bildgebungs-CI veröffentlicht je Commit `benchmark-recherche/run.json`. Die Datei enthält Recall@5, reziproken Rang, Trefferkennungen und Laufzeit je Anfrage, den Fingerabdruck des Korpus und die Vokabularversion. Die Integrationstests nutzen fünf öffentliche bibliografische Relevanzurteile und drei synthetische Terminologiefälle für Synonyme, Hierarchien und Zuordnungen. Für eine Bewertung der klinischen Forschungspraxis benötigen Sie von jeder Einrichtung unabhängige, genehmigte Relevanzurteile. Für einen installierten Katalog können Sie den Benchmark im Verzeichnis `imaging/` mit eigenen JSON-Testfällen ausführen.

```sh
uv run --locked --extra rag python -m benchmarks.retrieval --cases benchmarks/retrieval_reference.json
```
Das Artefakt `benchmark-knowledge-routing` umfasst zwölf Szenarien auf Englisch, Französisch, Niederländisch und Deutsch mit je drei Durchläufen. Geprüft werden die Bibliografie und der Verzicht auf eine Empfehlung bei unzureichender Evidenz im Standardpfad RAG, die mit Studien verknüpften KAG-Kandidaten und die von CAG zitierten Glossareinträge. Ein zweiter Bericht prüft, ob vier gleichzeitige Anfragen die Bibliografie erhalten und zusammen nur einen Modellaufruf zur Rangbildung auslösen. PostgreSQL, Qdrant und Neo4j verwenden isolierte Testdaten. Kontrollierte HTTP-Antworten von Ollama machen den Test reproduzierbar. Lade- und Generierungszeiten werden auf der eingesetzten Hardware gemessen.

<a id="updating-the-timm-bibliography"></a>

## Literaturangaben für timm aktualisieren

Ändert ein Pull Request die timm-Version, führen Sie die folgenden Befehle in `imaging/` aus. Übernehmen Sie die aktualisierten Nachweisdateien in denselben Branch wie Versionsvorgabe und Lockdatei. Die Aktualisierung liest die Dokumentation der jeweiligen Upstream-Version, ermittelt neu zitierte arXiv-Artikel und übernimmt verifizierte Verlags-DOIs für Architekturen wie TinyNeXt. Die CI baut den Katalog offline und prüft, ob jedes installierte Modell einen Literaturverweis hat.

```sh
uv sync --locked --extra rag --python 3.15.2
uv run --locked --extra rag python tools/refresh_literature.py --catalog-only
```
