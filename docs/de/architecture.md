<a id="workshop-architecture"></a>

# Architektur des Workshops

[English](../architecture.md) · [Français](../fr/architecture.md) · [Nederlands](../nl/architecture.md) · **Deutsch**

Mit AIMER2027 können Ärztinnen, Ärzte und Forschende Bilder auswerten, mit anderen Kliniken ein Modell trainieren und die Veröffentlichung hinter einer Empfehlung finden. Ein über das Portal hochgeladenes Bild gelangt in den verschlüsselten Speicher. Orthanc-Bilder und Bilder für das föderierte Training werden in der jeweiligen Klinik gelesen. Die Literatursuche verwendet den Katalog und die für externe Quellen freigegebenen Suchbegriffe. [Workshop-Leitfaden](workshop.md)

<a id="service-map"></a>

## Dienstplan

Eine Einrichtung kann den gesamten Workshop betreiben oder einen Rechenknoten über HTTPS an ein bestehendes Portal anschließen. Der Browser zeigt auf Wunsch eine 3D-Figur an. Zum Vorlesen verwendet er eine lokal installierte Stimme. [Installation in der Klinik](hospital-installation.md) · [Wissenschaftliche Präsentation](scientific-avatars.md)

Das Diagramm zeigt, welche Komponente eine Anforderung initiiert. Die Krankenhausgruppe wird für Alpha, Beta und Gamma wiederholt. Gepunktete Linien zeigen den optionalen nativen Flower Einsatz. Compose führt diese Rollen für die Entwicklung zusammen. Ein institutionelles Deployment bietet seine eigenen Site-Mounts, Anmeldeinformationen, Netzwerkgrenzen und TLS. [Bereitstellungskonfiguration](../../compose.yaml) · [Installation und Arbeiten](exploitation.md)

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

Die Speicherbox stellt zwei Zugangspunkte zu demselben Verschlüsselungscode dar. Das Portal verarbeitet Browser-Uploads und -Downloads im Prozess. Arbeiter und der Freigabedienst verwenden die separat bediente `object-gateway` mit einem unterzeichneten, auslaufenden Zuschuss für ein Objekt und HTTP Methode. Das Portal und das Gateway zeichnen die Zugangsergebnisse in PostgreSQL auf [Speicheradapter und Gateway](../../website/medical_storage.py) · [Schlüsselverwahrung und -einziehung](medical-records.md)

<a id="how-medical-records-are-encrypted-and-signed"></a>

## Wie medizinische Aufzeichnungen verschlüsselt und signiert werden

Das Portal und das Objekt-Gateway versiegeln jedes hochgeladene Bild, jede Maske, jeden Zählbericht und jeden Modellkontrollpunkt, bevor es eintritt RustFS. Der Befehl zum Archivieren des lokalen Datensatzes verwendet das gleiche Format für Site-Exporte. Version 1 speichert einen lesbaren Header mit der Schlüsselversion und dem verpackten Dokumentschlüssel, gefolgt von der verschlüsselten Nutzlast, ihrem Authentifizierungs-Tag und einer institutionellen Signatur. Objektidentifikatoren gehören in die Kopfzeile, daher müssen sie Patientennamen und andere identifizierende Details ausschließen. [Umsetzung des Entwurfs](../../website/envelope.py) · [Speicheradapter](../../website/medical_storage.py)

