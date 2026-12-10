<a id="workshop-architecture"></a>

# Architectuur van de workshop

[English](../architecture.md) · [Français](../fr/architecture.md) · **Nederlands** · [Deutsch](../de/architecture.md)

Met AIMER2027 kunnen artsen en onderzoekers beelden analyseren, samen met andere ziekenhuizen een model trainen en het artikel achter een aanbeveling terugvinden. Een beeld dat via het portaal wordt geüpload, gaat naar versleutelde opslag. Een Orthanc-beeld of een beeld voor federatieve training wordt in het eigen ziekenhuis gelezen. De literatuurzoekfunctie gebruikt de catalogus en de zoektermen die de gebruiker voor externe bronnen heeft goedgekeurd. [Workshopgids](workshop.md)

<a id="service-map"></a>

## Dienstkaart

Een instelling kan de hele workshop beheren of via HTTPS een rekenknooppunt aansluiten op een bestaand portaal. De browser toont de optionele 3D-presentator. Voor het voorlezen gebruikt de browser een stem die op het apparaat is geïnstalleerd. [Installatie in een ziekenhuis](hospital-installation.md) · [Wetenschappelijke presentatoren](scientific-avatars.md)

Het diagram geeft aan welke component een verzoek inleidt. De ziekenhuisgroep wordt herhaald voor Alpha, Beta en Gamma. Gestippelde lijnen tonen de optionele inheemse Flower inzet. Samenstellen leidt deze rollen samen voor ontwikkeling. Een institutionele inzet levert zijn eigen site mounts, referenties, netwerkgrenzen en TLS. [Deployment configuratie](../../compose.yaml) · [Installatie en werking](exploitation.md)

```mermaid
flowchart LR
    accTitle: Diensten en gegevensstromen per instelling
    accDescr: Het portaal verbindt eigenaars en workers. De gateway draagt objecten over. Onafhankelijke ziekenhuisbeoordelaars toetsen de modellen. De catalogus ontvangt de zoekkenmerken.
    users["Onderzoekers en eigenaars"]
    subgraph shared["Gedeelde diensten"]
        portal["Django-portaal op Granian ASGI"]
        pg[("PostgreSQL 19<br/>accounts, taken en studies")]
        records["Medische opslag<br/>en objectgateway"]
        rust[("RustFS<br/>versleutelde objecten")]
        release["Dienst voor modelvrijgave"]
        search["Wetenschappelijke zoekdienst"]
    end
    subgraph site["Elk deelnemend ziekenhuis"]
        worker["Beeldverwerkingsworker"]
        data["Lokale gegevens of Orthanc PACS"]
        review["Onafhankelijke beoordelaar<br/>en eigen toetsgegevens"]
    end
    kms["KMS van de instelling"]
    flower["Flower gRPC-coördinator"]
    users --> portal
    worker -->|taken en voortgang| portal
    worker -->|lezen| data
    worker -->|ondertekende overdrachten| records
    portal --> pg
    portal -->|uploads en resultaten| records
    records --> rust
    records --> kms
    release -->|beslissingen| portal
    release -->|modelbestand| records
    release -->|beoordeling| review
    worker -.->|ondertekende controlesommen| flower
    review -.->|versleutelde bijdragen en vrijgegeven gemiddelde| flower
    portal -->|onderzoeksvraag| search
```

De opslagruimte vertegenwoordigt twee ingangen van dezelfde encryptiecode. Het portal behandelt browser uploads en downloads in proces. De werknemers en de vrijgiftedienst gebruiken de afzonderlijk bediende `object-gateway` met een ondertekende, aflopende subsidie voor één object en HTTP methode. Het portaal en de gateway records toegang resultaten in PostgreSQL. [Opslagadapter en gateway](../../website/medical_storage.py) · [Sleutelbewaring en herstel](medical-records.md)

<a id="how-medical-records-are-encrypted-and-signed"></a>

## Hoe medische dossiers worden versleuteld en ondertekend

