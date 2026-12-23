<a id="workshop-verification-and-deployment-status"></a>

# Wat is getest en wat moet het ziekenhuis zelf controleren?

[English](../verification.md) · [Français](../fr/verification.md) · **Nederlands** · [Deutsch](../de/verification.md)

De controles van de Europese onderzoekswerkplaats vonden plaats op 8 en 9 december 2026. De benchmarks en proeven met drie ziekenhuizen gebruikten synthetische gegevens. De literatuuraantallen geven de omvang van de toen geïnstalleerde catalogus weer. Op 10 december volgde een afzonderlijke meting in het portaal van North Hospital.

| Onderdeel | Wat is gecontroleerd? |
| --- | --- |
| Instellingen en teams | De beheerder maakt werkruimten aan voor ziekenhuizen, onderzoekscentra en universiteiten. Elke instelling kan teams een eigen subdomein, eigenaar, leden en rechten geven. De Django-tests gebruiken de ziekenhuizen Alpha, Beta en Gamma. Ze controleren uitnodigingen, de toegang tot voortgang, het actielogboek en de toewijzing van taken aan bevoegde rekenmachines. [Gids voor teams](workshop.md) · [Integratietests](../../website/test_teams.py) |
| Software en versies | Het portaal en de beeldvormingsdienst hebben elk een eigen `pyproject.toml` en `uv.lock`. Ook in GitHub Actions draait het portaal op Python 3.15 en de beeldvorming op 3.15.2. De installatie gebruikt Granian ASGI, PostgreSQL 19, RustFS, `django-tenants`, `django-tenant-users` en `tenant-schemas-celery`. [Architectuur](architecture.md) · [Lokale subdomeinen](exploitation.md) |
| Kwaliteitscontroles | Prek controleert de vastgelegde versies en voert Ruff, mypy, djLint en django-upgrade uit. Vóór elke push draaien de Django-tests met coverage.py. Voor een samenvoeging met `main` moeten de prek-controles, de tests voor drie ziekenhuizen en de beeldvormings- en teltests slagen. De ondergrens is 85% voor zowel regels als vertakkingen. Dependabot controleert dagelijks op updates. Alleen toegelaten minor- en patchupdates komen voor automatisch samenvoegen in aanmerking. [Bijdragen](../../CONTRIBUTING.md) · [Planning](../../.github/dependabot.yml) · [AGPL-3.0](../../LICENSE) |
| Beeldvorming en prestaties | De tests gebruiken 2D-beelden en medische doorsneden. SMP segmenteert met een timm-encoder. Albumentations past dezelfde transformatie toe op het beeld en het masker. Ultralytics telt afzonderlijke objecten. Een apart timm-model onderscheidt drie klassen. De benchmark vergelijkt training met en zonder augmentatie op dezelfde testbeelden en rapporteert prestaties per klasse, responstijd, doorvoer en resourcegebruik. [Benchmarks](benchmark.md) · [Orthanc](orthanc.md) |
| Training in meerdere ziekenhuizen | Een instelling kan een gedeeld model lokaal trainen, het resultaat bewaren, doorgeven aan het volgende ziekenhuis of laten middelen met Flower. Drie ziekenhuisprocessen nemen deel aan de gRPC-test. Vóór vrijgave controleert de dienst de herkomst, de invloed van elke bijdrage, de prestaties op onafhankelijke gegevens en de reconstructie van het gezamenlijke model. Verdachte bijdragen gaan in quarantaine. Waarschuwingen worden vastgelegd voor MLflow. [Onderzoeken beheren](federation.md) · [Vrijgave en quarantaine](model-validation.md) |
| Resultaten begrijpen | De workshop biedt oefeningen en hulp in vier talen. Bij segmentatie en classificatie kan het systeem een beeldgebied afdekken om het effect op de uitkomst te meten. Bij tellingen toont het de plaats en de betrouwbaarheid van elke detectie. Voor klinische validatie zijn gegevens nodig van de beoogde patiënten, apparaten en externe ziekenhuizen. [Oefenen en valideren](model-validation.md) |
| Literatuur zoeken | PostgreSQL bewaart catalogusgegevens, geciteerde passages en OMOP-termen. Qdrant zoekt vergelijkbare passages en Neo4j legt verbanden tussen termen en onderzoeken. Een zoekopdracht voor ‘polyp segmentation’ leverde acht catalogusresultaten, vier arXiv-resultaten en vier PubMed-resultaten op. Beide blind vergeleken rangschikkingen bevatten drie kandidaten. Gebruikers kunnen bronnen, agenten en controles bekijken. [Zoeken en beoordelen](knowledge.md) |
| Artikelen en onderbouwing | De geteste catalogus met timm 1.0.32 bevat 3.510 modelvermeldingen en 231 referenties in de bronbestanden. Met het artikel uit de bewijskaarten bevat PostgreSQL 232 publicaties. Elke vermelding heeft een bron. Deze kan ook een modelfamilie, een gewichtsvariant of een evaluatiemethode beschrijven. TinyNeXt verwijst naar de DOI van de uitgever. Het [gecontroleerde register](../../imaging/evidence/study-cards.json) bevat **8** bewijskaarten voor **4** modellen en **5** publicaties. Populatie, annotaties, meetwaarden en externe validatie worden ingevuld als het artikel ze rapporteert. Voor de overige modellen is beoordeling per studie nog nodig. [Referenties bijwerken](knowledge.md#updating-the-timm-bibliography) · [Blinde beoordeling](knowledge.md#three-hospital-blinded-evaluation) |
| Medische terminologie | De gecontroleerde Athena-import bevat 6.475.446 OMOP-concepten en het SNOMED-vocabulaire. Elke instelling beheert haar eigen licenties. De openbare testgegevens zijn synthetisch. [Vocabulaire importeren](knowledge.md) |
| Monitoring en sleutelbeheer | Eigenaren zien het resourcegebruik en de geregistreerde gebruikersacties in hun werkruimte. Geautomatiseerde tests controleren MLflow en Langfuse. Bij de lokale zoekproef waren Langfuse en tekstgeneratie uitgeschakeld. Voor medische dossiers gebruikt het systeem AES-256-GCM, ML-KEM-768, HKDF-SHA-384 en ML-DSA-65. Met een testsleuteldienst worden wijzigingen, werkruimte-isolatie, sleutelrotatie, intrekking en herstel getest. [Monitoring](observabilite.md) · [Versleuteling en ondertekening](architecture.md#how-medical-records-are-encrypted-and-signed) |

De integratietests voor privékennisbanken controleren toegang voor personen en groepen in drie ziekenhuizen. Ze toetsen ook het intrekken van lidmaatschap, de toegangsfilters in PostgreSQL en Qdrant, de juistheid van citaten en het zoekgedrag bij uitval van Qdrant. [Privékennisbanken](knowledge.md#workspace-knowledge-bases)

De [matrix met native platforms](native-platforms.md) vermeldt de controles per architectuur en de omvang van de beeldvormingstests op Intel-macOS. De uitvoering voor de commit van de PR toont de actuele resultaten.

Op 10 december 2026 leverde de vraag over ulcera bij coloscopie bij een koude start op de CPU van North Hospital drie referenties op in 0,91 seconde. De Ollama-runner had 42,90 seconden nodig om op te starten. Het rangschikken duurde 7,8 seconden. Van vraag tot antwoord verstreken 64,97 seconden. Een eerdere volledige uitvoering duurde 170,73 seconden. Beide proeven leverden drie referenties op. Geen van beide vond voldoende onderbouwing om een model voor ulcera aan te bevelen. [Meetresultaten van North Hospital](https://github.com/Smartappli/AIMER_2027/pull/67#issuecomment-7601123387)

<a id="dependency-snapshot"></a>

## Gecontroleerde versies en afhankelijkheden

Prek controleert beide lockbestanden, zoekt naar privésleutels en voert Bandit-beveiligingsscans uit voor het portaal of de beeldvorming wanneer hun Python- of afhankelijkheidsbestanden veranderen. Met `prek run --all-files` worden beide beveiligingsscans uitgevoerd.

Bij de controle van 47 directe afhankelijkheden op 9 december zijn Ultralytics en xmltodict bijgewerkt naar respectievelijk 8.4.231 en 1.1.1. Flower 1.46.0 vereist Starlette lager dan 1.4. Daarom bevat het lockbestand voor beeldvorming versie 1.3.1. De Linux-CI controleert het aggregatieprogramma ook met govulncheck.

De beeldvormingsdienst gebruikt Python 3.15.2. De Compose-configuratie legt PostgreSQL 19, Qdrant 1.20.3 en Neo4j Community 5.26.35 vast. [Compose](../../compose.knowledge.yaml) · [uv.lock](../../imaging/uv.lock)

<a id="what-remains-the-institutions-responsibility"></a>

## Wat moet de instelling nog controleren?

Registreer vóór gebruik met patiëntgegevens eigen productiesleutels en oefen het herstel met de bevoegde medewerkers. Leg de toegang tot logboeken en de bewaartermijnen vast en valideer elk model bij de beoogde patiëntengroep. De bewijskaart vermeldt de bevindingen voor het specifieke model en onderzoek. De drie ziekenhuizen kunnen aanbevelingen blind beoordelen, onafhankelijk van de beslissing over modelvrijgave.

Het governanceregister koppelt FAIR, CRA, DORA, NIS2, de AI Act, de Data Act, de Data Governance Act en de Belgische regels voor gezondheidsgegevens aan beschikbare bewijzen en verantwoordelijken. Elke instelling bepaalt welke regels van toepassing zijn en wie de ingebruikname goedkeurt. [Governanceregister](governance.md) · [Beveiligingsbeoordeling](security-review.md) · [Sleutelherstel](medical-records.md)

[Versleutelde aggregatie en sleutelbeheer door drie ziekenhuizen](secure-aggregation.md).

## Wat de huidige controles aantonen

| Vraag | Bewijs en grenzen |
| --- | --- |
| Kan een beginner annoteren? | Chrome test het voorbeeld, geassisteerde selectie, export en heropenen van maskers, ongedaan maken en telkaders. Een DICOM-test controleert de oriëntatie. Annotaties worden op de werkplek opgeslagen. Gedeelde casustoewijzing, kaders met meerdere klassen en 3D-contouren vallen buiten deze versie. |
| Kunnen drie ziekenhuizen privé trainen? | De Flower-integratietest traint twee rondes met afzonderlijke synthetische beelden, vergelijkt de globale gewichten en controleert drie toestemmingen en een ondertekend vrijgavebewijs. Negatieve tests behandelen ongeldige herkomst, een ontbrekende beoordelaar, hergebruik en een onjuiste som. Beoordelaars zijn vertrouwd. Klinische werkzaamheid en postkwantumcertificering vereisen afzonderlijk bewijs. |
| Wat controleert het installatieprogramma? | Een lokale proef zette een zelfstandig ziekenhuis op en sloot via HTTPS met een private CA een tweede worker aan. Chrome test beide modi en vier talen. De opslagtest gebruikt een testsleuteldienst. Productie-DNS, fysieke acceleratoren en het echte KMS of HSM moeten ter plaatse worden getest. |
| Wat bewijst een literatuuraanbeveling? | Ze verwijst naar publicaties, bekende beperkingen en onafhankelijke evaluaties. Ontbrekende annotaties en externe validatie blijven zichtbaar onbekend. PDF’s komen uit toegestane rechtstreekse bronnen. Een citaat alleen bewijst geen geschiktheid voor een patiënt. |

In de synthetische test met drie ziekenhuizen steeg het aantal gedetecteerde incidenten van 31 naar 36 op 48. V1 en V2 vonden respectievelijk 19 en 24 van de 36 subtiele incidenten en 19 en 20 van de 24 gecoördineerde incidenten. Er waren 10 en 8 valse alarmen in 48 schone rondes. Met nieuwe gesimuleerde waarnemingen veranderden de aantallen respectievelijk van 32 naar 41, van 20 naar 29, van 18 naar 22 en van 5 naar 1. Binnen elke reeks kregen beide profielen dezelfde waarnemingen. Klinische validatie moet nog plaatsvinden. In 20 extra gepaarde simulaties vonden V1, V2 en V3 respectievelijk 591, 719 en 700 van de 960 incidenten. Er waren respectievelijk 142, 118 en 84 valse alarmen in 960 schone rondes. V2 blijft de standaard voor de benchmark. V3 geeft minder valse alarmen en mist meer incidenten. [Gepaarde vergelijking in MLflow en testprocedure](benchmark.md#three-hospital-poisoning-detection)

De transporttest gebruikt een klein netwerk voor twee rondes via TLS. In een afzonderlijke lokale proef trainden drie locaties een volledig SMP U-Net met een timm ResNet-18-encoder op verschillende synthetische beelden. Na begrenzing waren hun gewichten 2, 3 en 5. Alle 14.328.209 waarden van de ontsleutelde gewogen som kwamen exact overeen met de onafhankelijke berekening met vaste komma. Elke versleutelde bijdrage nam 917.504.008 bytes in beslag (ongeveer 917,5 MB). Elke instelling moet de overdrachtstijd en het resourcegebruik op de eigen infrastructuur meten en het model bij de beoogde patiëntengroep valideren.

De tests controleren ook vier fouten die voor de gebruiker onzichtbaar kunnen blijven. Na het verlopen van een reservering komt een trainingstaak weer in de wachtrij. Als de openbare catalogus uitvalt, volgt een HTTP-fout en kan een beschikbare privézoekopdracht haar resultaten blijven tonen. Een vraag over zweren bij colonoscopie levert literatuur op, zonder een poliepmodel als onderbouwde aanbeveling te tonen. Een ongeldige handtekening van een ziekenhuis blokkeert de vrijgave. Bij uitval van MLflow bewaart de beoordelaar de waarschuwing en verstuurt die na herstel.

[Annotation](image-annotation.md) · [BGV / Flower](secure-aggregation.md) · [MLflow](observabilite.md) · [FAIR / CRA / DORA / NIS2 / AI Act](governance.md)
