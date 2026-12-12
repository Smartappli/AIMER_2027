<a id="workshop-architecture"></a>

# Architektur des Workshops

[English](../architecture.md) · [Français](../fr/architecture.md) · [Nederlands](../nl/architecture.md) · **Deutsch**

Mit AIMER2027 können Ärztinnen, Ärzte und Forschende Bilder auswerten, mit anderen Kliniken ein Modell trainieren und die Veröffentlichung hinter einer Empfehlung finden. Ein über das Portal hochgeladenes Bild gelangt in den verschlüsselten Speicher. Orthanc-Bilder und Bilder für das föderierte Training werden in der jeweiligen Klinik gelesen. Bei aktivierter Online-Recherche erhalten arXiv und PubMed die eingegebenen öffentlichen Suchbegriffe. Bleibt das Feld leer, verwendet der Dienst ein vorgegebenes Thema zur gewählten Aufgabe. Vor dem Versand prüft er jedes Wort gegen seinen öffentlichen Wortschatz. Die lokale Frage bleibt in der Einrichtung. [Workshop-Leitfaden](workshop.md)

<a id="service-map"></a>

## Dienste und Verbindungen

Eine Einrichtung kann den gesamten Workshop betreiben oder einen Rechenknoten über HTTPS an ein bestehendes Portal anschließen. Der Browser zeigt auf Wunsch eine 3D-Figur an. Zum Vorlesen verwendet er eine lokal installierte Stimme. [Installation in der Klinik](hospital-installation.md) · [Wissenschaftliche Präsentation](scientific-avatars.md)

Die Pfeile zeigen, welche Komponente eine Anfrage auslöst. Die im Diagramm dargestellte Krankenhausgruppe gibt es jeweils für Alpha, Beta und Gamma. Gepunktete Linien stehen für den optionalen nativen Betrieb mit Flower. Compose fasst die Rollen für die Entwicklung zusammen. Im Einsatz stellt jede Einrichtung eigene Datenverzeichnisse, Zugangsdaten, Netzwerkgrenzen und TLS bereit. [Compose-Konfiguration](../../compose.yaml) · [Installation und Betrieb](exploitation.md)

```mermaid
flowchart LR
    accTitle: Dienste und Datenwege der Einrichtungen
    accDescr: Das Portal verbindet Eigentümer und Worker. Das Gateway überträgt Objekte. Unabhängige Klinikprüfer bewerten Modelle. Der Katalog erhält Suchmerkmale.
    users["Forschende und Verantwortliche"]
    subgraph shared["Gemeinsame Dienste"]
        portal["Django-Portal auf Granian ASGI"]
        pg[("PostgreSQL 19<br/>Konten, Aufträge und Studien")]
        records["Medizinischer Speicher<br/>und Objekt-Gateway"]
        rust[("RustFS<br/>verschlüsselte Objekte")]
        release["Dienst für Modellfreigabe"]
        search["Wissenschaftlicher Suchdienst"]
    end
    subgraph site["Jede teilnehmende Klinik"]
        worker["Bildgebungs-Worker"]
        data["Lokale Daten oder Orthanc-PACS"]
        review["Unabhängige Prüfung<br/>und private Testdaten"]
    end
    kms["KMS der Einrichtung"]
    flower["Flower-gRPC-Koordination"]
    users --> portal
    worker -->|Aufträge und Fortschritt| portal
    worker -->|lesen| data
    worker -->|signierte Übertragungen| records
    portal --> pg
    portal -->|Uploads und Ergebnisse| records
    records --> rust
    records --> kms
    release -->|Entscheidungen| portal
    release -->|Modelldatei| records
    release -->|Prüfung| review
    worker -.->|signierte Prüfsummen| flower
    review -.->|verschlüsselte Beiträge und freigegebenes Mittel| flower
    portal -->|Forschungsfrage| search
```

Der Speicherbereich im Diagramm zeigt zwei Zugangswege zum selben Verschlüsselungscode. Browser-Uploads und -Downloads verarbeitet das Portal im eigenen Prozess. Worker und Freigabedienst verwenden den separaten Dienst `object-gateway` mit einer signierten, zeitlich begrenzten Berechtigung für ein bestimmtes Objekt und eine HTTP-Methode. Der Speicherdienst protokolliert das Ergebnis von Lese- und Schreibvorgängen in PostgreSQL. Auch die Ablehnung einer gültigen Berechtigung für die falsche HTTP-Methode wird dort erfasst. Fehlt die Berechtigung oder ist die Signatur ungültig, antwortet das Gateway mit 403, bevor ein `RecordAccess`-Eintrag entsteht. [Speicheranbindung und Gateway](../../website/medical_storage.py) · [Schlüsselverwaltung und Wiederherstellung](medical-records.md)

