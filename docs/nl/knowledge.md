<a id="scientific-search-and-the-athena-vocabulary"></a>

# Wetenschappelijk onderzoek en de woordenschat van Athena

[English](../knowledge.md) · [Français](../fr/knowledge.md) · **Nederlands** · [Deutsch](../de/knowledge.md)

De workshop beantwoordt een modelselectievraag door het vinden van openbare documenten en na de toegewezen links naar geïnstalleerde timm, SMP en Ultralytics modellen. De kennisdienst beschikt over een eigen PostgreSQL 19 database. Het bezit titels, abstracts, identificatiemiddelen, upstream toeschrijving, beschikbare hergebruikinformatie, modellen en citaten. Qdrant bevat een UUID en een dichte vector voor elke publicatie. Een specifieke Neo4j communautaire databank slaat de publicatie- en terminologieranden op die worden gebruikt voor lokale GraphRAG. De institutionele databases en de medische objectenopslag zijn gescheiden.

<a id="choosing-models-for-a-study"></a>

## Modellen kiezen voor een studie

Open **Wetenschappelijke catalogus** en beschrijf wat je wilt meten. Selecteer de taak, afbeeldingsformaat en beschikbare annotaties. Bijvoorbeeld, voer *Welke modellen zouden colorectale poliepen kunnen segmenteren op colonoscopie-afbeeldingen?*, selecteer segmentatie, 2D en pixelmaskers, en optioneel `polyp segmentation colonoscopy` goedkeuren voor publieke literatuur ontdekking. Een modelidentificatiecode is facultatief.

