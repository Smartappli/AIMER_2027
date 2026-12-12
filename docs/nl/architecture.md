<a id="workshop-architecture"></a>

# Architectuur van de workshop

[English](../architecture.md) · [Français](../fr/architecture.md) · **Nederlands** · [Deutsch](../de/architecture.md)

Met AIMER2027 kunnen artsen en onderzoekers beelden analyseren, samen met andere ziekenhuizen een model trainen en het artikel achter een aanbeveling terugvinden. Een beeld dat via het portaal wordt geüpload, gaat naar versleutelde opslag. Een Orthanc-beeld of een beeld voor federatieve training wordt in het eigen ziekenhuis gelezen. De literatuurzoekfunctie doorzoekt de lokale catalogus. Als live zoeken aanstaat, krijgen arXiv en PubMed de ingevulde openbare zoektermen of, bij een leeg veld, automatisch het vooraf ingestelde onderwerp van de gekozen taak. Hiervoor verschijnt geen aparte toestemmingsvraag. De agents sturen een zoekopdracht alleen door als alle woorden op de vaste lijst van toegestane onderzoekstermen staan. [Workshopgids](workshop.md)

<a id="service-map"></a>

## Overzicht van de diensten

Een instelling kan de hele workshop beheren of via HTTPS een rekenknooppunt aansluiten op een bestaand portaal. De browser toont de optionele 3D-presentator. Voor het voorlezen gebruikt de browser een stem die op het apparaat is geïnstalleerd. [Installatie in een ziekenhuis](hospital-installation.md) · [Wetenschappelijke presentatoren](scientific-avatars.md)

In het schema wijst de pijl van de aanvrager naar de aangeroepen component. Alpha, Beta en Gamma hebben elk de getoonde ziekenhuisdiensten. De stippellijnen gelden voor de optionele native installatie met Flower. Voor ontwikkeling brengt Compose deze rollen samen. Bij een ziekenhuisinstallatie beheert de instelling zelf de gekoppelde mappen, toegangsgegevens, netwerkgrenzen en TLS. [Deployment configuratie](../../compose.yaml) · [Installatie en werking](exploitation.md)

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

Het opslagblok toont twee ingangen tot dezelfde versleutelingscode. Het portaal verwerkt browseruploads en -downloads zelf. Workers en de vrijgavedienst gebruiken de afzonderlijke `object-gateway`. Hun ondertekende toegangsbewijs geldt tijdelijk voor één object en één HTTP-methode. PostgreSQL registreert het resultaat van lees- en schrijfbewerkingen op medische objecten. De gateway registreert ook een weigering als de HTTP-methode afwijkt van die in een geldig toegangsbewijs. Bij een ongeldige handtekening antwoordt de gateway met HTTP 403 zonder een `RecordAccess`-vermelding aan te maken. [Opslagadapter en gateway](../../website/medical_storage.py) · [Sleutelbewaring en herstel](medical-records.md)

<a id="how-medical-records-are-encrypted-and-signed"></a>

## Hoe medische dossiers worden versleuteld en ondertekend

Het portaal en de objectgateway verzegelen elk geüpload beeld, masker, telrapport en modelcheckpoint voordat het in RustFS wordt opgeslagen. De opdracht voor lokale datasetarchieven gebruikt hetzelfde formaat. Versie 1 begint met een leesbare header met de sleutelversie en de verpakte documentsleutel. Daarna volgen de versleutelde inhoud, de authenticatietag en de handtekening van de instelling. Object-ID’s zijn zichtbaar in de header. Gebruik daarom ID’s zonder patiëntnamen of andere identificerende gegevens. [Implementatie van de envelop](../../website/envelope.py) · [Opslagadapter](../../website/medical_storage.py)