<a id="how-medical-records-are-encrypted-and-signed"></a>

## Wie medizinische Aufzeichnungen verschlüsselt und signiert werden

Portal und Objekt-Gateway verschlüsseln und signieren jedes hochgeladene Bild, jede Maske, jeden Zählbericht und jeden Modell-Checkpoint vor der Ablage in RustFS. Der lokale Archivbefehl verwendet dasselbe Format für Exporte am Standort. Version 1 beginnt mit einem lesbaren Header für Schlüsselversion und verschlüsselten Dokumentschlüssel. Darauf folgen der verschlüsselte Inhalt, sein Authentifizierungs-Tag und die Signatur der Einrichtung. Da die Objektkennungen im lesbaren Header stehen, dürfen sie weder Patientennamen noch andere identifizierende Angaben enthalten. [Verschlüsselungsformat](../../website/envelope.py) · [Speicheranbindung](../../website/medical_storage.py)

| Mechanismus | Was es in dieser Implementierung schützt |
| --- | --- |
| AES-256-GCM | Für jedes Objekt werden ein zufälliger 32-Byte-Dokumentschlüssel und eine 12-Byte-Nonce erzeugt. AES-GCM authentifiziert das gesamte Headerpräfix als zusätzliche Daten. Das 16-Byte-Tag macht Änderungen am verschlüsselten Inhalt oder am gebundenen Header erkennbar. [NIST SP 800-38D](https://csrc.nist.gov/pubs/sp/800/38/d/final) |
| ML-KEM-768 | Beim Schreiben wird für den registrierten öffentlichen Schlüssel der Einrichtung ein gemeinsames Geheimnis erzeugt. Die Datei enthält das Kapselungschiffrat. Beim Lesen stellt KMS das gemeinsame Geheimnis mit dem privaten Schlüssel der Einrichtung wieder her. [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) |
| HKDF-SHA-384 und AES-GCM zum Schutz des Dokumentschlüssels | HKDF leitet aus dem gemeinsamen Geheimnis, einem neuen Salt von 48 Byte, einer Formatkennung und den kanonischen Objektattributen einen 32-Byte-Schlüssel ab. Ein zweiter AES-GCM-Vorgang verschlüsselt damit den Dokumentschlüssel mit eigener 12-Byte-Nonce und authentifiziert die Attribute. [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869.html) |
| ML-DSA-65 | Ein separater KMS-Schlüssel signiert die Formatkennung gefolgt vom SHA-384-Digest über Headerpräfix, verschlüsselten Inhalt und GCM-Tag. Die 3.309 Byte lange Signatur weist den Dienst der Einrichtung aus, der die Datei geschützt hat. Die klinische Freigabe wird getrennt dokumentiert. [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) |
| Argon2id | Django speichert für jedes neue Passwort einen gesalzenen, speicherharten Hash. Beim Anmelden berechnet es den Hash neu, um das Passwort zu überprüfen, und kann einen unterstützten älteren Hash nach erfolgreicher Authentifizierung aktualisieren. Medizinische Dokumentschlüssel werden unabhängig von Passwörtern generiert. [Authentifizierungskonfiguration](../../AIMER2027/settings.py) |

<a id="follow-one-image-through-the-envelope"></a>

### Wie ein Bild verschlüsselt, signiert und wieder geöffnet wird

1. **Schlüssel der Klinik prüfen.** Beim Schreiben liest der Dienst die aktive Schlüsselversion des Mandanten und ruft die öffentlichen Schlüssel aus AWS KMS ab. Er gleicht für jeden Schlüssel die unveränderliche ARN, den Algorithmus und den SHA-256-Fingerabdruck mit dem separat geführten Register ab. So verwendet er nur die von der Klinik genehmigten Schlüssel für Empfänger und Signatur. [Schlüsselregistrierung und Verwendung öffentlicher Schlüssel](../../website/record_keys.py)
2. **Dokumentschlüssel schützen.** Der Dienst erzeugt einen zufälligen 256-Bit-Dokumentschlüssel. Die ML-KEM-Kapselung liefert ein gemeinsames Geheimnis und ein 1.088 Byte langes Chiffrat. HKDF leitet aus Geheimnis, Salt und Objektkontext einen Schlüssel ab, mit dem AES-GCM den Dokumentschlüssel verschlüsselt. Der Header enthält Kapselung, Salt, Nonces und verschlüsselten Dokumentschlüssel. Die privaten KMS-Schlüssel bleiben in KMS. [Verschlüsselung und Schlüsselableitung](../../website/envelope.py)
3. **Bild verschlüsseln und signieren.** AES-GCM verschlüsselt das Bild blockweise. Formatkennung, Headerlänge und vollständiger Header werden als zusätzliche Daten authentifiziert. Die Objektbindung umfasst Mandant, Auftrag, Rolle als Ein- oder Ausgabe und Objektkennung. Der Dienst berechnet einen SHA-384-Hash über Headerpräfix, verschlüsseltes Bild und Tag und lässt Domänenkennung und Hash mit dem Signaturschlüssel der Klinik signieren. Erst nach erfolgreicher Signatur speichert er das Objekt in RustFS. [Verschlüsselungsformat](../../website/envelope.py) · [Speicheranbindung](../../website/medical_storage.py)
4. **Datei vor dem Lesen prüfen.** Der Aufrufer übergibt die erwartete Objektkennung. Der Dienst prüft Header und Schlüsselversion, lässt KMS das Geheimnis entkapseln, leitet den Schlüssel erneut ab und authentifiziert den verschlüsselten Dokumentschlüssel. Er entschlüsselt das Bild in eine private temporäre Datei und prüft das GCM-Tag sowie die Signatur mit dem registrierten öffentlichen Schlüssel. Erst dann erhält der Aufrufer Zugriff. Ein verändertes Bild, ein falscher Mandant oder ein ausgetauschter öffentlicher Schlüssel lässt die Prüfung scheitern. Die Speicheranbindung protokolliert das Ergebnis. [Lesezugriff und Protokollierung](../../website/medical_storage.py) · [Tests für Manipulation und Mandantentrennung](../../website/test_medical_storage.py)

Das Gateway prüft zusätzlich eine zeitlich befristete Zugriffsberechtigung für das angeforderte Objekt und die verwendete HTTP-Methode. Während der Verarbeitung liegen Klartext und Arbeitsschlüssel kurzzeitig im Dienst vor. Schützen Sie daher im Produktivbetrieb den Transport sowie temporäre Upload- und Arbeitsverzeichnisse. [Zugriff und Betrieb des Gateways](medical-records.md#trust-and-access)

**Schlüsselrotation und Wiederherstellung.** Neue Objekte verwenden die aktive Schlüsselversion. Eine außer Dienst gestellte Version kann vorhandene Objekte noch öffnen, bis diese mit der neuen Version verschlüsselt sind. Eine widerrufene Version ist auch bei alten Sicherungen gesperrt. AWS KMS übernimmt die privaten Operationen für Entkapselung und Signatur. Das Portal verwendet die öffentlichen Schlüssel aus `cryptography` für die ML-KEM-Kapselung und die ML-DSA-Signaturprüfung. Die Einrichtung verwaltet KMS-Berechtigungen, Sicherungen und Aufbewahrung. Zur Wiederherstellung braucht sie das passende Schlüsselregister und Zugriff auf die benötigte private Schlüsselversion. PostgreSQL-Metadaten, Transportwege, Sicherungen und Arbeitsvolumes benötigen eigenen Schutz. Integrationstests mit einem Test-KMS prüfen Schreiben und Lesen, Manipulation, Mandantenwechsel, Rotation, Widerruf und Wiederherstellung. [Anleitung zur Wiederherstellung](medical-records.md) · [Integrationstests](../../website/test_medical_storage.py)

<a id="tenants-and-authority"></a>

## Mandanten und Berechtigungen

Die öffentliche Domain dient der zentralen Verwaltung. Jede Klinik, Forschungseinrichtung oder Universität erhält eine eigene Subdomain und ein eigenes PostgreSQL-Schema. Abteilungen, Labore oder Fakultäten können untergeordnete Arbeitsbereiche mit eigenen Mitgliedern und Verantwortlichen erhalten. Dieselbe Person kann deshalb auf `radiology.alpha.localhost` und `alpha.localhost` unterschiedliche Rechte haben. `django-tenants` wählt das Schema anhand des Hosts aus. `django-tenant-users` verwendet eine gemeinsame Kontoidentität und ermittelt die Berechtigungen im ausgewählten Arbeitsbereich. Sitzungen sind an den Mandanten gebunden. [Django-Konfiguration](../../AIMER2027/settings.py) · [Einrichtungen, Abteilungen und Teams](workshop.md#institutions-departments-and-teams)

In den gemeinsam genutzten Portaltabellen stehen das Mandantenregister, Bildgebungsaufträge, einrichtungsübergreifende Studien und verblindete Bewertungen. Jeder Auftrag gehört zu einem Mandanten. Studienzugehörigkeit und zugewiesene Bewertungen regeln den standortübergreifenden Zugriff. Mitglieder können im Katalog recherchieren. Eigentümer des Arbeitsbereichs können Aufträge einreichen, ihren Fortschritt verfolgen und freigegebene Ergebnisse herunterladen. PostgreSQL verwaltet die Warteschlange für Bildgebungsaufträge. Die mandantenfähige Celery-Anwendung steht für separat konfigurierte Aufgaben zur Verfügung. [Portalmodelle](../../website/models.py) · [Auftragsvergabe und Zuständigkeit der Worker](../../website/jobs.py)

<a id="from-an-image-to-a-result"></a>

## Von einem Bild zu einem Ergebnis

1. **Auftrag einreichen.** Bei einem Upload verschlüsselt und signiert das Portal das Bild und jede Maske vor dem Schreiben in RustFS. Jedes Objekt erhält einen eigenen AES-256-GCM-Schlüssel. ML-KEM-768 und HKDF-SHA-384 schützen den Dokumentschlüssel, ML-DSA-65 signiert das Objekt. Bei lokal eingebundenen Studiendaten wählt der Eigentümer den Datensatz des Standorts. Für eine Zählung mit Orthanc schützt das Portal den Abrufdeskriptor. Der berechtigte Worker ruft die DICOM-Instanzen vor Ort ab. [Verschlüsselte Objekte](medical-records.md) · [Orthanc-Anbindung](orthanc.md)
2. **Auftrag übernehmen.** Ein Worker meldet sich am Host seines Mandanten an und übermittelt Knotenkennung und verfügbare Hardware. PostgreSQL sperrt Knoten und passenden Auftrag und reserviert ein Gerät für fünf Minuten. Andere Worker können parallel freie Geräte übernehmen. Alle 30 Sekunden verlängert der Worker die Reservierung. Der Eigentümer sieht Fortschritt, Geräte und Warteschlange im Workshop. Läuft die Reservierung ab, erhält der nächste Versuch einen eigenen Ausgabeschlüssel. Ein übergeordneter Worker darf freigegebene Team-Uploads verarbeiten. Für lokal eingebundene Teamdaten benötigt das Team einen eigenen Worker. [Geräteplanung](federation.md#reserve-a-training-device) · [HTTP-Schnittstellen](exploitation.md#http-contracts)
3. **Bilder verarbeiten.** Bei der binären Segmentierung transformiert Albumentations Bild und Maske gemeinsam. PyTorch trainiert einen SMP-Decoder mit timm-Encoder. Für die Zählung analysiert Ultralytics einzelne Bildkacheln. Der Worker führt überlappende Treffer in den Koordinaten des Ausgangsbilds zusammen. Mit einem geprüften Checkpoint und einem räumlich ausgerichteten Bild-Masken-Paar lassen sich Segmentierungsergebnisse für einen einzelnen Fall vor Ort erklären. [Bildgebungsabläufe](workshop.md) · [Einzelfall lokal erklären](model-validation.md#explain-a-case-locally)
4. **Ergebnisse abrufen.** Nach einer Zählung kann der Eigentümer den geprüften JSON-Bericht abrufen. Nach einem Training wird der erreichte Modellstand als Kandidat für die unabhängige Prüfung festgeschrieben. Forschende können die Entscheidung und den Verlauf der Modellprüfung im selben Arbeitsbereich einsehen. [Modellvalidierung](model-validation.md)

Der Worker erfasst pro Versuch CPU-Nutzung und residenten Speicher des Prozesses, den verfügbaren temporären Speicher und die vom System bereitgestellten E/A-Zähler. Er zählt außerdem die Bytes der HTTP-Nachrichteninhalte, die er für den Auftrag von Gateway und Orthanc empfängt oder als Ergebnis ans Gateway sendet. Der Eigentümer sieht die letzte bestätigte Messung neben dem Fortschrittsbalken. Mit jeder neuen Auftragsreservierung beginnen die Zähler von vorn. [Ressourcen- und Übertragungsmessungen](observabilite.md#worker-resources-and-network-traffic)

Eigentümer finden im Dashboard unter **Aktivitäten im Arbeitsbereich** zu jedem Eintrag Nutzer, Portalaktion, HTTP-Status und Antwortzeit. Ergebnisse der Integritätsprüfung und Speicherung medizinischer Objekte werden in einem gesonderten Zugriffsprotokoll erfasst. [Aufträge und Aktivitäten verfolgen](workshop.md#follow-a-job)

<a id="cross-institution-training-and-release"></a>

## Gemeinsames Training und Modellfreigabe

| Untersuchungsmodus | Woher das nächste Modell kommt |
| --- | --- |
| Individuelle Anpassungen | Jeder eingeladene Standort trainiert seine Version mit demselben freigegebenen Ausgangsmodell. |
| Sequenzielles Training | Der nächste Standort übernimmt den freigegebenen Checkpoint seines Vorgängers. |
| Portalverwaltetes FedAvg | Alle Standorte erhalten dasselbe Ausgangsmodell für die Runde. Der Worker des Organisators aggregiert die freigegebenen Modellaktualisierungen. Anschließend plant das Portal die nächste Runde. |
| Natives Flower-gRPC | Die Koordination erhält verschlüsselte Beiträge, Fallzahlen und den freigegebenen Mittelwert. Drei Klinikprüfer bestätigen die Freigabe. Die ausdrücklich gewählte lokale Demo tauscht lesbare Gewichte aus. |

Trainingsbilder und Annotationen bleiben in den eingebundenen Verzeichnissen der Standorte. Jede der drei Prüfstellen verwendet eigene, separat registrierte Prüfdaten. Vor der Freigabe werden Herkunft der Trainingsdaten, Integrität und Einfluss der Modellaktualisierung, unabhängige Leistung und gegebenenfalls die Rekonstruktion des Aggregats geprüft. Solange die Prüfung aussteht, bleibt die Verteilung gesperrt. Eine Quarantäne blockiert Download und weiteres Training. Der Dienst speichert die Warnung im Volume `quality-audit` und meldet sie an MLflow, sobald das Tracking verfügbar ist. [Studie einrichten und Modelle übertragen](federation.md) · [Vier Freigabekontrollen](model-validation.md#four-release-controls)

<a id="scientific-search-and-evidence"></a>

## Wissenschaftliche Recherche und Nachweise

Für interne Fragen stehen in jedem Mandanten persönliche, gruppenbezogene und arbeitsbereichsweite Wissensbasen zur Verfügung. Antworten dürfen nur Passagen aus der gewählten Basis verwenden, für die die anfragende Person Leserechte hat. PostgreSQL speichert Regeln, Quelltitel, verschlüsselten Text und einen schlüsselbasierten Wortindex. In getrennten Qdrant-Sammlungen liegen schlüsselbasierte Zeichentrigramme und bei aktivierter semantischer Suche BGE-M3-Vektoren in einem Koordinatensystem je Wissensbasis. Beide Sammlungen verwenden undurchsichtige Kennungen und Filter für Mandant und Wissensbasis. Das Portal führt die Trefferlisten zusammen und prüft Leserecht und Integrität der Quelle erneut, bevor es zitiert. Bei einer kombinierten Suche erhält der Katalog Aufgabe, Bildformat, Annotationstyp, Leseperspektive und Sprache. Bei einem beigefügten Datenprofil ersetzt das Portal den gewählten Annotationstyp durch die zur Aufgabe passende, im Profil vorhandene Kategorie oder `none`. Weist das Profil genau ein Bildformat aus, ersetzt dieses auch das gewählte Format. Bei mehreren Formaten bleibt die Auswahl im Formular maßgeblich. Als `data_status` meldet das Portal unter anderem fehlende Annotationen oder unterschiedliche Pixelraster von Maske und Bild. Private Fragen und Texte bleiben außerhalb von Publikationsgraph, externen Agenten, Generatoren, Tracing und verblindeten Bewertungspaketen. [Wissensbasen des Arbeitsbereichs](knowledge.md#workspace-knowledge-bases)

### Routing der Forschungsfragen

Der Empfehlungsdienst wählt anhand der Aufgabenbeschreibung eine Route. KAG prüft verknüpfte Ergebnisse in derselben geprüften Modell-Studien-Karte. CAG wählt zitierbare Passagen aus dem versionierten öffentlichen Methodenleitfaden. Andere Fragen verwenden RAG, das vor der optionalen Generierung den Katalog durchsucht. Das Portal kann die Literaturliste während des Ladens von MedGemma anzeigen. Private Wissensbasen prüfen den aktuellen Mandanten und die Leserechte separat. [Routingbeispiele und Antwortfelder](knowledge.md)

```mermaid
flowchart TD
    Q{"Forschungsfrage"} -->|Verknüpfte Studienergebnisse| KAG[KAG]
    Q -->|Methodenfrage aus dem Leitfaden| CAG[CAG]
    Q -->|Weitere Fragen| RAG[RAG]
    RAG --> B["Öffentlicher Katalog und Literaturliste"]
    CAG -->|Keine verwertbare Auswahl| RAG
    KAG --> B
    B --> A["Antwort mit Quellen"]
    CAG --> A
```

Der Wissensdienst läuft auf Granian und verwendet eine separate PostgreSQL Datenbank. Die Pfeile unten folgen den Beweisen von ihrer Quelle bis zur Antwort. Gepunktete Pfade erfordern einen konfigurierten externen oder privaten Dienst. [Wissensvermittlung](../../compose.knowledge.yaml)

```mermaid
flowchart TB
    accTitle: Quellen einer Modellempfehlung
    accDescr: Der Katalog verbindet Artikel und Fachbegriffe. Zwei Agenten suchen öffentliche Publikationen. Studienkarten und Zitate werden vor der Empfehlung geprüft.
    pg[("PostgreSQL<br/>Artikel, Modelle, Studienkarten und OMOP")]
    qd[("Qdrant<br/>Artikelvektoren")]
    neo[("Neo4j<br/>Publikations- und Begriffsgraph")]
    cat["Lokaler Katalogagent"]
    words["Freigegebene öffentliche Begriffe"]
    ax["arXiv-Agent"]
    pm["PubMed-Agent"]
    ev["Agent für Belegprüfung"]
    gen["Private Rangfolge mit Ollama"]
    profile["Lokale Datenanalyse"]
    watch["Literaturbeobachtung"]
    fetch["PDF-Abruf über Publikations-ID oder DOI"]
    archive[("RustFS · Forschungs-PDFs")]
    index["Textindexierung mit PDFium"]
    docling["Docling · Texterkennung und Tabellen"]
    answer["Modellkandidaten, Zitate und Quellenstatus"]
    pg --> cat
    qd --> cat
    neo --> cat
    profile -->|Format und verfügbare Annotationen| cat
    words --> watch --> fetch --> archive --> index
    index --> pg
    index --> qd
    index -->|ausgewählte Seiten in PostgreSQL| docling
    archive -->|Original-PDF per Prüfsumme geprüft| docling
    docling -->|Seite, Tabelle, Zeile, Spalte und Prüfung| pg
    docling -->|Vektoren erkannter Passagen| qd
    cat --> ev
    words -.-> ax
    words -.-> pm
    ax -.-> ev
    pm -.-> ev
    ev --> answer
    ev -.-> gen
    gen -.->|geprüfte Modell- und Zitat-IDs| answer
```

Der Katalog hält Publikationsmetadaten in PostgreSQL und dichte Artikelvektoren in Qdrant. Bei Bedarf importiert das System ein lizenziertes OMOP-Vokabular aus Athena einschließlich SNOMED CT nach PostgreSQL. Der Graph-Indexer überträgt eine Edition nach Neo4j und veröffentlicht sie nach erfolgreicher Prüfung. Der Katalogagent kombiniert die Treffer aus Wort-, Vektor- und Graphsuche. Die LangChain-Agenten für arXiv und PubMed suchen parallel mit freigegebenen öffentlichen Begriffen. Private Abfragen bleiben lokal. Der Evidenzagent gleicht die Publikationskennungen mit den Katalogzitaten ab und vergleicht gespeicherte Studienkarten mit den freigegebenen Fassungen. Die Ergebnisse neu gefundener Publikationen müssen noch geprüft werden. [Suche, Athena und Wiederherstellung des Graphen](knowledge.md)

Bei einem Ausfall der Vektorsuche kann eine gewöhnliche Suche weiterhin Worttreffer und verfügbare Graphtreffer liefern. Für einen verblindeten Vergleich müssen die angeforderten Suchverfahren verfügbar sein. Zwei Ranglisten werden aus demselben Datenstand festgeschrieben. Drei Kliniken bewerten die anonymisierten Listen, bevor das Portal die Verfahren offenlegt. Optionale Langfuse-Traces erfassen Laufzeiten, Quellenstatus, Anzahlen und öffentliche Kennungen. [Verblindete Bewertungen](knowledge.md#three-hospital-blinded-evaluation) · [Forschungstelemetrie](observabilite.md)

Die Literaturüberwachung übergibt Publikationskennungen über PostgreSQL an den Worker für den PDF-Abruf. Der Indexer liest archivierte PDFs, erfasst Textstellen mit Seitenangabe und veröffentlicht ihre Vektoren. Im Katalog sind die Leseliste und die geprüften Modellnachweise getrennt einsehbar. Das Profiling am Standort liest lokale Bilder und Annotationen. Bei einer Suche übermittelt es ausschließlich strukturierte Studienmerkmale. [PDFs abrufen und indexieren](knowledge.md#watch-retrieve-and-index-research-pdfs) · [Lokales Datenprofil](knowledge.md#profile-the-input-data-on-site)

<a id="operations-and-verification"></a>

## Betrieb und Überprüfung

In der zentralen Compose-Installation wartet die Schemamigration auf die Einrichtung der Datenbankrollen. Das Portal wartet zusätzlich auf die Bereitschaft des PDF-Parsers und des privaten Vektorindex. Das Objekt-Gateway kann nach Abschluss der Migration starten. [Dienstabhängigkeiten in Compose](../../compose.yaml)

Die Hauptdatei für Compose umfasst auch die Wissensdienste. Vor dem Portalstart legt `migrate` die Schemas an. Für die fünf dauerhaft laufenden Wissensdienste gilt `unless-stopped`. Das Profil `vocabulary` führt den einmaligen Athena-Import aus, das Profil `tracking` startet bei Bedarf einen MLflow-Server. Sichern Sie Portaldatenbank, verschlüsselte RustFS-Objekte und Schlüsselregister gemäß der Wiederherstellungsrichtlinie Ihrer Einrichtung. Für die wissenschaftliche Suche sichern Sie PostgreSQL und die passende Qdrant-Sammlung gemeinsam. Die Neo4j-Projektion lässt sich aus veröffentlichtem Katalog und Vokabular wieder aufbauen. [Betriebshandbuch](exploitation.md) · [Wiederherstellung der Wissensdienste](knowledge.md#neo4j-projection-and-recovery)

Die CI prüft die Trennung der Mandanten, Bildverarbeitung, Modellquarantäne und gemeinsames Training mit synthetischen Daten. Sie misst Zeilen- und Zweigabdeckung. Der Bildgebungsworkflow speichert die Benchmarkergebnisse je Commit. Dazu gehören ein gepaarter Versuch zur Datenaugmentation und eine Okklusionskarte für eine einzelne Klassifikationsvorhersage. [Bildgebungsbenchmarks](benchmark.md) · [Prüf- und Bereitstellungsstand](verification.md) · [Vorgaben zur Testabdeckung](../../CONTRIBUTING.md#coverage) · [Sicherheitsprüfung](security-review.md) · [Verantwortlichkeiten in der EU-Forschung](governance.md)

[Verschlüsselte Aggregation und Schlüsselverwaltung durch drei Kliniken](secure-aggregation.md).

[Erster Besuch](first-visit.md) · [Annotation und assistierte Segmentierung](image-annotation.md) · [Installationsmodus wählen](hospital-installation.md) · [Überprüfung und Grenzen](verification.md)
