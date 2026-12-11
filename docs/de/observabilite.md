<a id="literature-search-and-experiment-tracking"></a>

# Literatursuche und Experiment-Tracking

[English](../observabilite.md) · [Français](../fr/observabilite.md) · [Nederlands](../nl/observabilite.md) · **Deutsch**

<a id="corpus-and-retrieval"></a>

## Quellen und Literaturrecherche

Der Wissensdienst indexiert die Dokumente aus timm, SMP und den wissenschaftlichen Abstracts unter `imaging/evidence/` in PostgreSQL und speichert ihre Vektoren in Qdrant. Die Architektur- und Publikationstabellen der jeweiligen timm-Version ordnen Modelle ihren Familien zu. Jeder Literaturverweis gibt an, ob er eine Architektur, eine Modellfamilie, eine Variante der Gewichte oder ein Bewertungsverfahren beschreibt. Eine Publikation kann mehrere Modelle einer Familie abdecken. [timm-Dokumentation](https://huggingface.co/docs/timm/)

Der arXiv-Konnektor von LangChain ruft Publikationen anhand ihrer Kennung ab. Der PubMed-Konnektor liest die geprüften PMIDs über Entrez EFetch. Die zugelassenen PubMed-Kennungen und Angaben zur Nachnutzung stehen in `imaging/tools/refresh_literature.py`. Zum Korpus gehört *The Medical Segmentation Decathlon* von Michela Antonelli und ihrem Team als Referenz für die Bewertung der Segmentierung. `articles.json` enthält Quellen- und Lizenzangaben. arXiv stellt die beschreibenden Metadaten unter CC0 bereit. [Artikel und Lizenz](https://pmc.ncbi.nlm.nih.gov/articles/pmid/35840566/) · [arXiv-Nutzungsbedingungen](https://info.arxiv.org/help/api/tou.html)

Führen Sie die Aktualisierung im Verzeichnis `imaging/` mit Netzwerkzugang aus.

```sh
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

Die lokale Suche funktioniert offline. Bei aktivierter Live-Recherche durchsuchen drei Agenten gleichzeitig den Katalog, arXiv und PubMed. Der Evidenzagent gleicht Publikationskennungen mit den Katalogzitaten ab und vergleicht gespeicherte Studienkarten mit den freigegebenen Fassungen. Die Live-Suche zeigt neue Treffer in der Antwort an, ohne sie in die Leseliste einzutragen. Für die gemeinsame Bibliothek sucht die Literaturüberwachung getrennt davon nach ihren konfigurierten Themen und veranlasst den Abruf zulässiger PDFs. Die PDF-Suche liest bereits indexierte Einträge der Literaturüberwachung.

Mit `OLLAMA_URL` kann der lokale Generator die belegten Kandidaten mit `medgemma2:26b` ordnen. Über `OLLAMA_MODEL` lässt sich ein anderes installiertes Modell auswählen. Bei RAG bedeutet `applied`, dass mindestens ein ausgewählter Kandidat eine ihm zuvor zugeordnete Referenz zitiert. Die Studienkarte gibt Aufschluss darüber, für welche Population Ergebnisse vorliegen. Die klinische Leistung muss an der vorgesehenen Zielpopulation untersucht werden. [Literatursuche und OMOP-Vokabular](knowledge.md#verify-a-running-search)

<a id="langfuse-traces"></a>

## Suchanfragen in Langfuse nachvollziehen

Setzen Sie `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY` und `LANGFUSE_SECRET_KEY` für den Wissensdienst und erstellen Sie dessen Container neu. Suchen Sie dann im **Wissenschaftlichen Katalog**. Öffnen Sie in Langfuse für eine Empfehlung den Trace `literature-rag`, für einen reinen Abruf `literature-search`. Die einzelnen Spans zeigen Dauer, Verfügbarkeit der Quellen, Trefferzahlen und öffentliche Zitatkennungen. Bei Empfehlungen sehen Sie zusätzlich, ob der lokale Generator beteiligt war. Suchtexte, Prompts, generierte Texte und Bilder werden dabei nicht übertragen. [Langfuse-Dokumentation](https://langfuse.com/docs/observability/overview)

Bei einer erfolgreichen Methodenfrage zeigt der `cag-agent`-Span `route=cag` und `generation_status=applied`. CAG hat dann die gewählten Leitfadenpassagen und deren Themenabdeckung geprüft. Es wählt dabei kein Modell und zitiert keine Publikation. Nach einem fehlgeschlagenen CAG-Aufruf enthält der `literature-rag`-Trace den Status `cag_status`. CAG und die optionalen Graph- und Vektorabfragen teilen sich ein Zeitbudget, einschließlich der Suchen nach Encodern und PDF-Passagen. Die Metadaten enthalten nur vorgesehene Statuswerte und Zähler. Prompts, Leitfadentext und Inhalte privater Wissensbasen werden nicht exportiert.

<a id="mlflow-experiments"></a>

## Experimente mit MLflow verfolgen

Setzen Sie `MLFLOW_TRACKING_URI=http://mlflow:5000` in `.env` und starten Sie das Tracking-Profil.

```sh
docker compose --profile tracking up -d --build mlflow portal alpha-worker beta-worker gamma-worker
```

Öffnen Sie die [lokale MLflow-Oberfläche](http://localhost:5000). Unter `aimer/tenant-<id>` finden Sie die erfassten Ausführungsversuche des jeweiligen Mandanten. Der Worker verwendet die Mandantenkennung des Auftrags auch dann, wenn die Klinik einen Upload eines ihrer Teams verarbeitet. Solange MLflow erreichbar ist, erfasst es Aufgabe, PyTorch-Version, Dauer und Endzustand. Beim Segmentierungstraining kommen Encoder, Decoder, Epochen und Trainingsverlust hinzu. Flower protokolliert den lokalen Validierungsverlust pro Runde, die Objektzählung die Anzahl der Bilder und Bildebenen.

Scheitert das Tracking vor dem Anlegen des Laufs, protokolliert der Worker eine Warnung und führt die Aufgabe ohne MLflow-Eintrag aus. Scheitert das Schreiben der Startparameter nach dem Anlegen, versucht der Worker, den Lauf als `FAILED` zu markieren. Dieser Lauf kann im Experiment sichtbar bleiben, während die Aufgabe ohne Tracking weiterläuft. Treten beim Schreiben von Messwerten, Dauer oder Endzustand später Fehler auf, protokolliert der Worker ebenfalls Warnungen. Solche Fehler unterbrechen die Ausführung der Aufgabe nicht. Ihr MLflow-Eintrag kann unvollständig bleiben.

Die lokale MLflow UI ist für Betreiber. Konfigurieren Sie die Authentifizierung und Autorisierung MLflow oder betreiben Sie einen privaten Server pro Institution, bevor Sie Krankenhausbenutzern direkten Zugriff gewähren. Das `mlflow-data` Volume enthält Tracking Metadaten. Bilder, Checkpoints und Case-Level-Ergebnisse bleiben in ihrem vorgesehenen Speicher. [MLflow-Tracking](https://mlflow.org/docs/latest/ml/tracking/)

Setzen Sie `MLFLOW_TRACKING_URI` im Benchmark-Prozess, um den öffentlichen synthetischen Testlauf unter `aimer/benchmark/comptage` zu protokollieren. Erfasst werden Commit, Prüfsummen des Protokolls, Präzision, Recall, mittlerer absoluter Fehler und Laufzeit. Wählen Sie bei einem privaten Manifest das Ziel mit `MLFLOW_BENCHMARK_EXPERIMENT` ausdrücklich aus.

Die Drei-Krankenhaus-Wiederholung protokolliert jede erfolgreiche Ausführung auf `aimer/benchmark/poisoning`. Vergleichen Sie `subtle.detection.rate`, `coordinated.detection.rate` und `rounds.false_positive.rate` mit ihren Geschwistern `.total`, `.low95` und `.high95`. Der `series` Parameter identifiziert die Kohorte und Politik, und `step_N_commit` identifiziert jeden historischen Punkt. Ein Tracking-Schreibfehler schlägt den Benchmark fehl. [Reproduzieren Sie die Kohorte und öffnen Sie das Tracking-UI](benchmark.md#three-hospital-poisoning-detection)

<a id="worker-resources-and-network-traffic"></a>

## Worker-Ressourcen und Netzwerkverkehr

Als Eigentümer sehen Sie im Workshop für Bildgebung neben jedem Auftrag die letzte Messung. Der Worker sendet Messwerte mit Fortschrittsmeldungen, Lebenszeichen und Abschlussmeldungen für die aktuelle Reservierung. Bei aktiviertem Tracking sendet der Worker alle 30 Sekunden mit dem Lebenszeichen Ressourcenwerte an MLflow sowie eine letzte Messung am Ende des Versuchs. Bei einem Ausfall können Messwerte fehlen. Die Schrittachse gibt die seit Beginn des Versuchs verstrichenen Sekunden an. Benchmark-Artefakte enthalten eine eigene lokale Ressourcenmessung und die Zahl der verarbeiteten Bildfelder pro Sekunde. [Ressourcenmessung im Worker](../../imaging/workshop_ml/resources.py) · [Auftragsmeldungen im Portal](../../website/jobs.py)

| Messgröße | Was wird erfasst? |
| --- | --- |
| Laufzeit und CPU | Verstrichene Sekunden, CPU-Zeit des Prozesses in Sekunden und durchschnittliche CPU-Auslastung seit Versuchsbeginn. Bei mehreren aktiven CPU-Kernen sind Werte über 100 % möglich. |
| Arbeitsspeicher (RAM) | Aktuell belegter residenter Speicher (RSS) des Prozesses und höchster gemessener Wert in MiB. Gemessen wird jede Sekunde sowie beim Senden eines Berichts. Kurze Spitzen zwischen den Messzeitpunkten können unentdeckt bleiben. |
| GPU und NPU | Zugewiesenes Gerät, vom PyTorch-Prozess belegter Gerätespeicher und Höchstwert je Versuch in MiB, soweit die Laufzeitumgebung diese Werte bereitstellt. Die prozentuale Geräteauslastung kann andere Anwendungen einschließen. Nicht verfügbare Zähler entfallen. MLflow erfasst das Gerät als Laufparameter und die numerischen Zähler mit der Abschlussmessung. |
| Dateisystem | Gesamter, belegter und verfügbarer Speicher in GiB auf dem Dateisystem mit dem temporären Verzeichnis des Workers. Falls das Betriebssystem sie bereitstellt, geben die E/A-Zähler des Prozesses die pro Versuch gelesenen und geschriebenen MiB an. Andere Nutzer desselben Dateisystems teilen sich die verfügbare Kapazität. |
| Netzwerk | Erfasst werden die empfangenen Nutzdaten für Auftragseingaben, Checkpoints, Modellbeiträge und Orthanc-Antworten sowie die beim Versand an die HTTP-Schicht übergebenen Ergebnisdaten. Transport-Overhead, Steueranfragen ans Portal und der native gRPC-Verkehr von Flower gehen nicht in die Summe ein. Nach einem unterbrochenen Upload kann der Zähler auch Bytes enthalten, deren Empfang der Server nie bestätigt hat. |

Das Portal übernimmt Messwerte nur vom autorisierten Worker mit gültiger Auftragszuweisung. Bei einem neuen Versuch beginnen die Zähler wieder bei null. Die Metriken enthalten nur Zahlen. Die Seite **Arbeitsbereichsaktivität** zeigt dem Eigentümer Zeitpunkt, Benutzerkennung, Aktion, HTTP-Status und Dauer in Millisekunden für die jeweilige Klinik oder das Team. Statusabfragen und Dienst-API-Aufrufe bleiben außerhalb dieses Journals. Es speichert weder Bilder und Suchtexte noch Einladungstoken, Anfrageinhalte oder vollständige URLs. Legen Sie Zugriffsrechte, Export und Aufbewahrung für diese Prüfprotokolle fest. [Aktivitätsjournal](../../website/activity.py) · [Zugriff auf medizinische Objekte](medical-records.md)
