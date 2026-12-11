<a id="literature-search-and-experiment-tracking"></a>

# Literatursuche und Experiment-Tracking

[English](../observabilite.md) · [Français](../fr/observabilite.md) · [Nederlands](../nl/observabilite.md) · **Deutsch**

<a id="corpus-and-retrieval"></a>

## Corpus und Retrieval

Der Wissensdienst indexiert Dokumente in PostgreSQL und Vektoren in Qdrant aus timm, SMP und die wissenschaftlichen Abstracts in `imaging/evidence/`. Die Architektur- und Papiertabellen in der getaggten timm Dokumentation identifizieren Modellfamilien. Jede Referenz erfasst, ob sie eine Architektur, eine Familie, eine Gewichtsvariante oder ein Bewertungsverfahren beschreibt. Ein Familienpapier kann mehrere Modelle abdecken. [timm-Dokumentation](https://huggingface.co/docs/timm/)

Der Steckverbinder LangChain arXiv ruft Datensätze nach Kennung ab. Der PubMed-Anschluss ruft überprüfte PMIDs über Entrez EFetch ab. Die PubMed-Erlaubnisliste und Wiederverwendungsinformationen sind in `imaging/tools/refresh_literature.py`. Der Korpus enthält *The Medical Segmentation Decathlon* von Michela Antonelli und Kollegen als Bewertungsreferenz für die Segmentierung. Artikelzuweisung und Lizenzinformationen werden in `articles.json` aufgezeichnet. arXiv verteilt deskriptive Metadaten unter CC0. [Artikel und Lizenz](https://pmc.ncbi.nlm.nih.gov/articles/pmid/35840566/) · [arXiv API-Begriffe](https://info.arxiv.org/help/api/tou.html)

Erfrischen Sie sich von `imaging/` mit Netzwerkzugang.

```sh
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

Local Retrieval funktioniert offline. Der Katalog, arXiv und PubMed Agenten laufen gleichzeitig, wenn die Live-Entdeckung aktiviert ist. Der Evidenzagent überprüft die Studienergebnisse und passt die Live-Publikation IDs mit den Zitaten zusammen. Wenn sowohl `OLLAMA_URL` als auch `OLLAMA_MODEL` konfiguriert sind, kann der private Generator Kandidaten aus den abgerufenen Beweisen einordnen. In der Antwort wird angegeben, ob eine validierte Auswahl angewandt wurde. Die klinische Leistung erfordert eine separate Bewertung der beabsichtigten Population. [Retrieval und OMOP Vokabular](knowledge.md#verify-a-running-search)

<a id="langfuse-traces"></a>

## Langfuse Spuren

Set `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY` und `LANGFUSE_SECRET_KEY` für den Wissensdienst. Stellen Sie diesen Dienst neu her und suchen Sie den **Wissenschaftlichen Katalog**. In Langfuse öffnen Sie eine `literature-rag` Trace für eine Empfehlung oder `literature-search` für einen Retrieval-only Request. Die Spannen melden die Dauer der Phase, die Quellenverfügbarkeit, die Anzahl der Übereinstimmungen und das öffentliche Zitieren IDs. Eine Empfehlung zeigt auch, ob die private Generation dazu beigetragen hat. Der Callback lässt Abfragetext, Eingabeaufforderungen, generierten Text und Bilder aus. [Langustenbeobachtungen](https://langfuse.com/docs/observability/overview)

Eine erfolgreiche Methodenfrage erzeugt einen `cag-agent`-Span mit `route=cag` und `generation_status=applied`. Nach einem fehlgeschlagenen CAG-Aufruf enthält der `literature-rag`-Trace den Status `cag_status`. CAG und die optionalen Graph- und Vektorabfragen teilen sich ein Zeitbudget, einschließlich der Suchen nach Encodern und PDF-Passagen. Die Metadaten enthalten nur vorgesehene Statuswerte und Zähler. Prompts, Leitfadentext und Inhalte privater Wissensbasen werden nicht exportiert.

<a id="mlflow-experiments"></a>

## MLflow Experimente

Setzen Sie `MLFLOW_TRACKING_URI=http://mlflow:5000` in `.env` und starten Sie das Tracking-Profil.

```sh
docker compose --profile tracking up -d --build mlflow portal alpha-worker beta-worker gamma-worker
```

Offen [localhost:5000](http://localhost:5000). Jedes `aimer/tenant-<id>` Experiment gruppiert die Versuche dieses Mieters. Der Arbeitnehmer erhält den Mieter des Jobs ID, auch wenn ein Krankenhaus den Upload seines Teams verarbeitet. Jeder Versuch zeichnet Aufgabe, PyTorch-Version, Dauer und Endstatus auf. Segmentierung erfasst Encoder, Decoder, Epochen und Trainingsverlust. Flower zeichnet den lokalen Bewertungsverlust nach Runde auf. Zählen zeichnet Bild- und Flugzeugsummen auf.

Die lokale MLflow UI ist für Betreiber. Konfigurieren Sie die Authentifizierung und Autorisierung MLflow oder betreiben Sie einen privaten Server pro Institution, bevor Sie Krankenhausbenutzern direkten Zugriff gewähren. Das `mlflow-data` Volume enthält Tracking Metadaten. Bilder, Checkpoints und Case-Level-Ergebnisse bleiben in ihrem vorgesehenen Speicher. [MLflow-Tracking](https://mlflow.org/docs/latest/ml/tracking/)

Setzen Sie `MLFLOW_TRACKING_URI` im Benchmark-Prozess, um das öffentliche synthetische Protokoll in `aimer/benchmark/comptage` zu protokollieren. Es zeichnet den Commit, Protokoll-Hashes, Präzision, Rückruf, Mittelwert absoluter Fehler und Latenz auf. Für ein privates Manifest, setzen `MLFLOW_BENCHMARK_EXPERIMENT` um das Ziel explizit auszuwählen.

Die Drei-Krankenhaus-Wiederholung protokolliert jede erfolgreiche Ausführung auf `aimer/benchmark/poisoning`. Vergleichen Sie `subtle.detection.rate`, `coordinated.detection.rate` und `rounds.false_positive.rate` mit ihren Geschwistern `.total`, `.low95` und `.high95`. Der `series` Parameter identifiziert die Kohorte und Politik, und `step_N_commit` identifiziert jeden historischen Punkt. Ein Tracking-Schreibfehler schlägt den Benchmark fehl. [Reproduzieren Sie die Kohorte und öffnen Sie das Tracking-UI](benchmark.md#three-hospital-poisoning-detection)

<a id="worker-resources-and-network-traffic"></a>

## Worker-Ressourcen und Netzwerkverkehr

Öffnen Sie die Imaging-Werkstatt des Eigentümers, um neben jedem Auftrag das neueste Beispiel zu sehen. Mitarbeiter senden Messungen mit Fortschritts-, Herzschlag- und Terminalaktualisierungen unter Verwendung des aktuellen Mietvertrags. Wenn das Tracking konfiguriert ist, zeichnet MLflow eine Reihe von Ressourcenmessungen für jeden 30-Sekunden-Herzschlag und einen letzten Snapshot für erfolgreiche und fehlgeschlagene Versuche auf. Der Schritt vergeht bei diesem Versuch Sekunden. Die Benchmark-Artefakte umfassen ihre eigene lokale Ressourcen-Snapshot und Felder pro Sekunde verarbeitet. [Beprobung durch die Arbeitnehmer](../../imaging/workshop_ml/resources.py) · [Portal Job Updates](../../website/jobs.py)

| Messung | Anwendungsbereich und Auslegung |
| --- | --- |
| Verstrichene Zeit und CPU | Wandsekunden, Prozess CPU Sekunden und durchschnittliche CPU Nutzung seit Beginn des Versuchs. Mehrere aktive CPU Kerne können einen Wert von über 100% ergeben. |
| RAM | Aktueller Einwohner-Satz und höchstes beprobtes Gebietsansässiges in MiB. Der Prozess wird jede Sekunde gesampelt und wenn ein Bericht gesendet wird. Zwischen den Proben können sehr kurze Spikes auftreten. |
| GPU und NPU | Der Job zeichnet das zugewiesene Gerät, den Speicher, der durch seinen PyTorch-Prozess zugewiesen wird, und den Peak des Versuchs in MiB auf, wenn die Laufzeit sie freigibt. Die Hardwareauslastung ist ein geräteweiter Prozentsatz und kann andere Anwendungen umfassen. Nicht unterstützte Zähler entfallen. MLflow zeichnet das Gerät als Laufparameter und numerische Zähler mit dem endgültigen Snapshot auf. |
| Lagerung | Gesamtes, verwendetes und kostenloses GiB im Dateisystem mit dem temporären Verzeichnis des Mitarbeiters. Wo das Betriebssystem sie aussetzt, geben Prozess-Lese- und Schreibzähler übertragene MiB über den Versuch. Die Kapazität wird mit anderen Benutzern dieses Dateisystems geteilt. |
| Netz | Erhaltene Bewerbungsbytes für Auftragseingaben, Checkpoints, Beiträge und Orthanc-Antworten sowie Ergebnisbytes, die an den HTTP Transport übergeben wurden. Die Gesamtsumme umfasst keine Transportkosten, Portalkontrollanfragen und Flower den nativen GRPC-Verkehr. Ein unterbrochener Upload kann Bytes enthalten, die der Server nie bestätigt hat. |

Das Portal akzeptiert Ressourcen nur von dem in Anspruch genommenen Mitarbeiter mit dem aktuellen Mietvertrag und beginnt eine neue Probe beim Wiederversuch. Metriken enthalten nur Zahlen. Die Seite **Workspace-Aktivität** des Besitzers listet Zeit, Benutzer ID, benannte Aktion, HTTP Ergebnis und abgelaufene Millisekunden auf. Aktionen werden auf das aktuelle Krankenhaus oder Team ausgerichtet. Fortschrittsabfragen und Service API Anrufe sind ausgeschlossen. Das Journal speichert kein Bild, Abfragetext, Einladungs-Token, Anfragekörper oder vollständig URL. Legen Sie für diese Prüfungsunterlagen die Grundsätze für Zugang, Ausfuhr und Aufbewahrung des Instituts fest [Workspace Journal](../../website/activity.py) · [Zugang zu medizinischen Objekten](medical-records.md)
