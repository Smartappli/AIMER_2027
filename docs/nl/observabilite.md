<a id="literature-search-and-experiment-tracking"></a>

# Literatuurzoekopdrachten en experimenten volgen

[English](../observabilite.md) · [Français](../fr/observabilite.md) · **Nederlands** · [Deutsch](../de/observabilite.md)

<a id="corpus-and-retrieval"></a>

## Publicaties en zoekresultaten

De kennisdienst verwerkt de documentatie van timm en SMP en de wetenschappelijke samenvattingen uit `imaging/evidence/`. PostgreSQL bewaart de documenten, Qdrant de bijbehorende vectoren. De tabellen met architecturen en publicaties uit de betreffende timm-versie helpen modelfamilies te identificeren. Per referentie staat vermeld of het gaat om een architectuur, modelfamilie, gewichtsvariant of evaluatiemethode. Eén artikel kan verschillende modellen uit dezelfde familie beschrijven. [timm-documentatie](https://huggingface.co/docs/timm/)

De arXiv-connector van LangChain haalt records op aan de hand van hun identificatiecode. De PubMed-connector haalt via Entrez EFetch de geselecteerde PMID’s op. `imaging/tools/refresh_literature.py` vermeldt welke publicaties zijn toegelaten en onder welke voorwaarden ze kunnen worden hergebruikt. Het corpus bevat onder meer *The Medical Segmentation Decathlon* van Michela Antonelli en collega’s als referentie voor de evaluatie van segmentatie. `articles.json` bevat de bronvermeldingen en licenties. De beschrijvende metadata van arXiv vallen onder CC0. [Artikel en licentie](https://pmc.ncbi.nlm.nih.gov/articles/pmid/35840566/) · [Gebruiksvoorwaarden van de arXiv-API](https://info.arxiv.org/help/api/tou.html)

Werk de catalogus vanuit `imaging/` bij op een systeem met netwerktoegang.

```sh
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

De lokale zoekdienst werkt offline. Bij een live zoekopdracht doorzoeken de catalogus-, arXiv- en PubMed-agents hun bronnen tegelijkertijd. De agent koppelt de publicatie-ID’s uit arXiv en PubMed aan citaten uit dezelfde bron in de catalogus. Hij vergelijkt opgeslagen studiekaarten met de goedgekeurde versies. Een nieuw gevonden artikel verschijnt in het live antwoord. De zoekopdracht voegt het niet toe aan de gedeelde leeslijst. Daarvoor volgt `literature-watch` zijn eigen ingestelde onderwerpen. De PDF-zoekfunctie gebruikt de geïndexeerde passages uit die bibliotheek. Stel `OLLAMA_URL` in om modellen op basis van de gevonden literatuur te laten rangschikken. De lokale generator gebruikt standaard `medgemma2:26b`. Met `OLLAMA_MODEL` kunt u een ander model kiezen. Bij RAG betekent `generation_status=applied` dat voor minstens één geselecteerd model een geciteerde ID bij de meegegeven publicaties van dat model hoort. De adviseur beoordeelt apart of een studie de modelkeuze voor de gevraagde populatie onderbouwt. De klinische prestaties vereisen een afzonderlijke evaluatie bij de beoogde patiëntenpopulatie. [Zoekresultaten en OMOP controleren](knowledge.md#verify-a-running-search)

<a id="langfuse-traces"></a>

## Zoekopdrachten volgen met Langfuse

Stel `LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY` en `LANGFUSE_SECRET_KEY` in voor de kennisdienst en maak de servicecontainer opnieuw aan. Zoek vervolgens in de **Wetenschappelijke catalogus**. Open in Langfuse een `literature-rag`-trace voor een aanbeveling of een `literature-search`-trace voor een zoekopdracht. Elke span toont de tijdsduur van een stap, de beschikbaarheid van de bron, het aantal treffers en de openbare citatie-ID’s. Bij een aanbeveling ziet u ook of de lokale generator heeft bijgedragen. De callback laat zoektekst, prompts, gegenereerde tekst en beelden weg. [Traces in Langfuse](https://langfuse.com/docs/observability/overview)

Bij een geslaagde vraag over de werkwijze heeft CAG de passage-ID’s en de dekking van de gevraagde onderwerpen gecontroleerd. De `cag-agent`-span vermeldt dan `route=cag` en `generation_status=applied`. Na een mislukte CAG-poging bevat de `literature-rag`-trace `cag_status`. CAG en de optionele graaf- en vectorzoekopdrachten delen één tijdslimiet, ook voor encoders en PDF-passages. Alleen de voorziene statussen en aantallen komen in de metadata. Prompts, gidstekst en de inhoud van privékennisbanken blijven erbuiten.

<a id="mlflow-experiments"></a>

## Experimenten in MLflow

Stel in de lokale Compose-werkplaats `MLFLOW_TRACKING_URI=http://mlflow:5000` in `.env` in en start het trackingprofiel. Voor inferentie in een geïnstalleerd ziekenhuis volgt u de [installatiehandleiding](hospital-installation.md).

```sh
docker compose --profile tracking up -d --build mlflow portal alpha-worker beta-worker gamma-worker
```

Open de [lokale MLflow-interface](http://localhost:5000). Elk experiment `aimer/tenant-<id>` groepeert de uitvoerpogingen van die tenant. De worker krijgt de tenant-ID van de taak, ook wanneer een ziekenhuis een upload van zijn team verwerkt. Als MLflow al vóór het aanmaken van de run onbereikbaar is, blijft de poging buiten het experiment. Mislukt het opslaan van de eerste parameters nadat de run is aangemaakt, dan probeert de worker die run als `FAILED` te markeren. Die run kan in het experiment zichtbaar blijven. In beide gevallen schrijft de worker een waarschuwing en gaat de taak verder zonder tracking. Bij normale werking bevat de run de taak, PyTorch-versie, duur en eindstatus. Valt MLflow later uit, dan kunnen metingen, duur of eindstatus ontbreken. De worker registreert een waarschuwing bij elke mislukte schrijfactie en zet de taak voort. Bij segmentatie vindt u ook de encoder, decoder, het aantal trainingsepochen en het trainingsverlies. Flower registreert het lokale evaluatieverlies per ronde. Bij tellingen ziet u het aantal beelden en beeldvlakken.

De lokale MLflow-interface is bedoeld voor beheerders. Stel authenticatie en autorisatie in voor MLflow of gebruik een privéserver per instelling voordat u ziekenhuisgebruikers rechtstreeks toegang geeft. Het volume `mlflow-data` bevat de metadata van de uitvoeringen. Beelden, modelcheckpoints en resultaten per casus blijven op hun eigen opslaglocaties. [MLflow Tracking](https://mlflow.org/docs/latest/ml/tracking/)

Stel `MLFLOW_TRACKING_URI` in voor het benchmarkproces om de resultaten van het openbare synthetische protocol op te slaan in `aimer/benchmark/comptage`. MLflow registreert de commit, de hashes van het protocol, precision, recall, gemiddelde absolute fout en responstijd. Kies voor een privémanifest expliciet een bestemming met `MLFLOW_BENCHMARK_EXPERIMENT`.

Bij het opnieuw doorlopen van de proef met drie ziekenhuizen komt elke geslaagde uitvoering in `aimer/benchmark/poisoning`. Lees `subtle.detection.rate`, `coordinated.detection.rate` en `rounds.false_positive.rate` samen met de bijbehorende `.total`, `.low95` en `.high95`. De parameter `series` identificeert het cohort en het beleid. `step_N_commit` verwijst naar de commit van elk historisch meetpunt. Als het opslaan van de metingen mislukt, faalt de benchmark. [De proef herhalen en de resultaten bekijken](benchmark.md#three-hospital-poisoning-detection)

<a id="worker-resources-and-network-traffic"></a>

## Systeemgebruik en netwerkverkeer per taak

Als eigenaar ziet u in de werkplaats voor beeldvorming naast elke taak de recentste meting. De worker levert metingen aan met de huidige taaklease, bij een voortgangsbericht, hartslagbericht of eindstatus. Als de worker een MLflow-run heeft kunnen starten, stuurt hij elke dertig seconden het resourcegebruik en bij afloop de laatste meting, ook als de poging mislukt. De stap geeft aan hoeveel seconden sinds de start van die poging zijn verstreken. De benchmarkresultaten bevatten een lokale meting van het resourcegebruik en het aantal verwerkte velden per seconde. [Metingen door de worker](../../imaging/workshop_ml/resources.py) · [Taakupdates in het portaal](../../website/jobs.py)

| Meting | Toepassingsgebied en interpretatie |
| --- | --- |
| Verstreken tijd en CPU | Verstreken seconden, CPU-seconden van het proces en gemiddeld CPU-gebruik sinds de start van de poging. Bij gebruik van meerdere kernen kan het percentage boven 100% liggen. |
| RAM | Huidig en hoogst gemeten resident geheugen in MiB. Metingen gebeuren elke seconde en telkens als de worker een rapport stuurt. Korte pieken kunnen tussen twee metingen vallen. |
| GPU en NPU | Toegewezen apparaat, door het PyTorch-proces toegewezen geheugen en piekgebruik tijdens de poging in MiB, voor zover de runtime deze waarden aanbiedt. De benuttingsgraad geldt voor het hele apparaat, ook voor andere toepassingen. Niet-ondersteunde tellers ontbreken. MLflow registreert het apparaat als parameter en de numerieke eindwaarden bij de laatste meting. |
| Opslag | Totale, gebruikte en vrije capaciteit in GiB op het bestandssysteem van de tijdelijke workermap. Als het besturingssysteem deze tellers aanbiedt, ziet u ook de tijdens de poging gelezen en geschreven MiB. Andere gebruikers delen de capaciteit van dit bestandssysteem. |
| Netwerk | Ontvangen bytes voor invoer, checkpoints, bijdragen en Orthanc-antwoorden, plus resultaatbytes die aan het HTTP-transport zijn doorgegeven. Protocoloverhead, besturingsverzoeken van het portaal en het eigen gRPC-verkeer van Flower vallen buiten de telling. Bij een onderbroken upload kan het totaal bytes bevatten die de server nooit heeft bevestigd. |

Het portaal accepteert alleen metingen van de verantwoordelijke worker met een geldige taaklease. Bij een nieuwe poging begint een nieuwe meetreeks. De meetwaarden zijn numeriek. Op **Activiteit in de werkruimte** ziet de eigenaar voor het huidige ziekenhuis of team het tijdstip, de gebruikers-ID, de actie, de HTTP-status en de duur in milliseconden. Het periodiek opvragen van de voortgang en aanroepen van de service-API vallen buiten dit overzicht. Het logboek bewaart geen beelden, zoektekst, uitnodigingstokens, inhoud van verzoeken of volledige URL’s. Stel voor deze auditgegevens het toegangs-, export- en bewaarbeleid van uw instelling in. [Activiteitenlogboek](../../website/activity.py) · [Toegang tot medische dossiers](medical-records.md)