De poort en object gateway verzegelen elke geüploade afbeelding, masker, telrapport en modelcontrolepunt voordat het binnenkomt RustFS. Het lokale dataset archief commando gebruikt hetzelfde formaat voor site export. Versie 1 slaat een leesbare header op met de sleutelversie en verpakte documentsleutel, gevolgd door de gecodeerde payload, het authenticatie-tag en een institutionele handtekening. Object-identificaties horen in de header, dus moeten ze patiëntennamen en andere identificatiegegevens uitsluiten. [Uitvoering van de envelop](../../website/envelope.py) · [Opslagadapter](../../website/medical_storage.py)

| Mechanisme | Wat het beschermt in deze implementatie |
| --- | --- |
| AES-256-GCM | Een nieuwe willekeurige 32-byte documentsleutel en 12-byte nonce coderen elke lading. De volledige header prefix wordt geauthentiseerd als aanvullende gegevens. De 16-byte tag detecteert wijzigingen in de codetekst of gebonden header. [NIST SP 800-38D](https://csrc.nist.gov/pubs/sp/800/38/d/final) |
| ML-KEM-768 | De schrijver omhult een nieuw gedeeld geheim voor de instelling ingeschreven publieke sleutel. De envelop bewaart de inkapseling code. Bij lezen gebruikt de institutionele KMS haar private sleutel om het gedeelde geheim terug te krijgen. [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) |
| HKDF-SHA-384 en AES-GCM sleutelverpakking | HKDF ontleent een 32-byte wikkelsleutel aan het gedeelde geheim, een vers 48-byte zout, een formaatspecifiek etiket en de canonieke objectattributen. Een tweede AES-GCM bewerking wrapt de documentsleutel met zijn eigen 12-byte nonce en authenticeert deze eigenschappen. [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869.html) |
| ML-DSA-65 | Een aparte KMS ondertekeningssleutel tekent een formaatspecifiek etiket gevolgd door het SHA-384 overzicht van de voorvoegsel, codetekst en GCM tag. De 3,309-byte handtekening bevestigt de institutionele afdichtingsdienst. Klinische goedkeuring wordt afzonderlijk geregistreerd. [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) |
| Argon2id | Django slaat een gezouten, geheugenharde hash op voor elk nieuw wachtwoord. Bij aanmelden hercompileert het de hash om het wachtwoord te verifiëren, en kan een ondersteunde oudere hash na succesvolle authenticatie upgraden. De sleutels van medische documenten worden gegenereerd onafhankelijk van wachtwoorden. [Authenticatieconfiguratie](../../AIMER2027/settings.py) |

<a id="follow-one-image-through-the-envelope"></a>

### Volg één afbeelding door de envelop

1. **Selecteer de sleutels van het ziekenhuis.** De schrijver leest de actieve sleutel versie voor de huurder. Het verkrijgt de publieke sleutels van AWS KMS en controleert elke sleutel die onveranderlijk is ARN, algoritme en SHA-256 vingerafdruk op het afzonderlijk ingeschreven register. Dit bindt de ontvanger en ondertekenaar aan sleutels die het ziekenhuis heeft goedgekeurd. [Sleutelinschrijving en openbare operaties](../../website/record_keys.py)
2. **Bescherm de documentsleutel.** De schrijver genereert een willekeurige 256-bit documentsleutel. ML-KEM inkapseling levert een gedeeld geheim en een 1,088-byte inkapseling codetekst. HKDF haalt de wikkelsleutel uit het geheim, zout en object context. De schrijver wraps de documentsleutel met AES-GCM. De header slaat de inkapseling, zout, nonces en verpakte sleutel op. De KMS privésleutels blijven in KMS [Afdichting en sleutelafleiding](../../website/envelope.py)
3. **Versleutel en teken.** AES-GCM versleutelt de afbeelding in brokken. De aanvullende geauthentiseerde gegevens omvatten de format marker, header lengte en complete header. Het toepassingsgebied bindt de huurder ID, functie ID, input/output rol en objectidentificatie. De schrijver hashes de header voorvoegsel, versleutelde afbeelding en tag met SHA-384, dan heeft het hospitaal een sleutel ondertekenen van het domein label en verteren. RustFS ontvangt de verzegelde enveloppe pas nadat het tekenen ervan geslaagd is. [Envelopschrijver](../../website/envelope.py) · [Opslagadapter](../../website/medical_storage.py)
4. **Verifiëren voordat u de afbeelding vrijgeeft.** Een lezer levert de verwachte objectidentiteit. De dienst valideert de header en sleutelversie, vraagt KMS om te ontkapselen, reproduceert de inpaksleutel en authenticeert de verpakte documentsleutel. Het decodeert in een privé tijdelijk bestand, controleert de GCM tag, controleert vervolgens de institutionele handtekening met de ingeschreven publieke ondertekeningssleutel. Alleen dan kan de beller het bestand lezen. Een veranderd beeld, een andere huurder of een vervangen publieke sleutel faalt verificatie. De opslagadapter registreert het resultaat. [Lezer en toegangsjournaal](../../website/medical_storage.py) · [Tests voor stampers en kruistenders](../../website/test_medical_storage.py)

De gateway controleert ook een aflopende subsidie die aan de beller object en HTTP methode. Deze toegangscontrole is gescheiden van het verifiëren van de opgeslagen envelop. De dienst houdt tijdelijk plaintext en werkende sleutels tijdens de verwerking. De productie moet daarom worden ingezet voor beschermde uploadmodules, tijdelijke volumes en vervoer. [Gateway configuratie en implementatie](medical-records.md#trust-and-access)

**Rotatie en herstel.** Nieuwe schrijfsels gebruiken de actieve sleutelversie. Een gepensioneerde versie kan bestaande records openen terwijl ze opnieuw worden afgesloten onder de nieuwe versie. Een ingetrokken versie wordt geweigerd, ook voor oude back-ups. De AWS KMS adapter voert privé onthoofding en ondertekening uit. De gepinde liboqs backend behandelt publieke inkapseling en handtekening verificatie. De instelling controleert KMS machtigingen, back-upbewaring en bewaring. Het herstellen van de codetekst vereist het bijbehorende register en toegang tot de vereiste private sleutelversie. PostgreSQL Metadata, vervoer, back-ups en verwerkingsvolumes hebben hun eigen beschermingseisen. Integratietests oefenen ronde reizen, manipulaties, vervanging van huurders, rotatie, intrekking en herstel uit met een test KMS. [Terughalen runbook](medical-records.md) · [Integratietests](../../website/test_medical_storage.py)

<a id="tenants-and-authority"></a>

## Huurders en autoriteit

Het publieke domein dient centraal bestuur. Een ziekenhuis, onderzoekscentrum of universiteit heeft een eigen subdomein en PostgreSQL schema. Een afdeling, laboratorium of faculteit kan een kinderwerkplek hebben met zijn eigen eigenaar en leden. Bijvoorbeeld, `radiology.alpha.localhost` en `alpha.localhost` kunnen dezelfde persoon verschillende machtigingen geven. `django-tenants` selecteert het schema van de gastheer. `django-tenant-users` deelt de identiteit van de rekening en lost rechten op in de geselecteerde werkruimte. Sessies zijn huurderspecifiek. [Django configuratie](../../AIMER2027/settings.py) · [Instellingen, afdelingen en teams](workshop.md#institutions-departments-and-teams)

De gedeelde portaltafels houden de huurder register, beeldvorming banen, cross-institution studies en verblind stembiljetten. Jobs dragen hun eigen huurder. Studie lidmaatschap en stemronde opdrachten regelen toegang tussen sites. Een lid kan de catalogus doorzoeken. De eigenaar van de werkruimte geeft taken door, ziet vooruitgang en downloadt toegestane resultaten. De beeldvormingswachtrij leeft in PostgreSQL. De huurder-bewuste Selderij applicatie is beschikbaar voor afzonderlijk geconfigureerde taken. [Portaalmodellen](../../website/models.py) · [Arbeidsovereenkomsten en toepassingsgebied van de werknemers](../../website/jobs.py)

<a id="from-an-image-to-a-result"></a>

## Van een afbeelding naar een resultaat

1. **Submit.** Voor een upload verzegelt het portal de afbeelding en elk masker voordat u naar RustFS schrijft. Elk object krijgt een AES-256-GCM sleutel. Institutionele ML-KEM-768 sleutels en HKDF-SHA-384 beschermen de documentsleutel, en ML-DSA-65 tekent de enveloppe. Voor een gemounte studie selecteert de eigenaar een site dataset. Voor Orthanc-telling verzegelt het portaal een opzoekingsdescriptor en haalt de erkende werknemer de DICOM gevallen op zijn locatie. [Versleutelde records](medical-records.md) · [Orthanc-connector](orthanc.md)
2. **Claim.** Een werknemer authenticeert op de huurder gastheer en rapporteert zijn node en zichtbare hardware. PostgreSQL vergrendelt het knooppunt en een in aanmerking komende baan, wijst dan één apparaat en een vijf minuten huurovereenkomst toe. Andere werknemers kunnen tegelijkertijd aanspraak maken op onafhankelijke hulpmiddelen. De werknemer vernieuwt zijn huurcontract om de 30 seconden. De eigenaar ziet vooruitgang, hardware beschikbaarheid en de wachtrij in de workshop. Een verlopen lease maakt een nieuwe poging met zijn eigen output sleutel mogelijk. Een ouder werknemer kan in aanmerking komende team uploads verwerken. Een montageteamgegevensset vereist de eigen werknemer van het team. [Apparaatplanning](federation.md#reserve-a-training-device) · [HTTP-contracten](exploitation.md#http-contracts)
3. **Compute.** Voor binaire segmentatie, Albumentations transformeert elk beeld en masker samen en PyTorch traint een SMP decoder met een timm encoder. Voor het tellen, Ultralytics verwerkt beeldtegels en de werknemer voegt overlappende detecties samen in bron-vlakcoördinaten. Uitleg over segmentatie op het niveau van de gevallen kan lokaal worden gegenereerd uit een herzien controlepunt en uitgelijnd image/mask paar. [Beeldvorming van workflows](workshop.md) · [Lokale verklaringen](model-validation.md#explain-a-case-locally)
4. **Return.** Een voltooide teltaak stelt zijn geverifieerde JSON rapport bloot aan de eigenaar. Een opleidingstaak bevriest de kandidaat checkpoint voor onafhankelijke beoordeling. Een onderzoeker kan het besluit en de validatiegeschiedenis van het model volgen vanuit dezelfde werkruimte. [Modelvalidering](model-validation.md)

Tijdens elke poging meet de werknemer het proces CPU, het ingezeten geheugen, de capaciteit van het krasbestandssysteem en het beschikbare proces I/O tellers. Het telt ook de HTTP body bytes die het ontvangt voor die taak van de object gateway en Orthanc, en de resultaatbytes die het onderwerpt aan de gateway. De eigenaar ziet de nieuwste geaccepteerde steekproef naast de voortgangsbalk. Elke nieuwe huurovereenkomst start verse tellers. [Metingen van hulpbronnen en de reikwijdte ervan](observabilite.md#worker-resources-and-network-traffic)

De eigenaar kan **Workspace activiteit** openen op het huurderdashboard. Elke vermelding identificeert een gebruiker en een genoemde portaalactie, de HTTP status en reactietijd. Het medisch-object access journal registreert afzonderlijk verificatie en opslagresultaten. [Werkbladgids](workshop.md#follow-a-job)

<a id="cross-institution-training-and-release"></a>

## Cross-institution training en vrijlating

| Studiemodus | Waar het volgende model vandaan komt |
| --- | --- |
| Individuele aanpassingen | Elke uitgenodigde site traint zijn eigen versie uit hetzelfde goedgekeurde zaad. |
| Opeenvolgende opleiding | De volgende site ontvangt de vorige website vrijgegeven checkpoint. |
| Portaalbeheer FedAvg | Sites trainen vanuit hetzelfde ronde zaad. De organisator stelt de goedgekeurde updates samen, en het portaal roostert de volgende ronde. |
| Native Flower gRPC | De coördinator ontvangt versleutelde bijdragen, aantallen en het goedgekeurde gemiddelde. Drie ziekenhuisbeoordelaars geven de vrijgave. De expliciete lokale demo wisselt leesbare gewichten uit. |

Trainingsbeelden en annotaties blijven op hun site mounts voor deze studies. Elk van de drie beoordelaars maakt gebruik van een apart geregistreerde wachtpost. De vrijgave controleert de herkomst van de opleiding, de integriteit en invloed, onafhankelijke prestaties en de totale reconstructie waar van toepassing. Een hangende herziening voorkomt distributie. Quarantaine blokken downloaden en verdere training. De diensttijdschriften de waarschuwing over het `quality-audit` volume voor levering aan MLflow wanneer tracking beschikbaar is. [Studieopzet en vervoer](federation.md) · [Vier bedieningselementen voor de vrijgave](model-validation.md#four-release-controls)

<a id="scientific-search-and-evidence"></a>

## Wetenschappelijk onderzoek en bewijs

Het portaal biedt binnen elke huurder drie extra kennis-base scopes. Een privé-vraag wordt beantwoord uit passages die de beller kan lezen in de geselecteerde persoonlijke, groep of werkruimte basis. PostgreSQL heeft zijn toegangsregels, brontitels, gecodeerde tekst en sleutelwoordindex. Aparte Qdrant-collecties bevatten teken-trigrammen met een sleutel en, als semantisch zoeken is ingeschakeld, BGE-M3-vectoren met coördinaten per kennisbank. Beide gebruiken ondoorzichtige identificatoren en filters per tenant en kennisbank. Het portaal combineert deze ranglijsten, controleert de toegang en controleert de broncodering alvorens een zin te citeren. De openbare catalogus ontvangt alleen de geselecteerde taak, afbeeldingsformaat, annotatietype, leesperspectief en taal tijdens een gecombineerde zoekopdracht. Privétekst en -vragen blijven buiten de publicatiegrafiek, externe agenten, generatoren, opsporings- en blind review pakketten. [Werkruimte-kennisbasis](knowledge.md#workspace-knowledge-bases)

### Routering van onderzoeksvragen

De aanbevelingsdienst kiest een route op basis van de taakbeschrijving. KAG controleert gekoppelde bevindingen in één beoordeelde model-studiekaart. CAG selecteert citeerbare passages uit de geversioneerde openbare methodengids. Andere vragen gebruiken RAG, dat de catalogus doorzoekt vóór de optionele generatie. Het portaal kan de literatuurlijst tonen terwijl MedGemma laadt. Privékennisbanken toetsen afzonderlijk de huidige tenant en de rechten van de lezer. [Routeringsvoorbeelden en antwoordvelden](knowledge.md)

```mermaid
flowchart TD
    Q{"Onderzoeksvraag"} -->|Gekoppelde studiebevindingen| KAG[KAG]
    Q -->|Methodenvraag uit de gids| CAG[CAG]
    Q -->|Overige vragen| RAG[RAG]
    RAG --> B["Openbare catalogus en literatuurlijst"]
    CAG -->|Geen bruikbare selectie| RAG
    KAG --> A["Antwoord met bronnen"]
    CAG --> A
    B --> A
```

De kennisdienst draait op Granian en maakt gebruik van een aparte PostgreSQL database. De pijlen hieronder volgen het bewijs van de bron naar de reactie. Gestippelde paden vereisen een geconfigureerde externe of particuliere dienst. [Kennisverspreiding](../../compose.knowledge.yaml)

```mermaid
flowchart TB
    accTitle: Bronnen van een modeladvies
    accDescr: De catalogus verbindt artikelen en begrippen. Twee agenten zoeken openbare publicaties. Studiekaarten en citaten worden vóór de aanbeveling gecontroleerd.
    pg[("PostgreSQL<br/>publicaties, modellen, studiekaarten en OMOP")]
    qd[("Qdrant<br/>artikelvectoren")]
    neo[("Neo4j<br/>graaf van publicaties en termen")]
    cat["Lokale catalogusagent"]
    words["Toegestane openbare termen"]
    ax["arXiv-agent"]
    pm["PubMed-agent"]
    ev["Agent voor bewijscontrole"]
    gen["Privérangschikking met Ollama"]
    profile["Lokale gegevensanalyse"]
    watch["Literatuurbewaking"]
    fetch["PDF ophalen via publicatie-ID of DOI"]
    archive[("RustFS · onderzoeks-PDF’s")]
    index["Passage-indexering met PDFium"]
    docling["Docling · tekstherkenning en tabellen"]
    answer["Modelkandidaten, citaten en bronstatus"]
    pg --> cat
    qd --> cat
    neo --> cat
    profile -->|formaat en beschikbare annotaties| cat
    words --> watch --> fetch --> archive --> index
    index --> pg
    index --> qd
    index -->|geselecteerde pagina’s in PostgreSQL| docling
    archive -->|originele PDF geverifieerd met controlesom| docling
    docling -->|pagina, tabel, rij, kolom en controle| pg
    docling -->|vectoren uit tekstherkenning| qd
    cat --> ev
    words -.-> ax
    words -.-> pm
    ax -.-> ev
    pm -.-> ev
    ev --> answer
    ev -.-> gen
    gen -.->|gecontroleerde modellen en citaat-ID’s| answer
```

De catalogus bouwt publicatiemetadata in PostgreSQL en publiceert dichte artikelvectoren naar Qdrant. De importeur op aanvraag Athena laadt een in licentie gegeven OMOP woordenschat, inclusief SNOMED CT, in PostgreSQL. De grafiekindexer projecteert een uitgave in Neo4j en publiceert deze pas na validatie. De catalogus agent smelt lexicale, dichte en grafiek rangschikkingen. De LangChain arXiv en PubMed-agenten zoeken gelijktijdig met goedgekeurde openbare termen. Privé vragen blijven lokaal. Het bewijsmiddel controleert de studieclaims tegen geversieerde passages, en een levend papier kan worden gekoppeld aan een citaat door zijn canonieke identificatie. [Terugwinning, Athena en grafiek recovery](knowledge.md)

Een gewone zoektocht kan lexicale en beschikbare grafiek resultaten behouden tijdens een vectoruitval. Een blind panel vereist de gevraagde ophaalmethoden en bevriest twee rankings van één snapshot. Drie ziekenhuizen scoren gemaskerde lijsten voordat het portaal de methoden onthult. Facultatief Langfuse sporen vangen timings, bronstatus, aantallen en openbare identificaties. [Blinde evaluaties](knowledge.md#three-hospital-blinded-evaluation) · [Onderzoek telemetrie](observabilite.md)

De achtergrondhorloge geeft publicatie IDs aan de PDF opzoeker tot en met PostgreSQL. De indexer verbruikt gearchiveerd PDFs, schrijft paginapassages en publiceert hun vectoren. In de catalogus wordt deze leeslijst afzonderlijk weergegeven van het herziene model. De site input profiler leest lokale afbeeldingen en annotaties en levert alleen gestructureerde studiedescriptoren tijdens een gebruikerszoekopdracht. [PDF-verwerving en -indexering](knowledge.md#watch-retrieve-and-index-research-pdfs) · [Invoerprofilering](knowledge.md#profile-the-input-data-on-site)

<a id="operations-and-verification"></a>

## Verrichtingen en verificatie

Het hoofdbestand Compose bevat de kennis stack. De `migrate` klus bereidt schema's voor voordat het portaal begint. De vijf langlopende kennisdiensten maken gebruik `unless-stopped`. Het `vocabulary` profiel draait op de invoer van Athena met één schot, en het `tracking` profiel levert een optionele MLflow server. Een back-up van de portaldatabase, gecodeerd RustFS objecten en sleutelregister onder het institutionele herstelbeleid. Voor wetenschappelijk onderzoek, back-up PostgreSQL en de overeenkomstige Qdrant collectie samen. De Neo4j projectie kan worden herbouwd uit de gepubliceerde catalogus en woordenschat. [Operationeel runbook](exploitation.md) · [Knowledge recovery](knowledge.md#neo4j-projection-and-recovery)

CI controleert de isolatie van huurders, beeldverwerking, modelquarantaine en cross-hospital training op synthetische gegevens. De dekking wordt gemeten voor lijnen en takken. De beeldvormingsworkflow behoudt benchmarkresultaten door commit, waaronder een gekoppeld augmentatieexperiment en een case-level classifier occlusie kaart. [Imaging benchmarks](benchmark.md) · [Verificatie- en stationeringsstatus](verification.md) · [Dekpoorten](../../CONTRIBUTING.md#coverage) · [Veiligheidsevaluatie](security-review.md) · [EU-onderzoeksgovernance](governance.md)

[Versleutelde aggregatie en sleutelbeheer door drie ziekenhuizen](secure-aggregation.md).

[Eerste bezoek](first-visit.md) · [Annotatie en geassisteerde segmentatie](image-annotation.md) · [Installatiemodus kiezen](hospital-installation.md) · [Verificatie en beperkingen](verification.md)