| Mechanismus | Was es in dieser Implementierung schützt |
| --- | --- |
| AES-256-GCM | Ein neuer zufälliger 32-Byte-Dokumentschlüssel und 12-Byte-Nonce verschlüsselt jede Nutzlast. Das vollständige Header-Präfix wird als zusätzliche Daten authentifiziert. Das 16-Byte-Tag erkennt Änderungen am Geheimtext oder gebundenen Header. [NIST SP 800-38D](https://csrc.nist.gov/pubs/sp/800/38/d/final) |
| ML-KEM-768 | Der Autor kapselt ein neues gemeinsames Geheimnis für den registrierten öffentlichen Schlüssel der Institution ein. Der Umschlag speichert den Verkapselungs-Chiffretext. Beim Lesen verwendet das Institut KMS seinen privaten Schlüssel, um das gemeinsame Geheimnis wiederherzustellen. [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) |
| HKDF-SHA-384 und AES-GCM Schlüsselumhüllung | HKDF leitet einen 32-Byte-Wrapping-Schlüssel aus dem gemeinsamen Geheimnis, einem frischen 48-Byte-Salz, einem formatspezifischen Label und den kanonischen Objektattributen ab. Eine zweite AES-GCM Operation wickelt den Dokumentschlüssel mit einer eigenen 12-Byte Nonce um und authentifiziert diese Attribute. [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869.html) |
| ML-DSA-65 | Ein separater KMS Signierschlüssel signiert ein formatspezifisches Label, gefolgt vom SHA-384 Digest des Header-Präfixes, Chiffretext und GCM Tag. Die 3,309-Byte-Signatur authentifiziert den institutionellen Siegelservice. Die klinische Zulassung wird separat erfasst. [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) |
| Argon2id | Django speichert für jedes neue Passwort einen gesalzenen, speicherharten Hash. Beim Anmelden berechnet es den Hash neu, um das Passwort zu überprüfen, und kann einen unterstützten älteren Hash nach erfolgreicher Authentifizierung aktualisieren. Medizinische Dokumentschlüssel werden unabhängig von Passwörtern generiert. [Authentifizierungskonfiguration](../../AIMER2027/settings.py) |

<a id="follow-one-image-through-the-envelope"></a>

### Folgen Sie einem Bild durch den Umschlag

1. ** Wählen Sie die Schlüssel des Krankenhauses.** Der Autor liest die aktive Schlüsselversion für den Mieter. Es erhält die öffentlichen Schlüssel von AWS KMS und prüft den unveränderlichen ARN, Algorithmus und SHA-256 Fingerabdruck jedes Schlüssels mit dem separat registrierten Register. Dies bindet den Empfänger und Unterzeichner an die Schlüssel, die das Krankenhaus genehmigt hat. [Schlüsseleinschreibung und öffentliche Tätigkeiten](../../website/record_keys.py)
2. ** Schützen Sie den Dokumentschlüssel.** Der Schreiber generiert einen zufälligen 256-Bit-Dokumentschlüssel. ML-KEM encapsulation liefert ein gemeinsames Geheimnis und einen 1,088-Byte encapsulation ciphertext. HKDF leitet den Umhüllungsschlüssel aus dem geheimen, Salz- und Objektkontext ab. Der Schreiber wickelt den Dokumentschlüssel mit AES-GCM um. Der Header speichert die Kapselung, Salz, Nonces und den umwickelten Schlüssel. Die KMS privaten Schlüssel bleiben in KMS. [Versiegelung und Schlüsselableitung](../../website/envelope.py)
3. **Verschlüsseln und Sign.** AES-GCM verschlüsselt das Bild in Brocken. Die zusätzlichen authentifizierten Daten umfassen die Formatmarkierung, die Länge des Headers und den vollständigen Header. Der Scope bindet den Mandanten ID, Job ID, input/output Rolle und Objektidentifikator. Der Autor hasht das Header-Präfix, verschlüsseltes Bild und Tag mit SHA-384, dann hat der Signaturschlüssel des Krankenhauses das Domain-Label und Digest signiert. RustFS erhält den versiegelten Umschlag erst nach erfolgreicher Unterzeichnung [Umschlagschriftsteller](../../website/envelope.py) · [Speicheradapter](../../website/medical_storage.py)
4. ** Überprüfen Sie, bevor Sie das Bild freigeben.** Ein Leser gibt die erwartete Objektidentität an. Der Dienst validiert die Header- und Schlüsselversion, fordert KMS auf zu dekapsulieren, reproduziert den Umschlagschlüssel und authentifiziert den umwickelten Dokumentschlüssel. Es entschlüsselt sich in eine private temporäre Datei, überprüft das GCM-Tag und verifiziert dann die institutionelle Signatur mit dem registrierten öffentlichen Signaturschlüssel. Erst dann kann der Anrufer die Datei lesen. Ein geändertes Bild, ein anderer Mandantenumfang oder ein substituierter öffentlicher Schlüssel scheitern an der Verifizierung. Der Speicheradapter zeichnet das Ergebnis auf. [Reader und Access Journal](../../website/medical_storage.py) · [Manipulations- und Cross-Tenant-Tests](../../website/test_medical_storage.py)

Das Gateway überprüft auch einen auslaufenden Zuschuss, der auf das Objekt und die HTTP Methode des Anrufers angewendet wird. Diese Zugriffsprüfung ist getrennt von der Überprüfung des gespeicherten Umschlags. Der Dienst hält während der Verarbeitung vorübergehend Klartext- und Arbeitsschlüssel bereit. Produktionsimplementierungen benötigen daher geschützte Upload-Spools, temporäre Volumen und Transport. [Gateway-Konfiguration und Bereitstellung](medical-records.md#trust-and-access)

**Rotation und Wiederherstellung.** Neue Schreiber verwenden die aktive Schlüsselversion. Eine ausgeschiedene Version kann bestehende Datensätze öffnen, während sie unter der neuen Version erneut versiegelt werden. Eine widerrufene Version wird abgelehnt, auch für alte Backups. Der AWS KMS Adapter führt die private Dekapsulation und Signierung durch. Das angeheftete Liboqs-Backend übernimmt die öffentliche Verkapselung und Signaturverifizierung. Das Institut kontrolliert KMS Berechtigungen, Sicherungsverwahrung und Aufbewahrung. Die Wiederherstellung von Ciphertext erfordert die passende Registrierung und den Zugriff auf die erforderliche Private-Key-Version. PostgreSQL Metadaten, Transport, Backups und Verarbeitungsvolumen haben ihre eigenen Schutzanforderungen. Integrationstests, Übungsrundenfahrten, Manipulation, Mieteraustausch, Rotation, Widerruf und Wiederherstellung mit einem Test KMS. [Rückgewinnungslaufbuch](medical-records.md) · [Integrationstests](../../website/test_medical_storage.py)

<a id="tenants-and-authority"></a>

## Mieter und Autorität

Die Public Domain dient der zentralen Verwaltung. Ein Krankenhaus, Forschungszentrum oder eine Universität hat ihre eigene Subdomain und PostgreSQL Schema. Eine Abteilung, ein Labor oder eine Fakultät kann einen Kinderarbeitsbereich mit eigenem Eigentümer und Mitgliedern haben. Zum Beispiel können `radiology.alpha.localhost` und `alpha.localhost` derselben Person unterschiedliche Berechtigungen geben. `django-tenants` wählt das Schema vom Host aus. `django-tenant-users` teilt die Kontoidentität und löst Berechtigungen im ausgewählten Arbeitsbereich auf. Sitzungen sind mieterspezifisch. [Django-Konfiguration](../../AIMER2027/settings.py) · [Institutionen, Abteilungen und Teams](workshop.md#institutions-departments-and-teams)

Die gemeinsamen Portaltabellen enthalten das Mieterregister, Imaging-Jobs, institutsübergreifende Studien und verblendete Stimmzettel. Jobs tragen ihren eigenen Mieter. Studienmitgliedschaft und stimmzettelzuweisungen regeln den zugang über websites hinweg. Ein Mitglied kann den Katalog durchsuchen. Der Workspace-Besitzer reicht Jobs ein, sieht den Fortschritt und lädt autorisierte Ergebnisse herunter. Die Warteschlange für die Bildgebung befindet sich in PostgreSQL. Die mieterbewusste Celery-Anwendung ist für separat konfigurierte Aufgaben verfügbar [Portalmodelle](../../website/models.py) · [Leasing von Arbeitsplätzen und Umfang der Arbeitnehmer](../../website/jobs.py)

<a id="from-an-image-to-a-result"></a>

## Von einem Bild zu einem Ergebnis

1. **Senden.** Für einen Upload versiegelt das Portal das Bild und jede Maske, bevor es an RustFS schreibt. Jedes Objekt erhält einen AES-256-GCM Schlüssel. Institutionelle ML-KEM-768 Schlüssel und HKDF-SHA-384 schützen den Dokumentenschlüssel, und ML-DSA-65 signiert den Umschlag. Für eine Mounted Study wählt der Besitzer einen Site-Dataset aus. Für die Orthanc-Zählung versiegelt das Portal einen Retrieval-Deskriptor und der autorisierte Arbeiter holt die DICOM Instanzen an seinem Standort ab. [Verschlüsselte Aufzeichnungen](medical-records.md) · [Orthansverbinder](orthanc.md)
2. **Anspruch.** Ein Worker authentifiziert sich auf seinem Mandanten-Host und meldet seinen Knoten und seine sichtbare Hardware. PostgreSQL sperrt den Knoten und einen förderfähigen Job, weist dann ein Gerät und einen Fünf-Minuten-Leasing zu. Andere Arbeitnehmer können gleichzeitig unabhängige Geräte beanspruchen. Der Arbeiter erneuert seinen Mietvertrag alle 30 Sekunden. Der Besitzer sieht den Fortschritt, die Hardwareverfügbarkeit und die Warteschlange in der Werkstatt. Ein abgelaufener Leasingvertrag ermöglicht einen neuen Versuch mit einem eigenen Ausgabeschlüssel. Ein Elternteil kann berechtigte Team-Uploads verarbeiten. Ein Mounted-Team-Dataset erfordert den eigenen Mitarbeiter des Teams. [Geräteplanung](federation.md#reserve-a-training-device) · [HTTP-Verträge](exploitation.md#http-contracts)
3. **Compute.** Für die binäre Segmentierung transformiert Albumentations jedes Bild und jede Maske zusammen und PyTorch trainiert einen SMP Decoder mit einem timm Encoder. Zum Zählen verarbeitet Ultralytics Bildkacheln, und der Arbeiter fügt überlappende Detektionen in Quellebenenkoordinaten zusammen. Fall-Level-Segmentierungserklärungen können lokal von einem überprüften Checkpoint generiert und ausgerichtet werden image/mask paar. [Imaging-Workflows](workshop.md) · [Lokale Erläuterungen](model-validation.md#explain-a-case-locally)
4. **Return.** Ein abgeschlossener Zählauftrag stellt seinen verifizierten JSON Bericht dem Eigentümer zur Verfügung. Ein Trainingsjob friert den Kandidaten-Checkpoint zur unabhängigen Überprüfung ein. Ein Forschungsbenutzer kann die Entscheidung und den Validierungsverlauf des Modells aus demselben Arbeitsbereich verfolgen. [Modellvalidierung](model-validation.md)

Bei jedem Versuch misst der Worker Prozess CPU, Resident Memory, Scratch-Dateisystemkapazität und verfügbare Prozesszähler I/O. Es zählt auch die HTTP Body Bytes, die es für diesen Job vom Objekt-Gateway und Orthanc erhält, sowie die Ergebnisbytes, die es an das Gateway sendet. Der Besitzer sieht die neueste akzeptierte Probe neben der Fortschrittsleiste. Jeder neue Mietvertrag startet neue Zähler. [Ressourcenmessungen und ihr Anwendungsbereich](observabilite.md#worker-resources-and-network-traffic)

Der Besitzer kann **Workspace-Aktivitäten** auf dem Mieter-Dashboard öffnen. Jeder Eintrag identifiziert einen Benutzer und eine benannte Portalaktion, seinen HTTP Status und seine Reaktionszeit. Das Journal für den Zugang zu medizinischen Objekten zeichnet Verifizierungs- und Speicherergebnisse separat auf. [Arbeitsbereichsführung](workshop.md#follow-a-job)

<a id="cross-institution-training-and-release"></a>

## Institutionsübergreifende Ausbildung und Entlassung

| Untersuchungsmodus | Woher das nächste Modell kommt |
| --- | --- |
| Individuelle Anpassungen | Jede eingeladene Website trainiert ihre eigene Version aus dem gleichen genehmigten Saatgut. |
| Folgeschulung | Die nächste Site erhält den freigegebenen Checkpoint der vorherigen Site. |
| Portalverwaltet FedAvg | Standorte trainieren aus dem gleichen runden Saatgut. Der Mitarbeiter des Organisators aggregiert die genehmigten Updates und das Portal plant die nächste Runde. |
| Natives Flower-gRPC | Die Koordination erhält verschlüsselte Beiträge, Fallzahlen und den freigegebenen Mittelwert. Drei Klinikprüfer bestätigen die Freigabe. Die ausdrücklich gewählte lokale Demo tauscht lesbare Gewichte aus. |

Trainingsbilder und Anmerkungen bleiben für diese Studien auf ihren Seitenhalterungen. Jeder der drei Bewerter verwendet einen separat registrierten Holdout. Die Freigabekontrollen überprüfen die Herkunft des Trainings, aktualisieren Integrität und Einfluss, unabhängige Leistung und gegebenenfalls eine aggregierte Rekonstruktion. Eine ausstehende Überprüfung verhindert die Verteilung. Quarantäne blockiert Download und Weitertraining. Der Dienst protokolliert die Warnung auf dem `quality-audit` Volumen für die Lieferung an MLflow, wenn Tracking verfügbar ist [Studienaufbau und -transporte](federation.md) · [Vier Freigabekontrollen](model-validation.md#four-release-controls)

<a id="scientific-search-and-evidence"></a>

## Wissenschaftliche Recherche und Nachweise

Das Portal bietet drei zusätzliche Knowledge-Base-Bereiche innerhalb jedes Mieters. Eine private frage wird aus passagen beantwortet, die der anrufer in der ausgewählten personal-, gruppen- oder arbeitsplatzbasis lesen kann. PostgreSQL hält seine Zugriffsregeln, Quelltitel, verschlüsselten Text und Keyed Word Index. Getrennte Qdrant-Sammlungen speichern die schlüsselbasierten Zeichentrigramme und bei aktivierter semantischer Suche BGE-M3-Vektoren in wissensbasisspezifischen Koordinaten. Beide verwenden opake Kennungen und Filter für Mandant und Wissensbasis. Das Portal kombiniert diese Rankings, überprüft den Zugriff erneut und überprüft den Quellumschlag, bevor ein Satz zitiert wird. Der öffentliche Katalog erhält nur die ausgewählte Aufgabe, das Bildformat, den Annotationstyp, die Leseperspektive und die Sprache während einer kombinierten Suche. Private Texte und Fragen bleiben außerhalb des Publikationsgraphen, externe Agenten, Generatoren, Tracing und verblendete Review-Pakete. [Arbeitsbereich Wissensdatenbanken](knowledge.md#workspace-knowledge-bases)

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

Der Katalog erstellt Publikationsmetadaten in PostgreSQL und veröffentlicht dichte Artikelvektoren zu Qdrant. Der On-Demand-Importeur von Athena lädt ein lizenziertes OMOP Vokabular, einschließlich SNOMED CT, in PostgreSQL. Der Graph-Indexer projiziert eine Edition in Neo4j und veröffentlicht sie erst nach Validierung. Der Katalogagent verschmilzt lexikalische, dichte und graphische Rankings. Die LangChain arXiv und PubMed Agenten suchen gleichzeitig mit genehmigten öffentlichen Bedingungen. Private Abfragen bleiben lokal. Der Evidenzagent prüft Studienansprüche gegen versionierte Passagen, und ein Live-Papier kann durch seinen kanonischen Identifikator mit einem Zitat verglichen werden. [Retrieval, Athena und Graph Recovery](knowledge.md)

Eine gewöhnliche Suche kann lexikalische und verfügbare Graphenergebnisse während eines Vektorausfalls beibehalten. Ein verblendetes Panel erfordert die angeforderten Abrufmethoden und friert zwei Rankings aus einem Snapshot ein. Drei Krankenhäuser punkten maskierte Listen, bevor das Portal die Methoden enthüllt. Fakultative Langfuse Spuren erfassen Timings, Quellstatus, Zählungen und öffentliche Kennungen [Verblindete Bewertungen](knowledge.md#three-hospital-blinded-evaluation) · [Forschungstelemetrie](observabilite.md)

Die Hintergrunduhr Hands Veröffentlichung IDs an den PDF Retrieval Worker durch PostgreSQL. Der Indexer verbraucht archivierte PDFs, schreibt Seitenpassagen und veröffentlicht deren Vektoren. Der Katalog zeigt diese Leseliste separat von überprüften Modellbeweisen an. Der Site-Input-Profiler liest lokale Bilder und Anmerkungen und liefert nur strukturierte Studiendeskriptoren während einer Benutzersuche. [PDF-Akquise und Indexierung](knowledge.md#watch-retrieve-and-index-research-pdfs) · [Input-Profiling](knowledge.md#profile-the-input-data-on-site)

<a id="operations-and-verification"></a>

## Vorhaben und Überprüfung

Die Haupt-Compose-Datei enthält den Knowledge Stack. Der `migrate` Job bereitet Schemata vor, bevor das Portal startet. Die fünf langjährigen Wissensdienste nutzen `unless-stopped`. Das `vocabulary` Profil führt den One-Shot Athena Import aus und das `tracking` Profil liefert einen optionalen MLflow Server. Sichern Sie die Portaldatenbank, verschlüsselte RustFS Objekte und Schlüsselregistrierung im Rahmen der institutionellen Wiederherstellungsrichtlinie. Für die wissenschaftliche Suche sichern Sie PostgreSQL und die entsprechende Qdrant Sammlung zusammen. Die Neo4j Projektion kann aus dem veröffentlichten Katalog und Vokabular wieder aufgebaut werden [Operationelles Laufbuch](exploitation.md) · [Wissensrückgewinnung](knowledge.md#neo4j-projection-and-recovery)

CI überprüft die Isolation von Mietern, die Bildverarbeitung, die Modell-Quarantäne und das Krankenhausübergreifende Training auf synthetische Daten. Die Abdeckung wird für Linien und Zweige gemessen. Der Bildgebungs-Workflow behält die Benchmark-Ergebnisse durch Commit, einschließlich eines gepaarten Erweiterungsexperiments und einer Fall-Level-Klassifikator-Occlusion-Karte. [Bildgebende Referenzwerte](benchmark.md) · [Überprüfungs- und Bereitstellungsstatus](verification.md) · [Abdeckungstüren](../../CONTRIBUTING.md#coverage) · [Sicherheitsüberprüfung](security-review.md) · [Governance der EU-Forschung](governance.md)

[Verschlüsselte Aggregation und Schlüsselverwaltung durch drei Kliniken](secure-aggregation.md).

[Erster Besuch](first-visit.md) · [Annotation und assistierte Segmentierung](image-annotation.md) · [Installationsmodus wählen](hospital-installation.md) · [Überprüfung und Grenzen](verification.md)