| Mechanisme | Wat het beschermt in deze implementatie |
| --- | --- |
| AES-256-GCM | Elke inhoud wordt versleuteld met een nieuwe willekeurige documentsleutel van 32 bytes en een nonce van 12 bytes. Het volledige headervoorvoegsel wordt als aanvullende informatie geauthenticeerd. De tag van 16 bytes maakt wijzigingen aan de versleutelde tekst of de bijbehorende header zichtbaar. [NIST SP 800-38D](https://csrc.nist.gov/pubs/sp/800/38/d/final) |
| ML-KEM-768 | De dienst kapselt een nieuw gedeeld geheim in met de geregistreerde publieke sleutel van de instelling. De envelop bevat de versleutelde encapsulatie. Bij het lezen herstelt het KMS van de instelling het gedeelde geheim met de privésleutel. [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) |
| HKDF-SHA-384 en AES-GCM | HKDF leidt uit het gedeelde geheim, een nieuw salt van 48 bytes, een formaatspecifiek label en de canonieke objectattributen een verpakkingssleutel van 32 bytes af. Een tweede AES-GCM-bewerking verpakt daarmee de documentsleutel met een eigen nonce van 12 bytes en authenticeert die attributen. [RFC 5869](https://www.rfc-editor.org/rfc/rfc5869.html) |
| ML-DSA-65 | Een afzonderlijke KMS-sleutel ondertekent het formaatspecifieke label gevolgd door de SHA-384-hash van het headervoorvoegsel, de versleutelde inhoud en de GCM-tag. De handtekening van 3.309 bytes identificeert de instellingsdienst die het dossier verzegelde. Klinische goedkeuring wordt afzonderlijk geregistreerd. [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) |
| Argon2id | Django bewaart voor elk nieuw wachtwoord een hash met salt die veel geheugen vereist om te berekenen. Bij aanmelding berekent Django de hash opnieuw. Na geslaagde authenticatie kan het systeem een ondersteunde oudere hash bijwerken. Documentsleutels worden onafhankelijk van wachtwoorden gegenereerd. [Authenticatie-instellingen](../../AIMER2027/settings.py) |

<a id="follow-one-image-through-the-envelope"></a>

### Wat er met één beeld gebeurt bij versleuteling en ontsleuteling

1. **Sleutels van het ziekenhuis selecteren.** De dienst leest de actieve sleutelversie voor de tenant en haalt de publieke sleutels op bij AWS KMS. Hij controleert de onveranderlijke ARN, het algoritme en de SHA-256-vingerafdruk van elke sleutel aan de hand van het afzonderlijk aangelegde register. Zo komen ontvanger en ondertekenaar overeen met de door het ziekenhuis goedgekeurde sleutels. [Sleutelinschrijving en openbare operaties](../../website/record_keys.py)
2. **De documentsleutel beschermen.** De dienst genereert een willekeurige documentsleutel van 256 bits. ML-KEM levert een gedeeld geheim en een versleutelde encapsulatie van 1.088 bytes. HKDF leidt uit het geheim, het salt en de objectcontext de verpakkingssleutel af. AES-GCM verpakt daarmee de documentsleutel. De header bevat de encapsulatie, het salt, de nonces en de verpakte sleutel. De privésleutels blijven in KMS. [Afdichting en sleutelafleiding](../../website/envelope.py)
3. **Versleutelen en ondertekenen.** AES-GCM versleutelt het beeld in blokken. De formaatmarkering, de headerlengte en de volledige header worden mee geauthenticeerd. Zo ligt vast bij welke tenant, taak, invoer- of uitvoerrol en object-ID het beeld hoort. De dienst berekent met SHA-384 een hash van het headervoorvoegsel, het versleutelde beeld en de tag. De ondertekeningssleutel van het ziekenhuis ondertekent het domeinlabel en de hash. Pas na geslaagde ondertekening gaat de envelop naar RustFS. [Code voor het verzegelen van een object](../../website/envelope.py) · [Opslagadapter](../../website/medical_storage.py)
4. **Controleren voordat het beeld wordt vrijgegeven.** De aanvrager geeft de verwachte object-ID op. De dienst controleert de header en sleutelversie, vraagt KMS om decapsulatie, leidt opnieuw de verpakkingssleutel af en authenticeert de verpakte documentsleutel. Hij ontsleutelt het beeld in een afgeschermd tijdelijk bestand, controleert de GCM-tag en verifieert de handtekening met de geregistreerde publieke ondertekeningssleutel. Daarna krijgt de aanvrager leestoegang. Een gewijzigd beeld, een andere tenant of een vervangen publieke sleutel leidt tot weigering. De opslagadapter registreert de uitkomst. [Lezer en toegangsjournaal](../../website/medical_storage.py) · [Tests voor stampers en kruistenders](../../website/test_medical_storage.py)

De gateway controleert ook het tijdelijke toegangsbewijs voor het object en de HTTP-methode van de aanvrager. Die controle staat los van de verificatie van de opgeslagen envelop. Tijdens de verwerking zijn de inhoud en de werksleutels tijdelijk in leesbare vorm beschikbaar. Beveilig daarom bij een productie-installatie ook uploadbuffers, tijdelijke volumes en netwerktransport. [Gateway configuratie en implementatie](medical-records.md#trust-and-access)

**Sleutelrotatie en herstel.** Nieuwe dossiers gebruiken de actieve sleutelversie. Met een buiten gebruik gestelde versie kunnen bestaande dossiers worden geopend om ze opnieuw te verzegelen. Een ingetrokken versie wordt ook voor oude back-ups geweigerd. AWS KMS voert private decapsulatie en ondertekening uit. Het portaal gebruikt de publieke sleutels uit `cryptography` voor ML-KEM-encapsulatie en ML-DSA-handtekeningcontrole. De instelling beheert KMS-rechten, back-ups en bewaartermijnen. Voor herstel hebt u het bijbehorende register en de juiste private sleutelversie nodig. Beveilig ook PostgreSQL-metadata, transport, back-ups en werkvolumes. Integratietests met een test-KMS toetsen onder meer ontsleuteling, manipulatie, verwisseling van tenants, sleutelrotatie, intrekking en herstel. [Terughalen runbook](medical-records.md) · [Integratietests](../../website/test_medical_storage.py)

<a id="tenants-and-authority"></a>

## Werkruimten en toegangsrechten

Het publieke domein geeft toegang tot het centrale beheer. Elk ziekenhuis, onderzoekscentrum en elke universiteit heeft een eigen subdomein en PostgreSQL-schema. Een afdeling, laboratorium of faculteit kan een onderliggende werkruimte hebben met eigen leden en een eigenaar. Zo kan dezelfde persoon op `radiology.alpha.localhost` andere rechten hebben dan op `alpha.localhost`. `django-tenants` kiest het schema op basis van de hostnaam. `django-tenant-users` deelt de accountidentiteit en bepaalt de rechten binnen de gekozen werkruimte. De sessies zijn per tenant gescheiden. [Django configuratie](../../AIMER2027/settings.py) · [Instellingen, afdelingen en teams](workshop.md#institutions-departments-and-teams)

De gedeelde portaaltabellen bevatten het tenantregister, de beeldvormingstaken, de studies tussen instellingen en de stembiljetten voor geblindeerde beoordelingen. Elke taak hoort bij één tenant. Deelname aan een studie en toegewezen stembiljetten bepalen de toegang over instellingsgrenzen heen. Leden kunnen de catalogus doorzoeken. De eigenaar kan taken indienen, de voortgang volgen en toegestane resultaten downloaden. De wachtrij staat in PostgreSQL. Voor afzonderlijk geconfigureerde taken is de tenantbewuste Celery-toepassing beschikbaar. [Portaalmodellen](../../website/models.py) · [Taakleases en bevoegdheden van workers](../../website/jobs.py)

<a id="from-an-image-to-a-result"></a>

## Van een afbeelding naar een resultaat

1. **Indienen.** Bij een upload verzegelt het portaal het beeld en het eventuele masker voordat het ze naar RustFS schrijft. Elk object krijgt een eigen AES-256-GCM-sleutel. ML-KEM-768 en HKDF-SHA-384 beschermen deze documentsleutel. ML-DSA-65 ondertekent de envelop. Bij training op een aangekoppelde map kiest de eigenaar de lokale dataset. Voor tellingen met Orthanc verzegelt het portaal de ophaalinstructies en haalt de bevoegde worker de DICOM-instanties bij het ziekenhuis op. [Versleutelde records](medical-records.md) · [Orthanc-connector](orthanc.md)
2. **Toewijzen.** De worker meldt zich aan bij zijn tenant en geeft het knooppunt en de zichtbare hardware door. PostgreSQL vergrendelt het knooppunt en een geschikte taak en wijst een apparaat en een lease van vijf minuten toe. Andere workers kunnen tegelijkertijd andere apparaten claimen. De worker verlengt de lease elke dertig seconden. De eigenaar ziet de voortgang, apparaten en wachtrij in de werkplaats. Na het verlopen van de lease kan een nieuwe poging beginnen met een eigen uitvoersleutel. De worker van een moederinstelling kan geschikte teamuploads verwerken. Een team met een aangekoppelde dataset heeft een eigen worker nodig. [Apparaatplanning](federation.md#reserve-a-training-device) · [HTTP-contracten](exploitation.md#http-contracts)
3. **Verwerken.** Voor binaire segmentatie transformeert Albumentations beeld en masker samen. PyTorch traint een SMP-decoder met een timm-encoder. Bij tellingen verwerkt Ultralytics beeldtegels en voegt de worker overlappende detecties samen in het coördinatenstelsel van het oorspronkelijke beeldvlak. Met een beoordeeld checkpoint en een uitgelijnd beeld en masker kunt u de segmentatie van een casus lokaal verklaren. [Beeldvorming van workflows](workshop.md) · [Lokale verklaringen](model-validation.md#explain-a-case-locally)
4. **Resultaat ophalen.** Na een teltaak kan de eigenaar het geverifieerde JSON-rapport openen. Bij training wordt het kandidaatmodel vastgezet voor onafhankelijke beoordeling. De gebruiker kan in dezelfde werkruimte de beslissing en de validatiegeschiedenis van het model bekijken. [Modelvalidering](model-validation.md)

Per poging meet de worker CPU-gebruik van het proces, resident geheugen, capaciteit van het tijdelijke bestandssysteem en de beschikbare I/O-tellers. Hij telt ook de ontvangen HTTP-inhoud voor deze taak van de objectgateway en Orthanc, en de verstuurde resultaatbytes naar de gateway. De eigenaar ziet de laatste geaccepteerde meting naast de voortgangsbalk. Bij een nieuwe lease beginnen de tellers opnieuw. [Metingen van hulpbronnen en de reikwijdte ervan](observabilite.md#worker-resources-and-network-traffic)

De eigenaar kan op het dashboard **Activiteit in de werkruimte** openen. Elke vermelding toont de gebruiker, de uitgevoerde portaalactie, de HTTP-status en de responstijd. Het afzonderlijke toegangslogboek voor medische objecten registreert de uitkomst van verificatie en opslag. [Werkbladgids](workshop.md#follow-a-job)

<a id="cross-institution-training-and-release"></a>

## Samen trainen en een model vrijgeven

| Studiemodus | Waar het volgende model vandaan komt |
| --- | --- |
| Individuele aanpassing | Elke uitgenodigde instelling traint een eigen versie vanuit hetzelfde goedgekeurde startmodel. |
| Opeenvolgende training | De volgende instelling ontvangt het vrijgegeven checkpoint van de vorige instelling. |
| FedAvg via het portaal | De instellingen starten de ronde met hetzelfde model. De worker van de organisator middelt de goedgekeurde updates. Het portaal plant de volgende ronde. |
| Native Flower via gRPC | In een versleutelde studie ontvangt de coördinator de versleutelde bijdragen, publieke aantallen en het goedgekeurde gezamenlijke model. Drie bevoegde ziekenhuisbeoordelaars verifiëren en ondertekenen de vrijgave. In de expliciet ingeschakelde lokale demo zijn de updates leesbaar. |

Trainingsbeelden en annotaties blijven in de gekoppelde mappen van elke instelling. De drie beoordelaars gebruiken elk een afzonderlijk geregistreerde evaluatieset. Vóór vrijgave toetsen ze de herkomst van de training, de integriteit en invloed van de update, de onafhankelijke prestaties en waar nodig de reconstructie van het gemiddelde model. Zonder afgeronde beoordeling wordt het model niet verspreid. Quarantaine blokkeert downloaden en verder trainen. De dienst bewaart de waarschuwing op het volume `quality-audit` en stuurt deze naar MLflow zodra tracking beschikbaar is. [Studieopzet en vervoer](federation.md) · [Vier bedieningselementen voor de vrijgave](model-validation.md#four-release-controls)

<a id="scientific-search-and-evidence"></a>

## Wetenschappelijk onderzoek en bewijs

Elke tenant kan naast de publieke catalogus persoonlijke, groeps- en tenantbrede kennisbanken gebruiken. Bij een privévraag doorzoekt het portaal alleen passages waarvoor de gebruiker in de gekozen kennisbank leesrecht heeft. PostgreSQL bewaart toegangsregels, brontitels, versleutelde tekst en een met een sleutel opgebouwde woordindex. Afzonderlijke Qdrant-collecties bevatten tekentrigrammen met sleutel en optioneel BGE-M3-embeddings in een eigen coördinatenstelsel per kennisbank. Beide gebruiken ondoorzichtige ID’s en filters voor tenant en kennisbank. Het portaal combineert de rangschikkingen, controleert de toegang opnieuw en verifieert de bronenvelop voordat het citeert. Bij een gecombineerde zoekopdracht ontvangt de publieke catalogus de gekozen taak, het beeldformaat, het type annotatie, het leesperspectief en de taal. Bij een meegestuurd gegevensprofiel vervangt het portaal het gekozen annotatietype door het voor de taak verwachte type als dat in het profiel voorkomt, anders door `none`. Bevat het profiel precies één beeldformaat, dan vervangt dat ook het gekozen formaat. De extra profielstatus `data_status` kan bijvoorbeeld aangeven dat annotaties ontbreken of dat de rasters van beeld en masker niet overeenkomen. Privétekst en privévragen blijven buiten de publicatiegraaf, externe agents, generatoren, traces en geblindeerde onderzoekspakketten. [Werkruimte-kennisbasis](knowledge.md#workspace-knowledge-bases)

### Routering van onderzoeksvragen

De aanbevelingsdienst kiest een route op basis van de taakbeschrijving. KAG controleert gekoppelde bevindingen in één beoordeelde model-studiekaart. CAG selecteert citeerbare passages uit de geversioneerde openbare methodengids. Andere vragen gebruiken RAG, dat de catalogus doorzoekt vóór de optionele generatie. Het portaal kan de literatuurlijst tonen terwijl MedGemma laadt. Privékennisbanken toetsen afzonderlijk de huidige tenant en de rechten van de lezer. [Routeringsvoorbeelden en antwoordvelden](knowledge.md)

```mermaid
flowchart TD
    Q{"Onderzoeksvraag"} -->|Gekoppelde studiebevindingen| KAG[KAG]
    Q -->|Methodenvraag uit de gids| CAG[CAG]
    Q -->|Overige vragen| RAG[RAG]
    RAG --> B["Openbare catalogus en literatuurlijst"]
    CAG -->|Geen bruikbare selectie| RAG
    KAG --> B
    B --> A["Antwoord met bronnen"]
    CAG --> A
```

De kennisdienst draait op Granian en gebruikt een afzonderlijke PostgreSQL-database. De pijlen volgen de bronnen tot in het antwoord. Voor de gestippelde routes moet de bijbehorende externe of lokale privédienst zijn ingesteld. [Compose-configuratie van de kennisdienst](../../compose.knowledge.yaml)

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

De catalogus bouwt publicatiemetadata op in PostgreSQL en publiceert artikelvectoren in Qdrant. De Athena-importeur laadt op verzoek een gelicentieerde OMOP-terminologie met onder meer SNOMED CT in PostgreSQL. De graafindexeerder projecteert een editie in Neo4j en publiceert die na validatie. De catalogusagent combineert de lexicale zoekresultaten, vectorresultaten en resultaten uit de graaf. De arXiv- en PubMed-agents van LangChain zoeken gelijktijdig met goedgekeurde publieke termen. Privévragen blijven lokaal. De agent controleert opgeslagen studiekaarten aan de hand van de goedgekeurde versie. Hij koppelt een nieuw gevonden publicatie via haar canonieke ID en de literatuurdienst aan een bestaand citaat. Zo’n overeenkomst zegt niets over de bevindingen van het nieuwe artikel. [Zoeken, Athena en herstel van de graaf](knowledge.md)

Bij uitval van vectorzoeken toont een gewone zoekopdracht nog lexicale resultaten en beschikbare resultaten uit de graaf. Een geblindeerde vergelijking vereist alle gevraagde zoekmethoden en legt twee rangschikkingen uit dezelfde momentopname vast. Drie ziekenhuizen beoordelen de afgeschermde lijsten voordat het portaal de methoden bekendmaakt. Optionele Langfuse-traces registreren tijden, bronstatussen, aantallen en openbare ID’s. [Blinde evaluaties](knowledge.md#three-hospital-blinded-evaluation) · [Onderzoekstelemetrie](observabilite.md)

De achtergrondmonitor geeft publicatie-ID’s via PostgreSQL door aan de worker die PDF’s ophaalt. De indexeerder leest de gearchiveerde PDF’s, slaat passages met hun paginanummer op en publiceert de bijbehorende vectoren. De catalogus toont deze leeslijst apart van beoordeelde modelonderbouwing. De lokale profiler leest de beelden en annotaties van de instelling. Bij een zoekopdracht levert hij alleen gestructureerde studiekenmerken aan. [PDF-verwerving en -indexering](knowledge.md#watch-retrieve-and-index-research-pdfs) · [Invoerprofilering](knowledge.md#profile-the-input-data-on-site)

<a id="operations-and-verification"></a>

## Beheer en verificatie

In de centrale Compose-installatie wacht de schemamigratie tot de databankrollen zijn aangemaakt. Het portaal wacht ook tot de PDF-parser en de private vectorindex gereed zijn. De objectgateway kan starten zodra de migratie is voltooid. [Serviceafhankelijkheden in Compose](../../compose.yaml)

Het hoofdbestand van Compose bevat ook de kennisdiensten. De taak `migrate` bereidt de schema’s voor voordat het portaal start. De vijf doorlopende kennisdiensten gebruiken `unless-stopped`. Het profiel `vocabulary` voert een eenmalige Athena-import uit. `tracking` start een optionele MLflow-server. Maak volgens het instellingsbeleid back-ups van de portaaldatabase, de versleutelde RustFS-objecten en het sleutelregister. Bewaar voor wetenschappelijke zoekopdrachten de PostgreSQL-database en de bijbehorende Qdrant-collectie samen. De Neo4j-projectie kan worden herbouwd uit de gepubliceerde catalogus en terminologie. [Operationeel runbook](exploitation.md) · [Knowledge recovery](knowledge.md#neo4j-projection-and-recovery)

CI test met synthetische gegevens de isolatie tussen tenants, beeldverwerking, modelquarantaine en training tussen ziekenhuizen. De dekkingsmeting telt regels en vertakkingen. De beeldvormingsworkflow bewaart de benchmarkresultaten per commit, inclusief een gepaarde augmentatieproef en een occlusiekaart die een classificatie voor één casus toelicht. [Imaging benchmarks](benchmark.md) · [Verificatie- en stationeringsstatus](verification.md) · [Dekpoorten](../../CONTRIBUTING.md#coverage) · [Veiligheidsevaluatie](security-review.md) · [EU-onderzoeksgovernance](governance.md)

[Versleutelde aggregatie en sleutelbeheer door drie ziekenhuizen](secure-aggregation.md).

[Eerste bezoek](first-visit.md) · [Annotatie en geassisteerde segmentatie](image-annotation.md) · [Installatiemodus kiezen](hospital-installation.md) · [Verificatie en beperkingen](verification.md)
