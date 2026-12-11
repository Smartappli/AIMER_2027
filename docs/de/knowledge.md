<a id="scientific-search-and-the-athena-vocabulary"></a>

# Wissenschaftliche Suche und das Athena-Vokabular

[English](../knowledge.md) · [Français](../fr/knowledge.md) · [Nederlands](../nl/knowledge.md) · **Deutsch**

Der Workshop beantwortet eine Frage zur Modellauswahl, indem er öffentliche Papiere findet und den zugeschriebenen Links zu installierten timm, SMP und Ultralytics Modellen folgt. Der Wissensdienst verfügt über eine eigene PostgreSQL 19 Datenbank. Es enthält Titel, Abstracts, Identifikatoren, Upstream-Attribution, verfügbare Wiederverwendungsinformationen, Modelle und Zitierbereiche. Qdrant enthält für jede Publikation einen UUID und einen dichten Vektor. Eine spezielle Neo4j Community-Datenbank speichert die Publikations- und Terminologiekanten, die für lokale GraphRAG verwendet werden. Die institutionellen Datenbanken und der medizinische Objektspeicher sind getrennt.

<a id="choosing-models-for-a-study"></a>

## Auswahl von Modellen für eine Studie

Öffnen Sie **Wissenschaftlichen Katalog** und beschreiben Sie, was Sie messen möchten. Wählen Sie die Aufgabe, das Bildformat und die verfügbaren Anmerkungen aus. Geben Sie zum Beispiel *Welche Modelle könnten kolorektale Polypen auf Koloskopiebildern segmentieren?*, Segmentierung, 2D- und Pixelmasken auswählen und optional `polyp segmentation colonoscopy` für die öffentliche Literaturentdeckung genehmigen. Eine Modellkennung ist optional.