**Models om te vergelijken** toont maximaal drie kandidaten met een herzien onderzoek voor het exacte catalogusmodel. Zowel U-Net als U-Net++ hebben bijvoorbeeld een evaluatie CVC-ColonDB gepubliceerd. De 380 afbeeldingen kwamen van 15 sequenties. De bron documenteert een bewaarde dataset. Voor de onafhankelijkheid tussen ziekenhuizen is verder bewijs nodig. Open de gekoppelde doorgang om de populatie en de eigen metriek van elk model te controleren. [Onderzoek, PDF](https://arxiv.org/pdf/2006.11392v4#page=7)

Het leesperspectief verandert de follow-upvraag en belicht één gebied uit dezelfde studie. Artsen zien de populatie, onderzoekers zien de externe validatie en data analisten zien de gerapporteerde metrics. De studie-teamweergave markeert annotaties. De volledige bewijskaart blijft beschikbaar in elke weergave. Classificatiestudies betreffende ImageNet en detectiestudies op PASCAL VOC dragen hun oorspronkelijke populatielabels.

| Fase | Wat de werkplaats levert |
| --- | --- |
| Verduidelijk de taak | Vragen in het Engels, Frans, Nederlands of Duits controleren of er pixelmaskers, afbeeldingslabels, per-instance dozen of veelhoeken beschikbaar zijn. Een onbekend annotatietype geeft een voorlopige shortlist. Een incompatibel type geeft een verduidelijking. |
| Onderzoeken ophalen | Lokale zoektocht accepteert de volledige onderzoeksvraag. PubMed zoekt goedgekeurde termen in titels en abstracten. arXiv zoekt ze in abstracts. Elke agent kan eenmaal een leeg resultaat verbreden. Privé-gescoopte bronnen gebruiken hun eigen toegang gecontroleerde passage zoekopdracht. |
| Kandidaten vergelijken | De optionele lokale generator maakt gebruik van een taakspecifieke vergelijkingsprompt met geleverde openbare records. De server controleert geciteerde identificatienummers. Voor een shortlist is een modelgebonden, herzien onderzoek nodig. Erkende subjecttermen komen overeen met de beoordeelde populatie en annotaties. Onerkende onderwerpen en ongeëvenaarde populaties kunnen nog steeds een bibliografie voor onderzoek terugsturen. |

De presentaties delen één bewijsbeleid. Een document gevonden in live ontdekking komt in de leeslijst. Een herzien model van de link is vereist voordat haar bevindingen een kandidaat kunnen ondersteunen. Zeven beoordeelde model . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . . De shortlist drukt de geschiktheid voor een onderzoek vergelijking uit. Zijn orde geeft geen superioriteit aan een nieuw cohort.

<a id="profile-the-input-data-on-site"></a>

### Profiel van de invoergegevens ter plaatse

Maak een lokaal manifest klaar met een `cases` lijst. Elk geval heeft een relatief `image` pad en optioneel een `mask`, een afbeeldingsniveau `label`, of een `planes` lijst van referentievakken in de [het tellen van benchmarkformaat](benchmark.md#evaluate-a-private-dataset). Voer dit commando uit in de beeldvormingsomgeving en voeg het resulterende JSON toe aan het wetenschappelijke catalogusformulier.

```sh
uv run --locked python -m workshop_ml.input_profile /site/study/manifest.json > input-profile.json
```

De site profiler meet het aantal afbeeldingen, formaat, breedte-, hoogte- en snijbereik, annotatiedekking en uitlijning van beeldmaskers. Het gebruikt dezelfde beeldlezers en uitlijningscontrole als segmentatietraining. De geüploade samenvatting accepteert alleen de versioned schema en numerieke aggregaten. Het portaal stuurt het afgeleide beeldformaat, de annotatiecategorie en de status van de catalogus. Een gemengd formaat, onvolledige referentieetiketten of verkeerd afgestemde maskers vraagt om een gegevensanalyse alvorens kandidaten voor te stellen. Klassenamen, paden, pixels en DICOM identificaties blijven ter plaatse. Label correctheid en cohort onafhankelijkheid vereisen een aparte beoordeling.

<a id="watch-retrieve-and-index-research-pdfs"></a>

## Onderzoek naar kijken, ophalen en indexeren PDFs

PDFium indexeert de oorspronkelijke tekst eerst. Docling behandelt verdachte scans en de tabellen die worden aangehaald met studiebewijskaarten [Evaluatie van de PDF-extractie](pdf-extraction.md)

De optionele `literature-watch` dienst onderhoudt een gedeelde bibliotheek van herbruikbare wetenschappelijke PDFs. Het draait één keer bij het opstarten en dan dagelijks standaard. Configureer `LITERATURE_OBJECT_ACCESS_KEY` en `LITERATURE_OBJECT_SECRET_KEY` voor de toegewijde RustFS dienst. Stel `UNPAYWALL_EMAIL` een institutioneel contact in om DOI terugval mogelijk te maken. Het portaal gebruikt zijn eigen lidmaatschapscontrole om gearchiveerd te dienen PDFs.

```sh
docker compose --profile literature-watch up -d --build knowledge knowledge-rustfs literature-watch document-indexer
docker compose logs literature-watch document-indexer
```

| Agent | Invoer en overdracht |
| --- | --- |
| Literatuur horloge | Zoekopdrachten recent arXiv en PubMed resultaten voor de geconfigureerde publieke onderwerpen. Maximaal vier resultaten per provider en onderwerp in een PostgreSQL wachtrij met publicatie ID. De standaardonderwerpen hebben betrekking op segmentatie, classificatie en tellen. |
| Opvragen artikel | Controleert geversieerde arXiv licentiemetadata of lost een PMID op naar de officiële PMC Open Data dataset. A DOI kan extra open kopieën vinden via Unpaywall. De agent haalt PDF bytes meer dan HTTPS, slaat ze op onder hun SHA-256 vertakking in RustFS, en registreert de bron URL en het bewijs van de vergunning. |
| Artikel-indexering | Leest de opgeslagen bytes, controleert de vertakking en haalt tekst uit in een begrensd subproces. PostgreSQL slaat passages op met paginanummers. Qdrant indexeert passagevectoren onder de actieve catalogusprojectie. Catalogusherbouwen maken eerder geïndexeerde documenten in aanmerking komen voor herindexering. |
| Docling Paginabewerking | Kies alleen pagina's in de wachtrij uit de native index. Tesseract herstelt tekst op rasterpagina's. De tabellezer controleert het afgedrukte tabelnummer, de metrieke waarde, de modelrij, de kolomtitel en elk cohortlabel tegenover de herziene editie. Een mislukte pagina kan zelfstandig opnieuw proberen. |

Open **Studie bewijs → Gerapporteerde metrics** om de fysieke pagina te inspecteren, afgedrukte tabelnummer, rij en kolom voor elke metriek. Coördinaten beginnen bij één en omvatten koprijen. De cel verwijst naar de oorspronkelijke pagina. Een Docling bevestiging vereist een exacte overeenkomst met de herziene editie SHA-256 en tabelcoördinaten. Ambigueuze cellen behouden hun herziene citaat en ontvangen een herziening vlag. Gewone OCR passages zijn gemarkeerd in de resultaten van het onderzoek PDF.

Het horloge wacht ook de herziene publicatie IDs voor licentieovername. Voor een bevoegd lokaal exemplaar van een herziene editie controleert het volgende commando zijn tabellen en slaat alleen de metrische waarnemingen in PostgreSQL. De lokale PDF blijft buiten het gedeelde full-text archief.

```sh
docker compose --profile literature-watch run --rm -v "/site/papers:/papers:ro" document-indexer \
  python -m workshop_ml.pdf_enrichment --evidence-pdf /papers/article.pdf
```

Het werknemersbeeld bevat Engelse, Franse, Nederlandse en Duitse OCR gegevens. Stel `DOCLING_OCR_LANGUAGES` in op een door komma's gescheiden subset van `eng,fra,nld,deu`. Bestaande native en tekstloze records worden opnieuw bekeken op de volgende indexcyclus. `kb.pdf_enrichment` volgt elke hangende pagina en zijn meest recente fout. `kb.metric_extraction` registreert elke celcontrole per documentvertering en coördinaten. [Bekeken metrische definities](../../imaging/evidence/study-cards.json)

Stel `LITERATURE_WATCH_TOPICS` in op door komma's gescheiden publieke sleutelwoorden en `LITERATURE_WATCH_INTERVAL` op seconden. Zoeken is begrensd recent resultaat monitoring. Voer een enkele cyclus uit met `docker compose --profile literature-watch run --rm literature-watch python -m workshop_ml.literature_watch --topic "polyp segmentation" --limit 4`. `LITERATURE_LIVE=0` pauzeert de overname. Al geïndexeerde passages blijven lokaal doorzoekbaar.

Het automatische gedeelde bibliotheekbeleid aanvaardt CC0 CC BY en CC BY-SA kopieën. De oplosser valideert HTTPS bestemmingen en omleidt tegen geconfigureerde wetenschappelijke hosts. Voeg indien nodig een institutionele repository host toe door `LITERATURE_PDF_HOSTS`. Een inlogpagina van een uitgever of een onopgelost DOI laat het artikel wachten op toegang. De dienst opnieuw ontbrekende kopieën na zeven dagen en voorbijgaande storingen na een uur wanneer de volgende cyclus loopt. Elke werknemer sluit één rij in de rij tegelijk. De wachtrij behoudt zijn afstand tussen herstarten. [arXiv-licentie](https://info.arxiv.org/help/license/index.html) · [PMC distributie en licenties](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/) · [Unpaywall DOI-service](https://unpaywall.org/products/api)

Zoek in de catalogus naar een onderwerp en open **Passages uit de onderzoeksbibliotheek PDF**. Elk fragment toont zijn bronpagina en een link naar het gearchiveerde PDF. Controleer het ontwerp van de studie voordat u een model . expeditiekaart. PDF Alleen trefwoorden stellen nooit een annotatiemethode, een prestatie-indicator of externe validatie voor een model vast. A PDF zonder extraheerbare tekst `no_text` Achteruit de RustFS emmer, PostgreSQL en Qdrant samen. Exploitanten kunnen de voortgang in PostgreSQL inspecteren.

```sql
SELECT status, count(*) FROM kb.literature_watch GROUP BY status ORDER BY status;
SELECT pid, doi, license, sha256, indexed_at, last_error FROM kb.literature_watch ORDER BY seen_at DESC LIMIT 20;
```

<a id="workspace-knowledge-bases"></a>

## Werkruimte-kennisbasis

Meld je aan op het subdomein van je ziekenhuis of team en open **Wetenschappelijke catalogus → Kennisbanken van de werkruimte**. Elk lid kan een kennisbank aanmaken met de zichtbaarheid **Persoonlijk** of **Groep**. Alleen de maker heeft toegang tot een persoonlijke kennisbank. Voor een groepskennisbank kiest de maker lezers uit de actieve leden van de werkruimte. Alleen de huidige eigenaar kan een kennisbank voor de **Hele werkruimte** aanmaken en beheren. Alle leden kunnen die lezen. Wie bij twee ziekenhuizen hoort, heeft in elk ziekenhuis eigen kennisbanken en toegangsrechten.

1. Leg bij het aanmaken de naam en de zichtbaarheid vast. In een groepskennisbank kan de maker op elk moment lezers toevoegen of verwijderen via **Instellingen van de kennisbank → Lezers van de groep**. Na het opslaan gelden de nieuwe rechten zodra iemand de kennisbank opent, een bron raadpleegt of een zoekopdracht uitvoert.
2. Gebruik **Voeg onderzoeksbron** toe om een titel en onderzoekstekst in te voeren die u mag delen. Elke bron accepteert maximaal 16,000 tekens en 64 passages. Gebruik een niet-identificerende titel. De institutionele enveloppe bindt het onveranderlijke orgaan aan zijn huurder, kennisbasis en document UUID. Het verplaatsen van de codetekst naar een andere basis maakt verificatie ongeldig. PostgreSQL slaat de codetekst naast bronmetadata op. Voorzien in dezelfde institutionele sleutels die voor medische voorwerpen worden gebruikt alvorens bronnen toe te voegen [Versleuteling en ondertekeningscontrole](architecture.md#how-medical-records-are-encrypted-and-signed)
3. Stel een privévraag in de kennisbank of selecteer die kennisbank in de wetenschappelijke catalogus. Het portaal combineert ranglijsten op basis van woorden, teken-trigrammen en, indien ingeschakeld, semantische overeenkomst met BGE-M3. De lokale embeddingserver ontvangt de vraag of de titel en de te indexeren passage. Qdrant slaat vectoren met 1.024 dimensies op waarvan de coördinaten met de sleutel van de kennisbank zijn getransformeerd. Het antwoord citeert maximaal drie zinnen uit bronnen die de lezer mag openen.
4. Open een citaat om de tekst te verifiëren. Bron en zoekverzoeken controleren zowel het huidige huurder lidmaatschap als de basis toegang. Terugtrekking verwijdert onmiddellijk een bron uit lezingen, citaten en woord zoeken. Een niet beschikbaar Qdrant laat woordzoeker beschikbaar. In afwachting van vector schrijft en zuivert kan worden teruggehaald door `python manage.py sync_workspace_knowledge` in het portaal. Gebruik `--rebuild` na het herstellen van de particuliere vectorverzameling. Verwijder een lege basis nadat de opnames zijn verwerkt.

Groepslezers kunnen de kennisbank doorzoeken en geciteerde bronnen openen. De maker beheert de lezerslijst, voegt bronnen toe of trekt ze in en kan de toegang ook tijdens een sessie intrekken. Elke volgende aanvraag controleert de opgeslagen rechten, ook bij het openen van een rechtstreeks citaatadres. Bewerk de lezerslijst op het subdomein van het ziekenhuis of team dat de kennisbank bezit.

Schakel privé semantisch zoeken afzonderlijk in met `WORKSPACE_EMBEDDING_URL` op het portaal. Gebruik het interne adres van de institutionele Ollama-server waarop `bge-m3:567m` is geïnstalleerd. Pas de migraties toe en voer in het portaal `python manage.py sync_workspace_knowledge` uit om bestaande bronnen te indexeren en openstaande bewerkingen te hervatten. Bij een leeg adres blijven zoeken op woorden in PostgreSQL en op trigrammen in Qdrant actief. Bij uitval van Qdrant kan PostgreSQL nog steeds woordtreffers leveren.

Qdrant bewaart ondoorzichtige bron- en passage-ID’s, toegangsbereiken, met een sleutel afgeleide sparse trigramvectoren en, indien ingeschakeld, dichte BGE-M3-vectoren met coördinaten die per kennisbank worden getransformeerd. Bescherm de indexen als vertrouwelijke afgeleide gegevens. Gebruik bij herstel bij elkaar horende back-ups van de database, het sleutelregister en de vectoren. [Geavanceerde ophaling](../../website/workspace_search.py) · [Drie-ziekenhuis isolatie en terugwinning testen](../../website/test_workspace_knowledge.py)

<a id="how-retrieval-works"></a>

## Hoe het ophalen werkt

De [wetenschappelijk zoekdiagram](architecture.md#scientific-search-and-evidence) laat zien hoe de lokale winkels, de twee openbare agenten en de optionele particuliere generator bijdragen aan een antwoord.

1. Een architectuurnaam lost zich direct op in de geïnstalleerde modelcatalogus. Voor een onderzoeksonderwerp, PostgreSQL rangschikt titels en abstracten met behulp van full-text zoeken. Qdrant zoekt hetzelfde corpus met cosinus overeenkomst. De laatste semantische indexering leert een 64-dimensionale basis (of minder dimensies voor een klein corpus) uit die papers. Het draait lokaal en heeft geen externe inbedding referenties nodig.
2. Met een vocabulaire geïnstalleerd, de retriever lost genormaliseerde zinnen, synoniemen en codes tegen OMOP. Neo4j voert een geparametriseerde Cypher traversal uit. Een pad kan een directe vermelding volgen, één onmiddellijke SNOMED CT afstammeling of een actieve `Maps to` relatie. Vervolgens volgt het papier dat aan het model wordt toegeschreven. Het antwoord stelt de publicatie, bron- en bestemmingscodes, relatie en woordenschat vrij. Een vermelding beschrijft tekst in een document. Lees de context voordat je het als bewijs ziet.
3. Samengestelde fusie van rang combineert lexicale, vector en grafiek resultaten. De grafiek biedt een lokaal, inspecterend pad voor entiteitsgerichte vragen. Global Community samenvattingen zouden een andere vraag behandelen, zoals thema's in alle papers. De huidige benchmark evalueert het opvragen van individuele onderzoeksvragen. [Microsoft GraphRAG-querymodi](https://microsoft.github.io/graphrag/query/overview/) · [Qdrant hybride zoekopdracht](https://qdrant.tech/documentation/search/hybrid-queries/)
4. De catalogusagent loopt naast afzonderlijke LangChain ophaalagenten voor arXiv en PubMed. Elke openbare agent kan een leeg succesvol resultaat eenmaal verbreden, met behulp van arXiv abstracte syntax of PubMed Title/Abstract syntax. Elk heeft een 16-seconde totale deadline. Het bewijsmiddel controleert de bevindingen van het onderzoek met betrekking tot het geversieerde bronbestand. Als een actuele zoekopdracht geen herziene bevindingen, de catalogus zoekt gecureerde studies en prioriteiten geverifieerde kaarten. Openbare ontdekkingen verschijnen onder hun provider met canonieke links.

Het bewijsmiddel markeert een cataloguscitaat wanneer de live-search dezelfde arXiv ID of PMID van zijn aanbieder teruggeeft. Dit laat zien hoe de publicatie werd gevonden. Validatiebewijs komt van de populatie en resultaten gedocumenteerd in de studiekaart. Een nieuw ontdekte paper vereist een curated model link voordat het een aanbeveling kan ondersteunen.

### Automatische agentkeuze

`/recommend` gebruikt standaard RAG en vermeldt de gekozen agent in `route`. Bij *Welke modellen voor poliepen met externe validatie en Dice?* raadpleegt KAG de catalogus en de ontologie. Elk gevraagd gegeven moet voor hetzelfde model in dezelfde beoordeelde studie staan. Een benoemde metriek vereist een geciteerde tabelcel.

Zodra `OLLAMA_URL` is ingesteld, gebruiken de RAG-synthese en CAG standaard het lokale model MedGemma 2 26B. Knowledge laadt het 26B-model bij het starten op de achtergrond en houdt het tussen aanvragen in het geheugen. Stel `OLLAMA_PRELOAD=0` in om het model op aanvraag te laden. Installeer het op de Ollama-server met `docker compose exec ollama ollama pull medgemma2:26b`. Met `OLLAMA_MODEL` kies je een ander geïnstalleerd model. CAG kan vragen zoals *Vergelijk Dice en IoU* beantwoorden. Ollama hergebruikt de versiegebonden publieke gids over Dice, IoU, precisie en recall als promptprefix. Het portaal toont de geselecteerde bronpassages. `guide.cached_tokens` bevat het door Ollama gemelde aantal hergebruikte tokens, of `null`. Bij een storing of een ongeldige selectie keert de dienst terug naar RAG met de reden in `cag_status`. Privébronnen en geblindeerde vergelijkingen behouden hun eigen zoekwijze. [Publieke gids](../../imaging/evidence/method-guide.json)

Bij beperkt werkgeheugen op een CPU-host kan `OLLAMA_CPU_REPACK=0` het starten versnellen. Het 26B-model leest de gewichten via geheugenmapping en genereert één token als gereedheidscontrole. Het portaal stuurt `Prefer: respond-async`. Als vooraf laden is ingeschakeld, wacht elke aanvraag hoogstens één seconde op de rangschikking. De literatuurlijst blijft zichtbaar en volgende aanvragen gebruiken dezelfde berekening op openbare bronnen. De achtergrondberekening heeft een limiet van 90 seconden. Voor synchrone API-clients blijft de limiet voor rangschikking 40 seconden. Als Ollama tijdens deze controle herstart, blijft het portaal na de eerste twee mislukte pogingen de status opvragen. Tussen pogingen zit drie seconden. Bij een derde opeenvolgende mislukking verschijnt `unavailable`.

Een algemene onderzoeksvraag zoals *ulcera bij coloscopie* volgt RAG. Als de doelgroep niet aan een beoordeelde onderzoekspopulatie kan worden gekoppeld, krijgt het model een beknopte lijst met openbare studiepopulaties of publicatietitels. De volledige referenties blijven beschikbaar. `no_selection` betekent dat het model geen onderbouwde keuze heeft gemaakt. `advice.status=insufficient_evidence` betekent dat de studiekaarten de geschiktheid voor de gevraagde doelgroep niet onderbouwen.

De tijdslimiet geldt per catalogusaanvraag. Bij `warming` verschijnt de beschikbare literatuurlijst meteen. Zolang de pagina openstaat, controleert het portaal via `/modeles/synthese/` de gereedheid en werkt het het openbare antwoord bij. Het ondertekende token is aan de gebruiker en tenant gebonden. Privéresultaten blijven zichtbaar. De tijd tussen de klik en de synthese omvat ook het laden van het model. Het portaal stopt met opvragen zodra het ondertekende token na 300 seconden verloopt. Herhaal de zoekopdracht voor een nieuw token als het model nog laadt. De [instructies voor ziekenhuisbeheer](hospital-installation.md#local-inference) beschrijven installatie, diagnose en een herhaalbare koude test.

<a id="verify-a-running-search"></a>

## Een lopende zoekopdracht verifiëren

Meld je aan op een ziekenhuis subdomein en open **Wetenschappelijke catalogus**. Selecteer **Segmentatie** en voer `polyp segmentation` in **Public research keywords**. Om hetzelfde antwoord te controleren, open een Python shell in de lopende dienst met `docker compose -p aimer -f compose.knowledge.yaml exec knowledge python` en voer dit voorbeeld.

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

| Responsveld | Interpretatie |
| --- | --- |
| `advice` | `candidates`, `provisional`, `needs_annotations` of `insufficient_evidence`, plus de follow-upvraag en geciteerde studies. |
| `catalog_status` | `ok` betekent PostgreSQL beantwoord. Het resultaat kan nul overeenkomende modellen bevatten. |
| `vector_status` | `ready` betekent de dichte tak voltooid. `not_requested` is normaal voor directe modelopzoeken. Wanneer Qdrant niet beschikbaar is, houdt de dienst PostgreSQL resultaten en beschikbare ontologiepaden bij. |
| `graph_status` | `ready` geeft een gepubliceerde ontologietraversal aan. `no_match` betekent dat de woordenschat geen overeenkomende actieve term bevat. `pending`, `no_vocabulary` en `unavailable` stellen afzonderlijke operationele voorwaarden vast. |
| `literature` | Elke live-aanbieder rapporteert `ok`, `busy`, `unavailable` of `local_only`. Er wordt een lege lijst verwacht wanneer live zoeken is uitgeschakeld of er geen publiek onderwerp is aangevraagd. |
| `generation_status` | `warming` betekent dat het model start of dat een rangschikking op de achtergrond loopt. Bij `applied` heeft de server de selectie gevalideerd. `no_selection` behoudt de literatuurlijst na een lege selectie. `disabled` betekent dat generatie is uitgeschakeld en `unavailable` dat de poging mislukte. `not_requested` geldt bij KAG en aanvragen zonder te rangschikken kandidaten. |

Blinde vergelijkingen en benchmarkruns vereisen de gevraagde ophaalmethoden. Een Qdrant onderbreking tijdens een actuele vraag verhindert de dienst om onder de naam van de volledige methode een verminderde vergelijking te maken. Voor telemetrie, controleer het spoor onafhankelijk in uw geconfigureerd Langfuse project. [Sporenconfiguratie](observabilite.md#langfuse-traces)

<a id="input-and-output-safeguards"></a>

## Input- en outputveiligheidsmaatregelen

Het portaal stuurt een CSRF-protected POST om te zoeken. De kennisdienst valideert veldnamen, types, lengtes, genormaliseerde tekst en opgesomde keuzes voordat u tools belt of start met traceren. Het verwerpt dubbele sleutels, te grote verzoeken en herkenbare identificatiemiddelen zoals e-mailadressen. Gebruikers dienen alleen onderzoeksdescriptoren in te voeren. Patroon matching kan niet aantonen dat klinische vrije tekst is geanonimiseerd.

Alleen zinnen die geheel uit goedgekeurde wetenschappelijke termen bestaan, kunnen de openbare literatuurdiensten bereiken. Een zin die een onbekende term bevat, blijft in de lokale opzoeking. Modelnamen en lokale `q` waarden blijven lokaal. Een aanbeveling zonder publieke trefwoorden kan een vooraf gedefinieerd publiek onderwerp voor zijn taak gebruiken. Stel `LITERATURE_LIVE=0` in voor offline gebruik. Bij RAG kiest de lokale generator model- en publicatie-ID’s uit de gevonden bronnen. Bij CAG kiest hij passage-ID’s uit de publieke gids. De server levert de getoonde begeleiding en lost links op. Langfuse registreert de fasetijden, -tellingen, bronstatus en openbare identificatienummers.

<a id="study-evidence"></a>

## Studie-bewijs

Breid **Studiebewijs** uit onder een publicatie om annotaties, populatie, gerapporteerde metrics en externe validatie voor dat exacte model en onderzoek te zien. Elke gerapporteerde vinden links naar een korte bron passage, publicatie versie en PDF pagina. De eerste release bevat zeven gerecenseerde model .. study paren uit vijf papers. Het bevat afzonderlijke datasets in hetzelfde papier en afzonderlijke modelresultaten op dezelfde dataset. Een onbekeken relatie of een ongedocumenteerd veld wordt expliciet gemarkeerd. Een benchmark op een niet-geziene dataset stelt alleen het toepassingsgebied vast dat in de bron ervan wordt beschreven.

Om een andere studie te conserveren, voeg de publicatie versie, pagina locators, korte fragmenten, exacte catalogus model, studie identifier en vier velden aan `imaging/evidence/study-cards.json`. Gebruik `null` voor een veld dat ontbreekt in de herziene passages. Bouw de catalogus opnieuw op met `python -m workshop_ml.catalog` in de kennisomgeving. PostgreSQL bindt elke kaart aan zijn model en publicatie en neemt deze op in de vingerafdruk van de catalogus. Bijvoorbeeld, de CVC-ColonDB kaarten identificeren de afzonderlijke U-Net en U-Net++ basisrijen. [PraNet, tabel 2](https://arxiv.org/pdf/2006.11392v4#page=7)

<a id="three-hospital-blinded-evaluation"></a>

## Drie-ziekenhuis blind evaluatie

In de centrale Django administratie open **Blinde aanbeveling evaluaties**, kies **Add**, voer onderzoek trefwoorden en een taak, en selecteer drie verschillende ziekenhuizen. Een panel bevriest tot drie kandidaten per methode in één PostgreSQL snapshot. De vergelijking maakt gebruik van lokale lexicale en vector retrieval voor een lijst, en grafiek-ondersteund ophalen met onderzoek bewijs beoordeling voor de andere. Het panel slaat de bron-editie en beide kandidaatlijsten op. Live ontdekkingen en optionele gegenereerde ranglijsten zijn uitgesloten van deze vergelijking.

Ziekenhuisleden openen **Wetenschappelijke catalogus → Blinde aanbevelingen** op hun eigen subdomein. Elk ziekenhuis ziet A en B in een stabiele, willekeurige volgorde. De drie opdrachten omvatten beide mogelijke bestellingen. Recensoren zien modelnamen, studies en passages. Zij scoren relevantie en bewijssteun van 1 tot 5. Elk ziekenhuis en elke recensent kunnen één keer per panel indienen. Na de derde indiening ziet elk deelnemend ziekenhuis de methoden en hun gemiddelde scores. Deze scores meten de beoordeling van de aanbevelingen door de beoordelaars.

<a id="import-a-licensed-athena-dump"></a>

## Importeer een Athena dump met vergunning

Gebruik een institutionele Athena-export die SNOMED CT omvat. Een beheerder met de toepasselijke rechten downloadt de ZIP naar particuliere opslag. De invoer accepteert de ZIP als geleverd of een directory van uitgepakte TSV bestanden. Het stroomt vijf OMOP CDM 5.4 woordenschattabellen: `VOCABULARY`, `CONCEPT`, `CONCEPT_SYNONYM`, `CONCEPT_RELATIONSHIP` en `CONCEPT_ANCESTOR`. Het leest headers, valideert de aanwezigheid van een gedateerde, actieve SNOMED woordenschat, registreert de vrijgave ervan en SHA-256 vingerafdruk, en herbouwt het papier dat in één PostgreSQL transactie wordt genoemd. Een fout rolt de vervanging terug. Extra klinische en woordenschattabellen in de export zijn buiten dit zoekschema. Brontaal-identificaties blijven in `omop.concept_synonym` staan. Taaldekking is afhankelijk van de uitvoer. [OHDSI CDM 5.4](https://ohdsi.github.io/CommonDataModel/cdm54.html) · [Athena](https://athena.ohdsi.org/) · [SNOMED-licentie](https://www.snomed.org/get-snomed)

Onafhankelijke levering `KNOWLEDGE_DB_PASSWORD`, `QDRANT_API_KEY` en `NEO4J_PASSWORD` waarden via de inzetomgeving. De kennisdiensten kunnen onafhankelijk van het portaal beginnen. Gebruik dezelfde projectnaam bij het starten van de volledige workshop.

```sh
docker compose -p aimer -f compose.knowledge.yaml up -d --build knowledge-graph-index
```

De kennis API, grafiekindexer, PostgreSQL, Qdrant en Neo4j maken gebruik van het `unless-stopped` herstartbeleid. Na een herstart van de Docker, gebruik `docker compose -p aimer -f compose.knowledge.yaml ps` om hun toestand te controleren en herhaal [zoekopdrachtcontrole uitvoeren](#verify-a-running-search) om te bevestigen dat de gepubliceerde catalogus en ontologie beschikbaar zijn.

Voor een enkel inkomende archief, ingesteld `ATHENA_EXPORT_DIR` op een bestaande map (bijvoorbeeld `D:/OMOP` op Windows). De importeur mount het alleen-lezen, wacht op een stabiele ZIP met een leesbare centrale directory, valideert de invoer tijdens streaming en verlaat na het importeren ervan. Alleen het beoogde ZIP in deze postvak bewaren. Voer hetzelfde commando uit met `--force-recreate athena-import` voor een volgende release.

```sh
docker compose -p aimer -f compose.knowledge.yaml --profile vocabulary up -d athena-import
docker compose -p aimer -f compose.knowledge.yaml logs -f athena-import
```

Om een expliciet bestand of een uitgepakte map in de mount te selecteren, voer je de importeur direct uit.

```sh
docker compose -p aimer -f compose.knowledge.yaml run --rm athena-import python -m workshop_ml.terminology /athena/vocabulary.zip
docker compose -p aimer -f compose.knowledge.yaml exec knowledge-postgres psql -U aimer_knowledge -c 'SELECT version, imported_at, fingerprint FROM kb.vocabulary_release'
```

Bewaar het archief en database back-ups in gelicentieerde opslag. Grootte van de PostgreSQL gegevensvolume voor de niet-gecomprimeerde tabellen, indexen; WAL en tijdelijke ruimte. Containerpoorten zijn intern. Gebruik een beveiligd netwerk en gecodeerde verbindingen voor cross-host implementatie. Voor een herbouw van de catalogus, gebruik `python -m workshop_ml.catalog` in de kenniscontainer. Publicatie schakelt over naar de nieuwe Qdrant verzameling na vectorupload en metadatavalidatie. De vorige collectie blijft leesbaar door reeds lopende verzoeken. Achteruit PostgreSQL en Qdrant samen. Exploitanten kunnen vervangen of onderbroken `aimer_papers_*` collecties verwijderen na bevestiging van de actieve naam in `kb.catalog`, lezers leegmaken en een back-up verifiëren.

<a id="neo4j-projection-and-recovery"></a>

## Neo4j projectie en terugwinning

De `knowledge-graph-index` dienst combineert de catalogus en de vingerafdrukken van de woordenschat eenmaal per minuut. Het publiceert alleen de grafiek die nodig is voor het artikel corpus. Model-, papier- en conceptknooppunten hebben edition-scoped identifiers. `CITES` en `MENTIONS` verbinden het bewijsmateriaal, en `HAS_CHILD` en `MAPS_TO` ondersteunen een-hop uitbreiding. Mapping geldigheidsdata en actieve conceptcontroles zijn van toepassing op query-tijd. PostgreSQL levert namen, aanhalingsmogelijkheden en vrijgifteinformatie.

```mermaid
flowchart LR
    Model["Model"] -->|CITES| Paper["Artikel"]
    Paper -->|MENTIONS| Concept["Begrip"]
    Parent["Bovenliggend begrip"] -->|HAS_CHILD| Concept
    Source["Bron"] -->|MAPS_TO| Concept
```

De dienst schrijft een nieuwe Neo4j editie, controleert elke partij en publiceert vervolgens de ID in `kb.graph_release`. Een onderbroken build laat de laatst gepubliceerde editie intact. De retriever gebruikt alleen een editie als beide vingerafdrukken overeenkomen. Indien het nog niet beschikbaar is, de API verslagen `graph_status` en vervolgt het met PostgreSQL en Qdrant. Direct model lookups hebben de grafiek niet nodig. Gebruik `docker compose exec knowledge python -m workshop_ml.graph` om onmiddellijk te verzoenen. Houd Neo4j het gegevensvolume privé. Een ontbrekende Neo4j volume kan worden geregenereerd uit een gerestaureerde PostgreSQL catalogus en woordenschat. Oude edities kunnen worden gepensioneerd na het leeglaten van lezers en controleren `kb.graph_release`. [Neo4j Query API](https://neo4j.com/docs/query-api/current/query/)

<a id="compare-retrieval-over-time"></a>

## Terughalen vergelijken in de tijd

De beeldvorming CI publiceert `benchmark-recherche/run.json` per commit. Het bevat Rental@5, reciprocal rang, per-query IDs en latency, de corpus vingerafdruk en de vocabulaire release. De integratiesuite maakt gebruik van vijf openbare bibliografische arresten en drie verzonnen terminologie cases voor synoniem, hiërarchie en mapping traversal. Gebruik goedgekeurde, onafhankelijke uitspraken van elke instelling om het gebruik van klinisch onderzoek te beoordelen. Gebruik voor een geïnstalleerde catalogus een benchmark met je eigen JSON cases uit de imaging directory.

```sh
uv run --locked --extra rag python -m benchmarks.retrieval --cases benchmarks/retrieval_reference.json
```
Het artefact `benchmark-knowledge-routing` bestrijkt 12 scenario’s in het Engels, Frans, Nederlands en Duits, elk met drie herhalingen. Het controleert of de standaardroute RAG de bibliografie toont en zich bij onvoldoende bewijs onthoudt, of KAG kandidaten uit gekoppelde studies vindt en of CAG de juiste begrippen uit de gids citeert. Een tweede rapport controleert of vier gelijktijdige verzoeken de bibliografie behouden en samen één modelaanroep voor de rangschikking starten. PostgreSQL, Qdrant en Neo4j gebruiken geïsoleerde testgegevens. Gecontroleerde HTTP-antwoorden van Ollama maken de test reproduceerbaar. Meet de laad- en generatietijd op de hardware waarop het model draait.

<a id="updating-the-timm-bibliography"></a>

## Bijwerking van de timm bibliografie

Wanneer een afhankelijkheidstrekverzoek de timm versie wijzigt, voer dan het volgende in `imaging/`. Verbind de vernieuwde bewijsbestanden op dezelfde tak als de pin en het slotbestand. De refresh leest de getagged upstream documentatie, lost onlangs geciteerde arXiv papers op en behoudt geverifieerde uitgever DOIs voor architecturen zoals TinyNeXt. CI bouwt de catalogus offline en controleert of elk geïnstalleerd model een citaat heeft.

```sh
uv sync --locked --extra rag --python 3.15.2
uv run --locked --extra rag python tools/refresh_literature.py --catalog-only
```