**Modelle zum Vergleich** zeigen bis zu drei Kandidaten mit einer überprüften Studie für das genaue Katalogmodell. Für das obige Beispiel haben sowohl U-Net als auch U-Net++ eine veröffentlichte CVC-ColonDB Bewertung. Seine 380 Bilder stammen aus 15 Sequenzen. Die Quelle dokumentiert einen ausgehaltenen Datensatz. Die Unabhängigkeit zwischen Krankenhäusern erfordert weitere Beweise. Öffnen Sie die verknüpfte Passage, um die Population und die eigenen Metriken jedes Modells zu überprüfen. [Bewertete Studie, PDF](https://arxiv.org/pdf/2006.11392v4#page=7)

Die Leseperspektive verändert die Folgefrage und hebt ein Feld aus derselben Studie hervor. Ärzte sehen die Bevölkerung, Forscher sehen die externe Validierung und Datenanalysten sehen die gemeldeten Metriken. Die Ansicht des Studienteams hebt Anmerkungen hervor. Die vollständige Beweiskarte bleibt in jeder Ansicht verfügbar. Klassifikationsstudien auf ImageNet und Nachweisstudien auf PASCAL VOC tragen ihre ursprünglichen Populationsetiketten.

| Phase | Was die Werkstatt liefert |
| --- | --- |
| Klärung der Aufgabe | Fragen in Englisch, Französisch, Niederländisch oder Deutsch prüfen, ob Pixelmasken, Bildbeschriftungen oder per-instance Boxen oder Polygone vorhanden sind. Ein unbekannter Annotationstyp ergibt eine vorläufige Shortlist. Ein inkompatibler Typ liefert eine Klärung. |
| Abrufstudien | Die lokale Suche akzeptiert die vollständige Forschungsfrage. PubMed sucht genehmigte Begriffe in Titeln und Abstracts. arXiv sucht sie in Abstracts. Jeder Agent kann ein leeres Ergebnis einmal erweitern. Private Quellen verwenden ihre eigene zugriffsgesteuerte Passage-Suche. |
| Vergleichen Sie Kandidaten | Der optionale lokale Generator verwendet eine aufgabenspezifische Vergleichsaufforderung mit bereitgestellten öffentlichen Aufzeichnungen. Der Server überprüft die angegebenen Identifikatoren. Ein Shortlist-Eintrag erfordert eine modellgebundene, überprüfte Studie. Anerkannte Fachbegriffe werden mit der überprüften Population und den Anmerkungen abgeglichen. Nicht anerkannte Themen und unübertroffene Populationen können immer noch Bibliographie für die Untersuchung zurückgeben. |

Die Präsentationen teilen eine Evidenzpolitik. Ein Papier, das in Live-Entdeckungen gefunden wurde, tritt in die Leseliste ein. Ein überprüfter Link zwischen Modell und Studie ist erforderlich, bevor seine Ergebnisse einen Kandidaten unterstützen können. Sieben überprüfte Modell-Studienpaare decken derzeit vier Modelle ab. Die Shortlist drückt die Eignung für einen Forschungsvergleich aus. Seine Ordnung begründet keine Überlegenheit gegenüber einer neuen Kohorte.

<a id="profile-the-input-data-on-site"></a>

### Profil der Eingabedaten vor Ort

Bereiten Sie ein lokales Manifest mit einer `cases` Liste vor. Jeder Fall hat einen relativen `image` Pfad und optional eine `mask`, eine Bildebene `label` oder eine `planes` Liste von Referenzfeldern im [Vergleichs-Benchmarkformat](benchmark.md#evaluate-a-private-dataset). Führen Sie diesen Befehl in der Bildgebungsumgebung aus und fügen Sie das Ergebnis JSON dem wissenschaftlichen Katalogformular bei.

```sh
uv run --locked python -m workshop_ml.input_profile /site/study/manifest.json > input-profile.json
```

Der Site-Profiler misst Bildzahlen, Format, Breitenbereiche, Höhe und Schichtzahl, Annotationsabdeckung und Bild-Maskenrasterausrichtung. Es verwendet die gleichen Bildleser und Ausrichtungsprüfung als Segmentierungstraining. Die hochgeladene Zusammenfassung akzeptiert nur das versionierte Schema und die numerischen Aggregate. Das Portal sendet das abgeleitete Bildformat, die Annotationskategorie und den Bewertungsstatus an den Katalog. Ein gemischtes Format, unvollständige Referenzetiketten oder falsch ausgerichtete Masken veranlassen zu einer Datenüberprüfung, bevor Schulungskandidaten vorgeschlagen werden. Klassennamen, Pfade, Pixel und DICOM Identifikatoren bleiben vor Ort. Die Richtigkeit der Etiketten und die Unabhängigkeit der Kohorte erfordern eine separate Bewertung.

<a id="watch-retrieve-and-index-research-pdfs"></a>

## Beobachten, Abrufen und Indexieren PDFs

PDFium indexiert zuerst nativen Text. Docling behandelt verdächtige Scans und die Tabellen, die von Studienbeweiskarten zitiert werden. [PDF-Extraktionsbewertung](pdf-extraction.md)

Der optionale `literature-watch` Dienst unterhält eine gemeinsame Bibliothek wiederverwendbarer wissenschaftlicher PDFs. Es läuft einmal beim Start und dann standardmäßig täglich. Konfigurieren Sie `LITERATURE_OBJECT_ACCESS_KEY` und `LITERATURE_OBJECT_SECRET_KEY` für den dedizierten RustFS Dienst. Setzt `UNPAYWALL_EMAIL` auf einen institutionellen Kontakt, um DOI Fallback zu ermöglichen. Das Portal verwendet seinen eigenen Mitgliedschafts-Check, um archiviert zu dienen PDFs.

```sh
docker compose --profile literature-watch up -d --build knowledge knowledge-rustfs literature-watch document-indexer
docker compose logs literature-watch document-indexer
```

| Agent | Eingabe und Übergabe |
| --- | --- |
| Literaturuhr | Sucht die letzten arXiv und PubMed-Ergebnisse nach den konfigurierten öffentlichen Themen. Bis zu vier Ergebnisse pro Anbieter und Thema treten in eine PostgreSQL Warteschlange ein, die durch Veröffentlichung ID eingegeben wird. Die Standardthemen umfassen Segmentierung, Klassifizierung und Zählen. |
| Artikelabruf | Prüft versionierte arXiv Lizenzmetadaten oder löst einen PMID zum offiziellen PMC Open Data-Datensatz auf. A DOI kann zusätzliche offene Kopien über Unpaywall finden. Der Agent holt PDF Bytes über HTTPS, speichert sie unter ihrem SHA-256 Digest in RustFS und zeichnet die Quelle URL und den Lizenznachweis auf. |
| Artikelindexierung | Lesen Sie die gespeicherten Bytes, überprüfen Sie den Digest und extrahieren Sie Text in einem begrenzten Teilprozess. PostgreSQL speichert Passagen mit Seitenzahlen. Qdrant indexiert Passagevektoren unter der aktiven Katalogprojektion. Katalog-Rekonstruktionen machen zuvor indizierte Dokumente für eine Reindexierung geeignet. |
| Docling Seitenverarbeitung | Wählt nur in der Warteschlange stehende Seiten aus dem nativen Index aus. Tesseract erholt Text auf Rasterseiten. Der Tabellenleser überprüft die gedruckte Tabellennummer, den metrischen Wert, die Modellzeile, die Spaltenüberschrift und ein beliebiges Kohortenetikett mit der überprüften Ausgabe. Eine fehlgeschlagene Seite kann unabhängig wiederholt werden. |

Öffnen Sie **Studiennachweise → Gemeldete Metriken**, um die physische Seite, gedruckte Tabellennummer, Zeile und Spalte für jede Metrik zu überprüfen. Koordinaten beginnen bei eins und enthalten Kopfzeilen. Die Zelle verlinkt auf die ursprüngliche Seite. Eine Docling Bestätigung erfordert eine exakte Übereinstimmung mit den SHA-256 und Tabellenkoordinaten der überprüften Ausgabe. Mehrdeutige Zellen behalten ihr überprüftes Zitat bei und erhalten ein Überprüfungsflag. Gewöhnliche OCR Passagen sind in den Forschungsergebnissen PDF markiert.

Die Uhr steht auch in der Warteschlange der überprüften Publikation IDs für den lizenzierten Erwerb. Für eine autorisierte lokale Kopie einer überprüften Ausgabe überprüft der folgende Befehl seine Tabellen und speichert nur die metrischen Beobachtungen in PostgreSQL. Das Local PDF bleibt außerhalb des gemeinsamen Volltextarchivs.

```sh
docker compose --profile literature-watch run --rm -v "/site/papers:/papers:ro" document-indexer \
  python -m workshop_ml.pdf_enrichment --evidence-pdf /papers/article.pdf
```

Das Arbeiterbild enthält englische, französische, niederländische und deutsche OCR Daten. Setzt `DOCLING_OCR_LANGUAGES` auf eine kommagetrennte Untermenge von `eng,fra,nld,deu`. Vorhandene native und textlose Datensätze werden im nächsten Indexierungszyklus erneut besucht. `kb.pdf_enrichment` verfolgt jede ausstehende Seite und ihren letzten Fehler. `kb.metric_extraction` zeichnet jede Zellüberprüfung nach Dokumentenverdau und Koordinaten auf. [Überarbeitete metrische Definitionen](../../imaging/evidence/study-cards.json)

Setzen Sie `LITERATURE_WATCH_TOPICS` auf kommagetrennte öffentliche Keywords und `LITERATURE_WATCH_INTERVAL` auf Sekunden. Die suche ist begrenzt last-result monitoring. Führen Sie einen einzelnen Zyklus mit `docker compose --profile literature-watch run --rm literature-watch python -m workshop_ml.literature_watch --topic "polyp segmentation" --limit 4`. `LITERATURE_LIVE=0` pauses acquisition. Bereits indexierte Passagen bleiben lokal durchsuchbar.

Die automatische Shared-Library-Richtlinie akzeptiert Kopien CC0 CC BY und CC BY-SA. Der Resolver validiert Ziele HTTPS und leitet sie gegen konfigurierte wissenschaftliche Hosts um. Fügen Sie bei Bedarf einen institutionellen Repository-Host durch `LITERATURE_PDF_HOSTS` hinzu. Eine Publisher-Anmeldeseite oder eine ungelöste DOI lässt den Artikel auf Zugriff warten. Der Dienst wiederholt fehlende Kopien nach sieben Tagen und vorübergehende Ausfälle nach einer Stunde, wenn der nächste Zyklus läuft. Jeder Mitarbeiter sperrt eine Warteschlangenreihe auf einmal. Die Warteschlange behält ihre Übergabe zwischen den Neustarts bei [arXiv Lizenzierung](https://info.arxiv.org/help/license/index.html) · [PMC-Vertrieb und Lizenzen](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/) · [Unpaywall DOI-Service](https://unpaywall.org/products/api)

Suchen Sie im Katalog nach einem Thema und öffnen Sie **Pässe aus der Forschungsbibliothek PDF**. Jeder Auszug zeigt seine Quellseite und einen Link zum archivierten PDF. Überprüfen Sie das Studiendesign, bevor Sie eine Modell-Studienkarte erstellen. PDF Keywords allein legen niemals eine Annotation-Methode, eine Performance-Metrik oder externe Validierung für ein Modell fest. Ein PDF ohne extrahierbaren Text ist gekennzeichnet `no_text`. Zurück nach oben RustFS Eimer, PostgreSQL und Qdrant gemeinsam. Betreiber können den Fortschritt in PostgreSQL überprüfen.

```sql
SELECT status, count(*) FROM kb.literature_watch GROUP BY status ORDER BY status;
SELECT pid, doi, license, sha256, indexed_at, last_error FROM kb.literature_watch ORDER BY seen_at DESC LIMIT 20;
```

<a id="workspace-knowledge-bases"></a>

## Arbeitsbereich Wissensdatenbanken

Melden Sie sich auf der Subdomain Ihres Krankenhauses oder Teams an und öffnen Sie **Wissenschaftlicher Katalog → Wissensbasen des Arbeitsbereichs**. Jedes Mitglied kann eine Wissensbasis mit der Sichtbarkeit **Persönlich** oder **Gruppe** erstellen. Nur der Ersteller hat Zugriff auf eine persönliche Wissensbasis. Für eine Gruppenbasis wählt der Ersteller die Leser aus den aktiven Mitgliedern des Arbeitsbereichs aus. Nur der aktuelle Eigentümer kann eine Wissensbasis mit der Sichtbarkeit **Gesamter Arbeitsbereich** erstellen und verwalten. Alle Mitglieder können sie lesen. Wer zwei Krankenhäusern angehört, hat in jedem eigene Wissensbasen und Zugriffsrechte.

1. Legen Sie beim Erstellen den Namen und die Sichtbarkeit fest. Bei einer Gruppenbasis kann der Ersteller unter **Einstellungen der Wissensbasis → Lesezugriff für Gruppenmitglieder** jederzeit Leser hinzufügen oder entfernen. Nach dem Speichern gilt die Änderung beim nächsten Öffnen der Basis, beim Lesen einer Quelle oder bei einer Suche.
2. Verwenden Sie ** Forschungsquelle hinzufügen **, um einen Titel und Forschungstext einzugeben, den Sie teilen dürfen. Jede Quelle akzeptiert bis zu 16,000 Zeichen und 64 Passagen. Verwenden Sie einen nicht identifizierenden Titel. Der institutionelle Umschlag bindet das unveränderliche Gremium an seinen Mieter, seine Wissensbasis und sein Dokument UUID. Das Verschieben des Ciphertexts in eine andere Basis ungültig macht die Verifizierung. PostgreSQL speichert den Geheimtext neben Quellmetadaten. Geben Sie die gleichen institutionellen Schlüssel an, die für medizinische Objekte verwendet werden, bevor Sie Quellen hinzufügen. [Verschlüsselung und Signaturverifizierung](architecture.md#how-medical-records-are-encrypted-and-signed)
3. Stellen Sie eine private Frage in der Wissensbasis oder wählen Sie die Basis im wissenschaftlichen Katalog aus. Das Portal führt die Ranglisten für Wörter, Zeichentrigramme und, sofern aktiviert, semantische Treffer mit BGE-M3 zusammen. Der lokale Embedding-Server erhält die Frage oder den Quelltitel und die zu indexierende Passage. Qdrant speichert Vektoren mit 1.024 Dimensionen, deren Koordinaten mit dem Schlüssel der Wissensbasis transformiert werden. Die Antwort zitiert bis zu drei Sätze aus Quellen, auf die der Leser Zugriff hat.
4. Öffnen Sie ein Zitat, um den Text zu verifizieren. Quellen- und Suchanfragen überprüfen sowohl die aktuelle Mietermitgliedschaft als auch den Basiszugriff. Mit dem Entzug wird eine Quelle sofort aus Lesungen, Zitaten und der Wortsuche entfernt. Eine nicht verfügbare Qdrant lässt die Wortsuche verfügbar. Ausstehende Vektor-Schreiben und -Bereinigungen können durch Ausführen `python manage.py sync_workspace_knowledge` im Portal wiederholt werden. Verwendung `--rebuild` nach Wiederherstellung der privaten Vektorsammlung. Entfernen Sie eine leere Basis, nachdem ihre Auszahlungen verarbeitet wurden.

Gruppenleser können die Wissensbasis durchsuchen und zitierte Quellen öffnen. Der Ersteller verwaltet die Leserliste, fügt Quellen hinzu oder zieht sie zurück und kann den Zugriff auch während einer Sitzung entziehen. Jede weitere Anfrage prüft die gespeicherten Rechte, auch beim Aufruf eines direkten Zitatlinks. Bearbeiten Sie die Leserliste auf der Subdomain des Krankenhauses oder Teams, dem die Wissensbasis gehört.

Aktivieren Sie die private semantische Suche unabhängig von der Textgenerierung über `WORKSPACE_EMBEDDING_URL` im Portal. Tragen Sie die interne Adresse des institutionellen Ollama-Servers ein, auf dem `bge-m3:567m` installiert ist. Wenden Sie die Migrationen an und führen Sie im Portal `python manage.py sync_workspace_knowledge` aus, um bestehende Quellen zu indexieren und ausstehende Vorgänge fortzusetzen. Bei leerer Adresse bleiben die Wortsuche in PostgreSQL und die Trigrammsuche in Qdrant aktiv. Fällt Qdrant aus, kann PostgreSQL weiterhin Worttreffer liefern.

Qdrant speichert undurchsichtige Quellen- und Passagenkennungen, Zugriffsbereiche, schlüsselabhängige dünn besetzte Trigrammvektoren und optional dichte BGE-M3-Vektoren mit je Wissensbasis transformierten Koordinaten. Schützen Sie die Indizes als vertrauliche abgeleitete Daten. Zur Wiederherstellung benötigen Sie zusammengehörige Sicherungen von Datenbank, Schlüsselregister und Vektoren. [Eingeschränkter Abruf](../../website/workspace_search.py) · [Drei-Krankenhaus-Isolations- und Erholungstests](../../website/test_workspace_knowledge.py)

<a id="how-retrieval-works"></a>

## Wie Retrieval funktioniert

Das [Wissenschaftliches Suchfeld](architecture.md#scientific-search-and-evidence) zeigt, wie die lokalen Geschäfte, die beiden öffentlichen Agenten und der optionale private Generator zu einer Antwort beitragen.

1. Ein Architekturname wird direkt auf den installierten Modellkatalog aufgelöst. Für ein Forschungsthema ordnet PostgreSQL Titel und Abstracts mit Volltextsuche. Qdrant sucht den gleichen Korpus mit Cosinusähnlichkeit. Latente semantische Indexierung lernt eine 64-dimensionale Basis (oder weniger Dimensionen für einen kleinen Korpus) aus diesen Papieren. Es läuft lokal und benötigt keine externen Einbettungsnachweise.
2. Mit einem installierten Vokabular löst der Retriever normalisierte Phrasen, Synonyme und Codes auf OMOP. Neo4j führt einen parametrisierten Cypher-Traversal aus. Ein Pfad kann einer direkten Erwähnung, einem unmittelbaren SNOMED CT Nachkommen oder einer aktiven `Maps to` Beziehung folgen. Es folgt dann dem Zitat des Papiers zum Modell. Die Antwort zeigt die Veröffentlichung, den Quell- und Zielcode, die Beziehungs- und Vokabularfreigabe. Eine Erwähnung beschreibt den Text in einem Papier. Lesen Sie den Kontext, bevor Sie ihn als Beweis interpretieren.
3. Reziprokale Rangfusion kombiniert lexikalische, Vektor- und Graphenergebnisse. Der Graph bietet einen lokalen, inspizierbaren Pfad für entitätszentrierte Fragen. Zusammenfassungen der globalen Gemeinschaft würden sich mit einer anderen Frage befassen, wie z. B. Themen in allen Papieren. Der aktuelle Benchmark bewertet die Abrufung für einzelne Forschungsfragen. [Microsoft GraphRAG Abfragemodi](https://microsoft.github.io/graphrag/query/overview/) · [Qdranten-Hybridsuche](https://qdrant.tech/documentation/search/hybrid-queries/)
4. Der Katalogagent läuft neben separaten LangChain Retrieval-Agenten für arXiv und PubMed. Jeder öffentliche Agent kann ein leeres erfolgreiches Ergebnis einmal erweitern, indem er arXiv abstrakte Syntax oder PubMed Title/Abstract Syntax verwendet. Jeder hat eine 16-Sekunden-Gesamtfrist. Der Evidenzagent überprüft die Studienergebnisse mit der versionierten Quelldatei. Wenn eine aktuelle Suche keine überprüften Ergebnisse enthält, sucht der Katalog nach kuratierten Studien und priorisiert verifizierte Karten. Öffentliche Entdeckungen erscheinen unter ihrem Anbieter mit kanonischen Links.

Der Evidenzagent kennzeichnet ein Katalog-Zitat, wenn die Live-Suche dasselbe arXiv ID oder PMID von seinem Anbieter zurückgibt. Dies zeigt, wie die Publikation gefunden wurde. Validierungsnachweise stammen aus der Bevölkerung und die Ergebnisse sind in der Studienkarte dokumentiert. Ein neu entdecktes Papier erfordert einen kuratierten Modelllink, bevor es eine Empfehlung unterstützen kann.

### Automatische Agentenauswahl

`/recommend` verwendet standardmäßig RAG und nennt den gewählten Agenten in `route`. Bei *Welche Modelle für Polypen mit externer Validierung und Dice?* durchsucht KAG den Katalog und die Ontologie. Jede angeforderte Angabe muss für dasselbe Modell in derselben geprüften Studie belegt sein. Eine benannte Metrik erfordert eine zitierte Tabellenzelle.

Wenn `OLLAMA_URL` gesetzt ist, verwenden die RAG-Synthese und CAG standardmäßig das lokale Modell MedGemma 2 26B. Knowledge lädt das 26B-Modell beim Start im Hintergrund und hält es zwischen Anfragen im Speicher. Mit `OLLAMA_PRELOAD=0` wird es bei Bedarf geladen. Installieren Sie es mit `docker compose exec ollama ollama pull medgemma2:26b` auf dem Ollama-Server. Mit `OLLAMA_MODEL` können Sie ein anderes installiertes Modell auswählen. CAG kann Fragen wie *Vergleiche Dice und IoU* beantworten. Ollama verwendet den versionierten öffentlichen Leitfaden zu Dice, IoU, Präzision und Recall als wiederverwendbares Promptpräfix. Das Portal zeigt die ausgewählten Quellenpassagen. `guide.cached_tokens` enthält die von Ollama gemeldete Anzahl wiederverwendeter Tokens oder `null`. Bei einem Ausfall oder einer ungültigen Auswahl greift der Dienst auf RAG zurück und nennt den Grund in `cag_status`. Private Quellen und verblindete Vergleiche behalten ihren eigenen Suchweg. [Öffentlicher Leitfaden](../../imaging/evidence/method-guide.json)

Auf CPU-Systemen mit knappem Arbeitsspeicher kann `OLLAMA_CPU_REPACK=0` den Start beschleunigen. Das 26B-Modell bindet die Gewichte per Memory-Mapping ein und erzeugt zur Bereitschaftsprüfung ein Token. Das Portal sendet `Prefer: respond-async`. Bei aktiviertem Vorladen wartet jede Anfrage höchstens eine Sekunde auf die Rangfolge. Die Literaturliste bleibt sichtbar und weitere Abfragen verwenden dieselbe Berechnung auf Grundlage der öffentlichen Belege. Die Hintergrundberechnung ist auf 90 Sekunden begrenzt. Für synchrone API-Clients gilt weiterhin das Zeitbudget von 40 Sekunden. Startet Ollama während dieser Prüfung neu, fragt das Portal den Status nach den ersten beiden Fehlversuchen weiter ab. Vor jeder Wiederholung liegen drei Sekunden Pause. Ein dritter aufeinanderfolgender Fehlschlag meldet `unavailable`.

Eine allgemeine Forschungsfrage wie *Ulzera bei der Koloskopie* verwendet RAG. Lässt sich das Ziel keiner geprüften Studienpopulation zuordnen, erhält das Modell eine kurze Liste öffentlicher Studienpopulationen oder Publikationstitel. Die vollständigen Referenzen bleiben abrufbar. `no_selection` bedeutet, dass das Modell keine belegte Auswahl getroffen hat. `advice.status=insufficient_evidence` bedeutet, dass die Studienkarten die Eignung für das angefragte Ziel nicht belegen.

Das Zeitlimit gilt pro Kataloganfrage. Bei `warming` erscheint die verfügbare Literaturliste sofort. Solange die Seite geöffnet ist, prüft das Portal über `/modeles/synthese/` die Bereitschaft und aktualisiert die öffentliche Antwort. Das signierte Token ist an Benutzer und Mandant gebunden. Private Suchergebnisse bleiben sichtbar. Die Zeit vom Klick bis zur Synthese umfasst auch das Laden des Modells. Nach 300 Sekunden läuft das signierte Ticket ab und die Statusabfrage endet. Wiederholen Sie die Suche für ein neues Ticket, falls das Modell noch lädt. Die [Betriebsanleitung für Krankenhäuser](hospital-installation.md#local-inference) beschreibt Einrichtung, Diagnose und einen wiederholbaren Kaltstarttest.

<a id="verify-a-running-search"></a>

## Überprüfen Sie eine laufende Suche

Melden Sie sich in einer Krankenhaus-Subdomain an und öffnen Sie **Wissenschaftlichen Katalog **. Wählen Sie **Segmentation** und geben Sie `polyp segmentation` in **Public research keywords** ein. Um die gleiche Antwort zu überprüfen, öffnen Sie eine Python-Shell im laufenden Dienst mit `docker compose -p aimer -f compose.knowledge.yaml exec knowledge python` und geben Sie dieses Beispiel ein.

```python
import httpx

query = {
    "q": "Which models could segment colorectal polyps on colonoscopy images?",
    "goal": "segmentation", "format": "2d", "annotations": "masks", "audience": "researcher",
    "lang": "en", "public_query": "polyp segmentation colonoscopy",
}
response = httpx.post("http://127.0.0.1:8010/recommend", json=query, timeout=45)
response.raise_for_status()
answer = response.json()
print({key: answer[key] for key in ("catalog_status", "vector_status", "graph_status", "generation_status")})
print([(source["source"], source["status"], len(source["publications"])) for source in answer["literature"]])
print(answer["advice"]["status"], [entry["model"] for entry in answer["advice"]["candidates"]])
```

| Antwortfeld | Auslegung |
| --- | --- |
| `advice` | `candidates` `provisional`, `needs_annotations` oder `insufficient_evidence` sowie die Folgefrage und zitierte Studien. |
| `catalog_status` | `ok` bedeutet PostgreSQL beantwortet. Das Ergebnis kann Null-Matching-Modelle enthalten. |
| `vector_status` | `ready` bedeutet den dichten Zweig abgeschlossen. `not_requested` ist normal für direkte Modell-Lookups. Wenn Qdrant nicht verfügbar ist, behält der Dienst PostgreSQL Ergebnisse und verfügbare Ontologiepfade. |
| `graph_status` | `ready` bezeichnet eine veröffentlichte Ontologie-Traversal. `no_match` bedeutet, dass das Vokabular keinen übereinstimmenden aktiven Begriff enthielt. `pending`, `no_vocabulary` und `unavailable` bezeichnen separate Betriebsbedingungen. |
| `literature` | Jeder Live-Anbieter meldet `ok`, `busy`, `unavailable` oder `local_only`. Eine leere Liste wird erwartet, wenn die Live-Suche deaktiviert ist oder kein öffentliches Thema angefordert wurde. |
| `generation_status` | `warming` bedeutet, dass das Modell startet oder eine Rangfolge im Hintergrund berechnet wird. Bei `applied` hat der Server die Auswahl validiert. `no_selection` behält die Literaturliste nach einer leeren Auswahl bei. `disabled` bezeichnet die deaktivierte Generierung und `unavailable` einen fehlgeschlagenen Versuch. `not_requested` gilt für KAG und Anfragen ohne einzuordnende Kandidaten. |

Verblendete Vergleiche und Benchmark-Läufe erfordern die angeforderten Abrufmethoden. Ein Qdrant Ausfall während einer aktuellen Abfrage verhindert, dass der Dienst einen reduzierten Vergleich unter dem Namen der vollständigen Methode erstellt. Überprüfen Sie für die Telemetrie die Trace unabhängig in Ihrem konfigurierten Langfuse Projekt. [Spurkonfiguration](observabilite.md#langfuse-traces)

<a id="input-and-output-safeguards"></a>

## Input- und Output-Schutzmaßnahmen

Das Portal sendet eine CSRF-protected POST zur Suche. Der Wissensdienst validiert Feldnamen, Typen, Längen, normalisierten Text und aufgezählte Auswahlmöglichkeiten, bevor er Tools aufruft oder mit dem Tracing beginnt. Es lehnt doppelte Schlüssel, übergroße Anfragen und erkennbare Identifikatoren wie E-Mail-Adressen ab. Benutzer sollten nur Forschungsdeskriptoren eingeben. Pattern matching kann nicht feststellen, dass der klinische freie text anonymisiert wurde.

Nur Phrasen, die vollständig aus anerkannten wissenschaftlichen Begriffen bestehen, können die öffentlichen Literaturdienste erreichen. Eine Phrase, die einen unbekannten Begriff enthält, bleibt im lokalen Abruf. Modellnamen und lokale `q` Werte bleiben lokal. Eine Empfehlung ohne öffentliche Keywords kann ein vordefiniertes öffentliches Thema für ihre Aufgabe verwenden. Set `LITERATURE_LIVE=0` für den Offline-Betrieb. Bei RAG wählt der lokale Generator Modell- und Publikationskennungen aus den gefundenen Belegen, bei CAG Passagenkennungen aus dem öffentlichen Leitfaden. Der Server liefert die angezeigte Anleitung und löst Links auf. Langfuse zeichnet Bühnenzeiten, Zählungen, Quellstatus und öffentliche Identifikatoren auf.

<a id="study-evidence"></a>

## Studiennachweise

Erweitern Sie **Studienergebnisse** unter einer Publikation, um Anmerkungen, Population, berichtete Metriken und externe Validierung für genau dieses Modell und diese Studie zu sehen. Jeder gemeldete Fund verlinkt auf eine kurze Quellenpassage, Publikationsversion und PDF Seite. Die erste Veröffentlichung enthält sieben überprüfte Modell-Studienpaare aus fünf Papieren. Es enthält separate Datensätze in demselben Papier und separate Modellergebnisse für den gleichen Datensatz. Eine nicht überprüfte Beziehung oder ein undokumentiertes Feld wird explizit markiert. Ein Benchmark für einen unsichtbaren Datensatz legt nur den in seiner Quelle beschriebenen Umfang fest.

Um eine weitere Studie zu kuratieren, fügen Sie die Publikationsversion, Seitenlokatoren, kurze Auszüge, genaues Katalogmodell, Studienkennung und vier Felder zu `imaging/evidence/study-cards.json` hinzu. Verwenden Sie `null` für ein Feld, das in den überprüften Passagen fehlt. Bauen Sie den Katalog mit `python -m workshop_ml.catalog` in der Wissensumgebung neu auf. PostgreSQL bindet jede Karte an ihr Modell und ihre Veröffentlichung und nimmt sie in den Katalog-Fingerabdruck auf. Zum Beispiel identifizieren die CVC-ColonDB Karten die separaten U-Net und U-Net++ Baseline Zeilen. [PraNet, Tabelle 2](https://arxiv.org/pdf/2006.11392v4#page=7)

<a id="three-hospital-blinded-evaluation"></a>

## Drei-Krankenhaus verblindet Auswertung

In der zentralen Django-Administration öffnen Sie **Blinded Recommendation Evaluations**, wählen Sie **Add** aus, geben Sie Forschungsschlüsselwörter und eine Aufgabe ein und wählen Sie drei verschiedene Krankenhäuser aus. Ein Panel friert bis zu drei Kandidaten pro Methode in einem PostgreSQL Snapshot ein. Der Vergleich verwendet lokale lexikalische und vektorielle Abrufung für eine Liste und graphengestützte Abrufung mit Evidenzüberprüfung der Studie für die andere. Das Panel speichert die Source Edition und beide Kandidatenlisten. Live-Entdeckungen und optional generierte Rankings sind von diesem Vergleich ausgeschlossen.

Krankenhausmitglieder öffnen **Wissenschaftlicher Katalog → Verblendete Empfehlungsbewertungen** auf ihrer eigenen Subdomain. Jedes Krankenhaus sieht A und B in einer stabilen, randomisierten Reihenfolge. Die drei Zuweisungen beinhalten beide möglichen Aufträge. Reviewer sehen Modellnamen, Studien und Passagen. Sie bewerten Relevanz und Evidenzunterstützung von 1 bis 5. Jedes Krankenhaus und jeder Rezensent kann einmal pro Panel einreichen. Nach der dritten Einreichung sieht jedes teilnehmende Krankenhaus die Methoden und ihre Durchschnittswerte. Diese Werte messen die Bewertung der Empfehlungen durch die Gutachter.

<a id="import-a-licensed-athena-dump"></a>

## Importieren Sie eine lizenzierte Athena Dump

Verwenden Sie einen institutionellen Athena-Export, der SNOMED CT umfasst. Ein Administrator mit den entsprechenden Rechten lädt das ZIP zur privaten Speicherung herunter. Der Import akzeptiert die ZIP als geliefert oder ein Verzeichnis der extrahierten TSV Dateien. Es werden fünf OMOP CDM 5.4 Vokabulartabellen zusammengestellt: `VOCABULARY`, `CONCEPT`, `CONCEPT_SYNONYM`, `CONCEPT_RELATIONSHIP` und `CONCEPT_ANCESTOR`. Es liest Header, validiert das Vorhandensein eines datierten, aktiven SNOMED Vokabulars, zeichnet seine Veröffentlichung und SHA-256 Fingerabdruck auf und baut die Erwähnungen in einer PostgreSQL Transaktion wieder auf. Ein Fehler rollt den Ersatz zurück. Zusätzliche klinische und Vokabulartabellen im Export befinden sich außerhalb dieses Suchschemas. Sprachidentifikatoren bleiben in `omop.concept_synonym`. Die Sprachabdeckung hängt vom Export ab. [OHDSI CDM 5.4](https://ohdsi.github.io/CommonDataModel/cdm54.html) · [Athena](https://athena.ohdsi.org/) · [Lizenzierung SNOMED](https://www.snomed.org/get-snomed)

Liefern Sie unabhängige `KNOWLEDGE_DB_PASSWORD`, `QDRANT_API_KEY` und `NEO4J_PASSWORD` Werte über die Bereitstellungsumgebung. Die Wissensdienste können unabhängig vom Portal starten. Verwenden Sie den gleichen Compose-Projektnamen, wenn Sie den vollständigen Workshop starten.

```sh
docker compose -p aimer -f compose.knowledge.yaml up -d --build knowledge-graph-index
```

Der Knowledge API, Graph Indexer, PostgreSQL, Qdrant und Neo4j verwenden die Restart Policy `unless-stopped`. Verwenden Sie nach einem Docker-Neustart `docker compose -p aimer -f compose.knowledge.yaml ps`, um ihren Status zu überprüfen und wiederholen Sie den [Laufende Suchüberprüfung](#verify-a-running-search), um zu bestätigen, dass der veröffentlichte Katalog und die Ontologie verfügbar sind.

Für ein einzelnes eingehendes Archiv ist `ATHENA_EXPORT_DIR` auf ein vorhandenes Verzeichnis zu setzen (z. B. `D:/OMOP` unter Windows). Der Importeur führt es schreibgeschützt ein, wartet auf einen Stable ZIP mit einem lesbaren Zentralverzeichnis, validiert die Eingabe während des Streamings und verlässt sie nach dem Import. Bewahren Sie nur das beabsichtigte ZIP in diesem Posteingang auf. Führen Sie den gleichen Befehl mit `--force-recreate athena-import` für eine nachfolgende Freigabe aus.

```sh
docker compose -p aimer -f compose.knowledge.yaml --profile vocabulary up -d athena-import
docker compose -p aimer -f compose.knowledge.yaml logs -f athena-import
```

Um eine explizite Datei oder ein extrahiertes Verzeichnis im Mount auszuwählen, führen Sie den Importer direkt aus.

```sh
docker compose -p aimer -f compose.knowledge.yaml run --rm athena-import python -m workshop_ml.terminology /athena/vocabulary.zip
docker compose -p aimer -f compose.knowledge.yaml exec knowledge-postgres psql -U aimer_knowledge -c 'SELECT version, imported_at, fingerprint FROM kb.vocabulary_release'
```

Bewahren Sie die Archiv- und Datenbank-Backups im lizenzierten Speicher auf. Größe des PostgreSQL Datenvolumens für die unkomprimierten Tabellen, Indizes WAL und den temporären Speicherplatz. Container-Häfen sind intern. Verwenden Sie ein geschütztes Netzwerk und verschlüsselte Verbindungen für die Bereitstellung von Cross-Hosts. Für einen Katalogumbau führen Sie `python -m workshop_ml.catalog` im Wissenscontainer aus. Die Veröffentlichung wechselt nach Vektor-Upload und Metadatenvalidierung zur neuen Qdrant Sammlung. Die vorherige Sammlung bleibt durch bereits laufende Anfragen lesbar. Sowohl PostgreSQL als auch Qdrant zusammen. Betreiber können ersetzte oder unterbrochene `aimer_papers_*` Sammlungen entfernen, nachdem sie den aktiven Namen in `kb.catalog` bestätigt, die Leser entleert und ein Backup verifiziert haben.

<a id="neo4j-projection-and-recovery"></a>

## Neo4j Projektion und Erholung

Der `knowledge-graph-index` Service versöhnt den Katalog und die Vokabular-Fingerabdrücke einmal pro Minute. Es veröffentlicht nur den Graphen, der vom Artikelkorpus benötigt wird. Modell-, Papier- und Konzeptknoten verfügen über editionsspezifische Identifikatoren. `CITES` und `MENTIONS` verbinden die Beweise und `HAS_CHILD` und `MAPS_TO` unterstützen eine One-Hop-Erweiterung. Mapping-Gültigkeitsdaten und aktive Konzeptprüfungen gelten zum Abfragezeitpunkt. PostgreSQL liefert Namen, Zitierumfang und Freigabeinformationen.

```mermaid
flowchart LR
    Model["Modell"] -->|CITES| Paper["Artikel"]
    Paper -->|MENTIONS| Concept["Begriff"]
    Parent["Oberbegriff"] -->|HAS_CHILD| Concept
    Source["Quelle"] -->|MAPS_TO| Concept
```

Der Dienst schreibt eine neue Neo4j Edition, überprüft jede Charge und veröffentlicht dann seine ID in `kb.graph_release`. Ein unterbrochener Build lässt die letzte veröffentlichte Ausgabe intakt. Der Retriever verwendet eine Edition nur, wenn beide Fingerabdrücke übereinstimmen. Wenn es anhängig oder nicht verfügbar ist, wird der API Bericht `graph_status` und mit PostgreSQL und Qdrant fortgesetzt. Direkte Modell-Lookups benötigen das Diagramm nicht. Benutze `docker compose exec knowledge python -m workshop_ml.graph`, um dich sofort zu versöhnen. Halten Sie das Datenvolumen von Neo4j privat. Ein fehlender Neo4j Band kann aus einem wiederhergestellten PostgreSQL Katalog und Vokabular regeneriert werden. Alte Ausgaben können nach dem Auslaugen der Leser und dem Überprüfen ausgemustert werden `kb.graph_release`. [Neo4j Query API](https://neo4j.com/docs/query-api/current/query/)

<a id="compare-retrieval-over-time"></a>

## Vergleichen Sie Retrieval im Laufe der Zeit

Die Bildgebung CI veröffentlicht `benchmark-recherche/run.json` per Commit. Es enthält Recall@5, Reziproker Rang, Per-Query IDs und Latenz, den Corpus-Fingerabdruck und die Vokabularfreigabe. Die Integrations-Suite verwendet fünf öffentliche bibliographische Urteile und drei fabrizierte Terminologiefälle für Synonym, Hierarchie und Mapping Traversal. Verwenden Sie genehmigte, unabhängige Urteile von jeder Institution, um die Verwendung klinischer Forschung zu bewerten. Führen Sie für einen installierten Katalog einen Benchmark mit Ihren eigenen JSON Fällen aus dem Imaging-Verzeichnis aus.

```sh
uv run --locked --extra rag python -m benchmarks.retrieval --cases benchmarks/retrieval_reference.json
```
Das Artefakt `benchmark-knowledge-routing` umfasst zwölf Szenarien auf Englisch, Französisch, Niederländisch und Deutsch mit je drei Durchläufen. Geprüft werden die Bibliografie und der Verzicht auf eine Empfehlung bei unzureichender Evidenz im Standardpfad RAG, die mit Studien verknüpften KAG-Kandidaten und die von CAG zitierten Glossareinträge. Ein zweiter Bericht prüft, ob vier gleichzeitige Anfragen die Bibliografie erhalten und zusammen nur einen Modellaufruf zur Rangbildung auslösen. PostgreSQL, Qdrant und Neo4j verwenden isolierte Testdaten. Kontrollierte HTTP-Antworten von Ollama machen den Test reproduzierbar. Lade- und Generierungszeiten werden auf der eingesetzten Hardware gemessen.

<a id="updating-the-timm-bibliography"></a>

## Aktualisierung der timm Bibliographie

Wenn eine Abhängigkeits-Pull-Anfrage die timm Version ändert, führen Sie Folgendes in `imaging/` aus. Vergeben Sie die aktualisierten Beweisdateien auf dem gleichen Zweig wie Pin und Lockfile. Die Aktualisierung liest die verschlagwortete Upstream-Dokumentation, löst neu zitierte arXiv Papiere und behält den verifizierten Publisher DOIs für Architekturen wie TinyNeXt bei. CI baut den Katalog offline und prüft, ob jedes installierte Modell ein Zitat hat.

```sh
uv sync --locked --extra rag --python 3.15.2
uv run --locked --extra rag python tools/refresh_literature.py --catalog-only
```
