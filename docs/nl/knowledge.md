<a id="scientific-search-and-the-athena-vocabulary"></a>

# Wetenschappelijke literatuur en de Athena-terminologie

[English](../knowledge.md) · [Français](../fr/knowledge.md) · **Nederlands** · [Deutsch](../de/knowledge.md)

De werkplaats zoekt bij een vraag over modelkeuze naar wetenschappelijke publicaties en hun gedocumenteerde verband met geïnstalleerde timm-, SMP- en Ultralytics-modellen. De kennisdienst heeft een eigen PostgreSQL 19-database met titels, samenvattingen, publicatie-ID’s, bronvermeldingen, beschikbare hergebruikvoorwaarden, modellen en de betekenis van elk citaat. Qdrant bewaart per publicatie een UUID en vector. Neo4j Community bevat de relaties tussen publicaties en terminologie voor lokale GraphRAG-zoekopdrachten. De instellingsdatabases en medische objectopslag staan hier los van.

<a id="choosing-models-for-a-study"></a>

## Modellen kiezen voor een studie

Open de **Wetenschappelijke catalogus**, beschrijf wat u wilt meten en kies de taak, het beeldformaat en de beschikbare annotaties. Vraag bijvoorbeeld *Welke modellen kunnen colorectale poliepen op coloscopiebeelden segmenteren?* Kies segmentatie, 2D en pixelmaskers. Voor een openbare literatuurzoekopdracht kunt u `polyp segmentation colonoscopy` als zoektermen goedkeuren. U kunt ook een model-ID opgeven.

Onder **Te vergelijken modellen** staan maximaal drie modellen met een beoordeelde studie die precies de catalogusversie van het model onderbouwt. Voor het poliepvoorbeeld zijn U-Net en U-Net++ geëvalueerd op CVC-ColonDB, een dataset met 380 beelden uit 15 sequenties. De onderzoekers hielden deze dataset apart voor evaluatie. Onafhankelijkheid tussen ziekenhuizen vergt aanvullend bewijs. Open de bronpassage om de populatie en de meetwaarden per model te controleren. [Onderzoek, PDF](https://arxiv.org/pdf/2006.11392v4#page=7)

Het gekozen leesperspectief bepaalt de vervolgvraag en welk veld uit de studie wordt uitgelicht. Artsen zien de populatie, onderzoekers de externe validatie, data-analisten de gemeten prestaties en studieteams de annotaties. De volledige studiekaart blijft beschikbaar. Bij classificatiestudies op ImageNet en detectiestudies op PASCAL VOC blijft de oorspronkelijke populatie vermeld.

| Fase | Wat de werkplaats levert |
| --- | --- |
| Taak verduidelijken | Vragen in het Engels, Frans, Nederlands of Duits gaan na of er pixelmaskers, beeldlabels, begrenzingskaders of polygonen per object beschikbaar zijn. Bij onbekende annotaties ziet u een voorlopige selectie. Bij onverenigbare annotaties vraagt het systeem om toelichting. |
| Studies zoeken | De lokale zoekfunctie gebruikt de volledige onderzoeksvraag. PubMed zoekt goedgekeurde termen in titels en samenvattingen, arXiv in samenvattingen. Bij nul resultaten kan elke agent de opdracht één keer verruimen. Privébronnen hebben een eigen zoekfunctie met toegangscontrole. |
| Kandidaten vergelijken | De optionele lokale generator vergelijkt de aangeleverde publieke records voor de gekozen taak. De server verifieert de geciteerde ID’s. Alleen een model met een beoordeelde, modelspecifieke studie kan in de selectie komen. De server controleert of het opgegeven annotatietype bij de taak past. Hij zoekt de onderwerptermen in de titel, de beschrijving van de annotaties en die van de populatie samen. Een term kan dus alleen in de annotatie voorkomen. Controleer op de studiekaart of de populatie past bij uw vraag en welke annotaties de onderzoekers gebruikten. Ook zonder passende studie kan de zoekopdracht literatuur opleveren. |

Voor alle perspectieven gelden dezelfde bewijsregels. Een artikel dat een ingeschakelde zoekdienst tijdens uw zoekopdracht vindt, verschijnt in het antwoord. De afzonderlijke literatuurmonitor bouwt de gedeelde leeslijst op aan de hand van zijn ingestelde onderwerpen. Het kan een aanbeveling pas onderbouwen nadat de koppeling tussen studie en model is beoordeeld. Het register bevat acht beoordeelde model-studiecombinaties voor vier modellen uit vijf publicaties. De selectie helpt onderzoekers modellen te kiezen voor een vergelijking. De volgorde voorspelt de prestaties in een nieuw cohort niet.

### Resultaten van openbare zoekopdrachten lezen

Open **Zoekstrategie** onder een bron om de eerste zoekexpressie, een eventuele verbreding, de filters van de bron en de uitkomst per poging te bekijken. Een antwoord kan uit de cache komen. Bij een lege selectie heeft het portaal voor die poging geen records om te tonen. Als de bron bezet was of er geen antwoord beschikbaar was, is het aantal resultaten onbekend. Na een geslaagde PubMed-zoekopdracht opent **Deze zoekopdracht voortzetten in PubMed** de vastgelegde openbare expressie via de door PubMed beschreven zoek-URL. [PubMed Help, permanente zoeklink](https://pubmed.ncbi.nlm.nih.gov/help/#get-permalink)

Elke zoekpoging vraagt maximaal vier records bij de bron op. Controle van metadata en verwijdering van duplicaten kunnen de selectie verkleinen. Het getoonde aantal beschrijft de selectie van het portaal. De exacte zoekexpressie per bron tonen sluit aan bij PRISMA-S-item 8. Voor een systematische zoekactie adviseert PRISMA-S-item 15 het totale aantal gevonden records per bron te verzamelen. De arXiv-API onderscheidt het totale aantal treffers van het aantal records op de geretourneerde pagina. [PRISMA-S, items 8 en 15](https://doi.org/10.1186/s13643-020-01542-z) · [arXiv API User’s Manual, §3.3.1](https://info.arxiv.org/help/api/user-manual.html#331-feed-metadata)

### Resultaten uit dezelfde studie vergelijken

Zoek naar `unet` in de segmentatiecatalogus. Als twee modellen gecontroleerde waarden hebben in dezelfde kolom van een gepubliceerde tabel voor dezelfde studie, verschijnt er een vergelijking. De tabel behoudt de uitkomstmaat en de modelvarianten van de auteurs. Volg de link in het tabelbijschrift naar de bronpagina en open de studiekaart voor de populatie en de beperkingen van de validatie. ASU–Mayo rapporteert IoU als percentage. CVC-ColonDB vermeldt de gemiddelde Dice-score en de gemiddelde IoU afzonderlijk. [ASU–Mayo, tabel 3](https://arxiv.org/pdf/1807.10165v1#page=7) · [CVC-ColonDB, tabel 2](https://arxiv.org/pdf/2006.11392v4#page=7)

Vraagt u naar een specifieke uitkomstmaat en externe validatie, dan toont de vergelijking alleen die maat voor de geselecteerde studies.

<a id="profile-the-input-data-on-site"></a>

### Beeldgegevens lokaal in kaart brengen

Kies voor een eerste test **Een fictief invoerprofiel downloaden (JSON)**. Voeg het bestand toe en controleer het voor segmentatie. Het verslag toont één masker voor twee trainingsbeelden. Omdat de validatiecasus geen pseudoniem heeft, kan de overlap met de trainingsgroep niet worden beoordeeld.

De dekking geeft aan hoeveel van de geanalyseerde beelden de verwachte annotatie hebben. Bij het tellen gaat het om beelden met objectannotaties. Bij versie 2 en 3 hebben de afmetingen en de dekking betrekking op de trainingsbeelden. Verschillende formaten, verkeerd uitgelijnde segmentatiemaskers en ontbrekende annotaties kunnen tegelijk worden gemeld.

Kies **Profiel controleren zonder te zoeken** voordat u zoektekst invoert. Het overzicht verschijnt op het portaal en uw keuzes blijven behouden. Selecteer het profiel opnieuw en voer eventuele zoekwoorden of de modelnaam opnieuw in. Als er een privékennisbank is geselecteerd, voert u de privévraag in en kiest u **Zoeken**.

Het formulier accepteert één geaggregeerd JSON-profiel van versie 1, 2 of 3 en maximaal 4.096 bytes. Bij een geweigerd bestand staat de uitleg naast de bestandskiezer. Uw geldige keuzes blijven geselecteerd terwijl u het bestand vervangt.

Maak lokaal een manifest met een `cases`-lijst. Geef per casus een relatief `image`-pad op en eventueel een `mask`, een `label` voor het hele beeld of een `planes`-lijst met referentiekaders in het [formaat van de telbenchmark](benchmark.md#evaluate-a-private-dataset). Voer de opdracht uit in de beeldvormingsomgeving en voeg het JSON-resultaat toe aan het catalogusformulier.

```sh
uv run --locked python -m workshop_ml.input_profile /site/study/manifest.json > input-profile.json
```

De profiler meet lokaal het aantal beelden, het formaat, de spreiding van breedte, hoogte en aantal coupes, de annotatiedekking en de uitlijning van beeld en masker. Hij gebruikt dezelfde beeldlezers en uitlijningscontrole als de segmentatietraining. Alleen het vastgelegde schema en numerieke totalen worden geaccepteerd. Het portaal stuurt de uit het profiel afgeleide annotatiecategorie en de beoordelingsstatus naar de catalogus. Als het profiel precies één formaat bevat, stuurt het portaal dat formaat mee. Bij meerdere formaten behoudt het de formaatkeuze uit het formulier. Bij gemengde formaten, ontbrekende referentielabels of verkeerd uitgelijnde maskers vraagt het systeem eerst om de gegevens te controleren. Klassenamen, paden, pixels en DICOM-identificatiecodes blijven lokaal. De juistheid van labels en de onafhankelijkheid van cohorten vragen een afzonderlijke beoordeling.

#### Patiëntgroepen vergelijken vóór de modellering

Gebruik voor elke partitie een afzonderlijk manifest. Geef per geval in het veld `patient` een lokaal pseudoniem als tekst op. Gebruik in alle vergeleken bestanden hetzelfde pseudoniem voor dezelfde persoon. Geef een van beide optionele manifesten op of beide.

```sh
uv run --locked python -m workshop_ml.input_profile /site/train/manifest.json --validation-manifest /site/validation/manifest.json --test-manifest /site/test/manifest.json > input-profile.json
```

De formaten en annotaties in het profiel hebben betrekking op de trainingsbeelden. Het rapport van versie 2 vermeldt per opgegeven partitie het aantal gevallen, het aantal unieke opgegeven pseudoniemen en het aantal gevallen zonder pseudoniem. Voor elk paar partities telt het rapport de gedeelde pseudoniemen. De catalogus toont deze totalen lokaal. Profielen van versie 1 blijven leesbaar.

Voeg `--compare-files` toe aan de opdracht met afzonderlijke manifesten voor een profiel van versie 3. Het programma leest de volledige beeldbestanden lokaal en telt per paar partities de verschillende SHA-256-waarden die beide delen. Alleen de aantallen komen in `file_overlaps`. Controleer kopieën vóór de evaluatie. Nul betekent dat er geen exacte kopie is gevonden. Opnieuw gecodeerde beelden kunnen onopgemerkt blijven. Oudere profielen bevatten deze controle niet.

Voeg `--compare-pixels /site/review/pixels.json` toe aan de opdracht met afzonderlijke manifesten om gelijke pixels te vinden als de bestandsmetadata verschillen. Kies een nieuw bestand in een bestaande lokale map. `pixel_overlaps` telt per paar deelverzamelingen de verschillende gedecodeerde pixelmatrices die in beide voorkomen. Bewaar dit verslag lokaal. Het profiel op de standaarduitvoer blijft gelijk. Alle beelden decoderen kost tijd. Andere aanzichten, uitsneden of compressie met verlies kunnen onopgemerkt blijven. [Methode en beperkingen (Frans)](../plans/decisions-atelier.fr.md)

Gebruik `--compare-pixels /site/review/pixels.json --compare-orientations` als kopieën gedraaid of gespiegeld kunnen zijn. Het lokale verslag krijgt versie 2. `orientation_overlaps` telt het origineel, draaiingen in stappen van 90 graden en spiegelbeelden als één groep. Bij een volume moet dezelfde bewerking alle doorsneden in de oorspronkelijke volgorde laten overeenkomen. Bevatten beide deelverzamelingen een beeld en een afwijkend spiegelbeeld ervan, dan telt `pixel_overlaps` twee beelden en `orientation_overlaps` één groep. Tel die aantallen niet op. Deze controle doorloopt de pixels acht keer.

Twee trainingsbeelden en één testbeeld van patiënt `A` leveren bijvoorbeeld één gedeeld pseudoniem op. Bij een leeg of ontbrekend pseudoniem kan de overlap voor dat geval niet worden beoordeeld. De vergelijking is hoofdlettergevoelig en negeert witruimte aan het begin en het einde. Verschillende pseudoniemen voor dezelfde persoon kunnen overlap verhullen. De controle vergelijkt de opgegeven gegevens. Het studieprotocol bepaalt de indeling en hoe de onafhankelijkheid van de cohorten wordt beoordeeld. CLAIM vraagt te beschrijven op welk niveau de partities gescheiden zijn. [CLAIM 2024, item 20](https://rsna.github.io/claim/item-20.html)

**Een geautomatiseerde evaluatie onderbreken voor controle**

Geef bij een validatie- of testmanifest `--fail-on-overlap` op om te stoppen bij een gedeeld patiëntpseudoniem of een overeenkomst die een ingeschakelde beeldvergelijking vindt. Gebruik `--require-pseudonyms` om te stoppen bij een ontbrekend of leeg pseudoniem. Beide opties werken ook afzonderlijk. Voer vanuit `imaging/` de volgende opdracht uit om pseudoniemen en exacte bestandskopieën te controleren.

```sh
uv run --locked python -m workshop_ml.input_profile /site/train/manifest.json --test-manifest /site/test/manifest.json --compare-files --fail-on-overlap --require-pseudonyms > input-profile.json
```

Ga alleen bij afsluitcode `0` door met de volgende stap. Code `3` betekent dat aan minstens één gevraagde voorwaarde niet is voldaan. Het JSON-profiel en het eventuele lokale pixelrapport blijven beschikbaar. De foutuitvoer vermeldt de betrokken deelverzamelingen en controles. Andere codes dan `0` en `3` wijzen op een fout. Een geslaagde controle garandeert geen scheiding op patiëntniveau.

**Beelden uit twee perioden lokaal vergelijken**

Vergelijk vanuit `imaging/` twee cohorten zonder gemeenschappelijke patiëntpseudoniemen. Vul voor elk geval `image` en `patient` in. Gebruik dezelfde beeldvormingsmodaliteit en intensiteitsschaal.

```sh
uv run --locked python -m workshop_ml.image_drift /site/reference/manifest.json /site/current/manifest.json
```

In het lokale JSON-rapport telt elke patiënt even zwaar. Het rapport vergelijkt de intensiteit en het contrast per kanaal vóór de normalisatie voor het model. `change` is het huidige gemiddelde min het referentiegemiddelde. `wasserstein` kan ook bij gelijke gemiddelden een verschil zichtbaar maken. Bewaar het rapport ter plaatse. Beoordeel de prestaties van het model afzonderlijk. [Methode en rekenvoorbeeld in het Frans](../plans/derive-imagerie.fr.md)

Voor automatische controle kunt u `--min-patients` per cohort en `--max-intensity-w1` of `--max-contrast-w1` per kanaal instellen. Elke grens is optioneel. Spreek de grenzen lokaal af voordat u de huidige periode beoordeelt. Bij een overschrijding of een te kleine groep schrijft de opdracht het rapport met de redenen in `review.outside_limits` en geeft ze code `3` terug. Code `2` wijst op een fout in de invoer of de opdracht. Code `0` geldt alleen voor de gevraagde controles.

Voeg `--by-site-device` toe om per locatie en per apparaat op die locatie te vergelijken. Vermeld in elk geval vaste aliassen voor `site` en `device`, bijvoorbeeld `noord` en `scope1`. Deze staan in het lokale rapport. Gebruik geen namen of serienummers. De waarde `null` bij het apparaat geeft het locatieoverzicht aan. Groepen die in één periode ontbreken of onverenigbare beeldformaten hebben, blijven zichtbaar. Bij ingestelde grenzen vragen ze om beoordeling, ook als het locatiegemiddelde stabiel is.

Voeg voor binaire segmentatie `--with-segmentation` toe aan `--by-site-device`. Vermeld bovenaan beide manifesten dezelfde waarden voor `checkpoint_sha256` en `protocol_sha256` en geef per geval de bestanden `mask` en `prediction` op. De opdracht controleert de opgegeven hashes en rapporteert de Dice-score voor positieve gevallen, het aandeel positieve gevallen zonder overlap en het aandeel negatieve gevallen met een vals alarm. Gebruik voor `--max-dice-drop`, `--max-no-overlap-rise` en `--max-fp-rise` absolute verschillen tussen 0 en 1. Een ontbrekend verschil krijgt de waarde `null` en vereist beoordeling als de bijbehorende grens actief is. `--min-patients` controleert ook elke referentieklasse afzonderlijk.

[Acht raadsels met kunstmatige beelden](drift-lab.md). Twee camera’s veranderen in tegengestelde richting. De score van de locatie blijft gelijk. Welke camera controleert u?

<a id="watch-retrieve-and-index-research-pdfs"></a>

## Nieuwe publicaties volgen en pdf’s ophalen en indexeren

PDFium indexeert eerst de tekstlaag van het document. Docling verwerkt vermoedelijke scans en tabellen waarnaar beoordeelde studiekaarten verwijzen. [Evaluatie van de PDF-extractie](pdf-extraction.md)

De optionele dienst `literature-watch` onderhoudt een gedeelde bibliotheek met herbruikbare wetenschappelijke PDF’s. Hij draait bij het opstarten en daarna standaard dagelijks. Stel voor de aparte RustFS-dienst `LITERATURE_OBJECT_ACCESS_KEY` en `LITERATURE_OBJECT_SECRET_KEY` in. Met een instellingsadres in `UNPAYWALL_EMAIL` kan de dienst ook via de DOI naar open exemplaren zoeken. Het portaal controleert het lidmaatschap voordat een gebruiker een gearchiveerde PDF kan openen.

Met `LITERATURE_SOURCES` in `.env` kiest u de publieke bronnen. De standaardwaarde is `arxiv,pubmed`. Stel `LITERATURE_SOURCES=arxiv,pubmed,europepmc,doaj,openalex,crossref` in voor alle vijf zoekdiensten en voor controles op wijzigingen via Crossref.

Europe PMC doorzoekt biomedische tijdschriftartikelen. DOAJ vindt artikelen uit openaccesstijdschriften die hun beoordelingsprocedure publiceren. OpenAlex doorzoekt tijdschriften uit verschillende vakgebieden en kan een optionele `OPENALEX_API_KEY` gebruiken. Het portaal vermeldt of een publicatie een tijdschriftartikel is, in DOAJ is opgenomen of door OpenAlex als ingetrokken is aangemerkt. Controleer het publicatietype en de informatie van het tijdschrift om vast te stellen of een specifiek artikel door vakgenoten is beoordeeld. [Europe PMC](https://europepmc.org/RestfulWebService) · [Toelatingscriteria van DOAJ](https://doaj.org/apply/guide/) · [OpenAlex](https://help.openalex.org/data/works/attributes/)

Als arXiv is ingeschakeld, controleert de literatuurmonitor gevolgde arXiv-ID’s ook wanneer de artikelen niet meer in de zoekresultaten voor een onderwerp voorkomen. Een nieuwe versie komt in de wachtrij voor het ophalen van PDF’s. Als Crossref is ingeschakeld, controleert de monitor de gevolgde DOI’s op gemelde correcties en intrekkingen. De gedeelde bibliotheek haalt een PDF op zodra een exemplaar onder een toegestane licentie beschikbaar is. [Wijzigingen bij Crossref](https://www.crossref.org/documentation/crossmark/)

```sh
docker compose --profile literature-watch up -d --build knowledge knowledge-rustfs literature-watch document-indexer
docker compose logs literature-watch document-indexer
```

| Agent | Invoer en overdracht |
| --- | --- |
| Literatuur volgen | Zet de arXiv-, PubMed- en DOI-verwijzingen uit de catalogus op basis van hun identificatiecode in de wachtrij. Zoeken op onderwerp voegt per ingeschakelde bron en publiek onderwerp maximaal vier recente publicaties toe. De standaardonderwerpen zijn segmentatie, classificatie en tellingen. |
| Artikel ophalen | Controleert de licentie van de arXiv-versie of zoekt aan de hand van de PMID in de officiële PMC Open Data-collectie. Unpaywall kan via de DOI andere open exemplaren vinden. De agent haalt de PDF via HTTPS op, slaat hem onder zijn SHA-256-hash op in RustFS en registreert bron-URL en licentiegegevens. |
| Artikel indexeren | Leest de opgeslagen PDF, controleert de hash en extraheert tekst in een begrensd subprocess. PostgreSQL bewaart passages met paginanummers. Qdrant indexeert de passagevectoren binnen de actieve catalogusprojectie. Na herbouw van de catalogus kunnen bestaande documenten opnieuw worden geïndexeerd. |
| Pagina’s verwerken met Docling | Verwerkt alleen pagina’s die de eerste indexering in de wachtrij heeft gezet. Tesseract herkent tekst op rasterbeelden. De tabelcontrole vergelijkt tabelnummer, meetwaarde, modelrij, kolomkop en eventueel cohortlabel met de beoordeelde editie. Een mislukte pagina kan afzonderlijk opnieuw worden verwerkt. |

Open **Onderzoeksbewijs → Gerapporteerde meetwaarden** voor de PDF-pagina, het gedrukte tabelnummer, de rij en de kolom van elke meetwaarde. De coördinaten beginnen bij één en tellen koprijen mee. De cel verwijst naar de oorspronkelijke pagina. Docling bevestigt de waarde alleen als zowel de SHA-256-hash van de beoordeelde editie als de tabelcoördinaten exact overeenkomen. Bij twijfel blijft het beoordeelde citaat staan met een aanduiding voor verdere controle. Ook gewone OCR-passages zijn herkenbaar in de PDF-zoekresultaten.

Ook de ID’s van beoordeelde publicaties komen in de wachtrij voor het ophalen van een exemplaar met een passende licentie. Met de volgende opdracht controleert u de tabellen in een toegestaan lokaal exemplaar van de beoordeelde editie. Alleen de controle van de meetwaarden wordt in PostgreSQL opgeslagen. De lokale PDF blijft buiten het gedeelde archief.

```sh
docker compose --profile literature-watch run --rm -v "/site/papers:/papers:ro" document-indexer \
  python -m workshop_ml.pdf_enrichment --evidence-pdf /papers/article.pdf
```

De workerimage bevat OCR-gegevens voor Engels, Frans, Nederlands en Duits. Kies bij `DOCLING_OCR_LANGUAGES` een kommagescheiden deelverzameling uit `eng,fra,nld,deu`. Bij de volgende indexering controleert de dienst ook al verwerkte records met of zonder tekstlaag. `kb.pdf_enrichment` vermeldt de wachtende pagina’s en hun recentste fout. `kb.metric_extraction` registreert elke celcontrole met de documenthash en coördinaten. [Bekeken metrische definities](../../imaging/evidence/study-cards.json)

Stel `LITERATURE_WATCH_TOPICS` in op kommagescheiden openbare zoektermen en geef `LITERATURE_WATCH_INTERVAL` op in seconden. De monitor onderzoekt een begrensd aantal recente resultaten. Voer één cyclus uit met `docker compose --profile literature-watch run --rm literature-watch python -m workshop_ml.literature_watch --topic "polyp segmentation" --limit 4`. Met `LITERATURE_LIVE=0` pauzeert u het ophalen. Eerder geïndexeerde passages blijven lokaal doorzoekbaar.

Gebruik `docker compose --profile literature-watch run --rm literature-watch python -m workshop_ml.literature_watch --catalog-only --limit 4` om de bestaande openbare catalogus te indexeren zonder op onderwerp te zoeken. Per cyclus probeert de dienst maximaal vier downloads en indexeert hij maximaal vier beschikbare PDF’s. Volgende cycli werken de wachtrij verder af en hergebruiken opgeslagen PDF’s. Vóór de download controleert de dienst de licentie van de nieuwste genummerde PMC-versie.

De gedeelde bibliotheek accepteert automatisch exemplaren met een CC0-, CC BY- of CC BY-SA-licentie. Het systeem controleert HTTPS-adressen en omleidingen aan de hand van de toegestane wetenschappelijke hosts. Voeg zo nodig een instellingsrepository toe via `LITERATURE_PDF_HOSTS`. Achter een inlogpagina of bij een onopgeloste DOI blijft de publicatie op toegang wachten. Bij ontbrekende exemplaren probeert de dienst het na zeven dagen opnieuw, bij een tijdelijke storing na één uur, telkens tijdens de volgende cyclus. Elke worker vergrendelt één wachtrijregel tegelijk. De wachtrij blijft na een herstart behouden. [arXiv-licentie](https://info.arxiv.org/help/license/index.html) · [PMC distributie en licenties](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/) · [Unpaywall DOI-service](https://unpaywall.org/products/api)

Wanneer de catalogus relevante PDF-fragmenten vindt, kan hij een synthese maken. Elke uitspraak verwijst naar de bijbehorende passage en de pagina van het gearchiveerde bestand. De bronvermelding toont de gepubliceerde versie als die bekend is, of de SHA-256-controlesom van het bestand. Als de tekstgenerator niet beschikbaar is, toont de catalogus de gevonden fragmenten.

Zoek een onderwerp in de catalogus en open **Passages uit de wetenschappelijke PDF-bibliotheek**. Bij elk fragment vindt u de bronpagina en de gearchiveerde PDF. Controleer de studieopzet voordat u een model-studiekaart samenstelt. Zoekwoorden alleen onderbouwen geen annotatiemethode, prestatiemeting of externe validatie van een model. Een PDF zonder uitleesbare tekst krijgt `no_text`. Maak samen een back-up van de RustFS-bucket, PostgreSQL en Qdrant. Beheerders kunnen de voortgang in PostgreSQL volgen.

```sql
SELECT status, count(*) FROM kb.literature_watch GROUP BY status ORDER BY status;
SELECT pid, doi, license, sha256, indexed_at, last_error FROM kb.literature_watch ORDER BY seen_at DESC LIMIT 20;
```

<a id="workspace-knowledge-bases"></a>

## Persoonlijke, groeps- en gedeelde kennisbanken

Als een wijziging wordt geweigerd, blijft het instellingenpaneel open. Ga via de links in het foutenoverzicht naar de betreffende velden, verbeter ze en sla opnieuw op. De eerder opgeslagen toegangsrechten blijven gelden tijdens de correctie.

Kies bij **Onderzoeksbronnen** een formaat en klik op **Bronnen filteren** om de huidige teksten of PDF-edities te bekijken. Elke pagina toont maximaal 20 bronnen op titel. Bij gelijke titels bepaalt de document-ID de volgorde. De links naar de vorige en volgende pagina behouden het gekozen formaat. De lijst gebruikt titels, identificatienummers en PDF-versienummers. Stuur privévragen afzonderlijk via het zoekformulier. Het GOV.UK Design System beveelt links naar de vorige en volgende pagina aan voor het doorlopen van een reeks pagina’s. [GOV.UK Design System, Pagination](https://design-system.service.gov.uk/components/pagination/)

Meld u aan op het subdomein van uw ziekenhuis of team en open **Wetenschappelijke catalogus → Kennisbanken van de werkruimte**. Elk lid kan een kennisbank aanmaken met de zichtbaarheid **Persoonlijk** of **Groep**. Alleen de maker heeft toegang tot een persoonlijke kennisbank. Voor een groepskennisbank kiest de maker lezers uit de actieve leden van de werkruimte. Alleen de huidige eigenaar kan een kennisbank voor de **Hele werkruimte** aanmaken en beheren. Alle leden kunnen die lezen. Wie bij twee ziekenhuizen hoort, heeft in elk ziekenhuis eigen kennisbanken en toegangsrechten.

U kunt ook een PDF met doorzoekbare tekst (tot 24 MiB) uploaden naar een kennisbank van de werkruimte. Vervanging maakt een nieuwe versie aan. Zoekopdrachten gebruiken de huidige versie. Elke geciteerde zin verwijst naar de pagina in het versleutelde origineel. Eerdere citaten blijven hun oorspronkelijke versie openen zolang de lezer toegang heeft.

Klik naast een PDF-citaat op **Versiegegevens** om te zien of de geciteerde versie actueel of vervangen is. De versiegeschiedenis verwijst naar de beschikbare versies van die PDF in dezelfde kennisbank. Elke versie behoudt haar eigen link naar de geciteerde pagina en haar SHA-256-hash. Het overzicht gebruikt documentmetadata en laadt geen andere PDF’s. Deze aanpak past de W3C-aanbevelingen voor versieaanduidingen en versiegeschiedenis toe op bronnen in besloten werkruimten. [W3C-aanbeveling 7](https://www.w3.org/TR/dwbp/#VersioningInfo) · [W3C-aanbeveling 8](https://www.w3.org/TR/dwbp/#VersionHistory)

Wilt u een fragment uit de bronbeschrijving citeren, kopieer dan het adres van **Passage 2** via het linkmenu van de browser. Het fragment verwijst naar de passage in de geopende versie. Bij een PDF opent **PDF-pagina 5** de fysieke pagina die bij de extractie is vastgelegd. De eerste fysieke pagina telt als pagina 1. Bij ontbrekende paginagegevens verschijnt **PDF-pagina niet beschikbaar** en blijft de link naar de uitgelezen passage beschikbaar. Voor het openen van de gekopieerde link is toegang tot de kennisbank vereist. [RFC 3986, § 3.5](https://www.rfc-editor.org/rfc/rfc3986#section-3.5) · [RFC 8118, § 3](https://www.rfc-editor.org/rfc/rfc8118#section-3)

Voor een gegenereerde synthese binnen een kennisbank stelt u `WORKSPACE_SYNTHESIS_URL` in op de Ollama-server van de instelling en `WORKSPACE_SYNTHESIS_MODEL` op een model dat daar is geïnstalleerd. Het portaal gebruikt passages die de lezer mag openen. Met de standaardinstellingen of als het model niet beschikbaar is, toont het de geselecteerde zinnen met hun bron.

Hetzelfde model beoordeelt elke bewering aan de hand van de bijbehorende passage en bepaalt de taal van de bewering. Het portaal behoudt beweringen die het model in de gevraagde taal als onderbouwd beoordeelt. Als geen enkele bewering de controle doorstaat of de dienst uitvalt, toont het portaal de oorspronkelijke zinnen met hun bronnen.

1. Leg bij het aanmaken de naam en de zichtbaarheid vast. In een groepskennisbank kan de maker op elk moment lezers toevoegen of verwijderen via **Instellingen van de kennisbank → Lezers van de groep**. Na het opslaan gelden de nieuwe rechten zodra iemand de kennisbank opent, een bron raadpleegt of een zoekopdracht uitvoert.
2. Kies **Onderzoeksbron toevoegen** en voer een titel en onderzoekstekst in die u mag delen. Per bron zijn maximaal 16.000 tekens en 64 passages toegestaan. Kies een titel zonder identificerende gegevens. De envelop verbindt de onveranderlijke brontekst aan de tenant, kennisbank en document-UUID. De verificatie mislukt als de versleutelde tekst naar een andere kennisbank wordt verplaatst. PostgreSQL bewaart de versleutelde inhoud en bronmetadata. Configureer vóór het toevoegen van bronnen dezelfde instellingssleutels als voor medische objecten. [Versleuteling en controle van de handtekening](architecture.md#how-medical-records-are-encrypted-and-signed)
3. Stel een privévraag in de kennisbank of selecteer die kennisbank in de wetenschappelijke catalogus. Het portaal combineert via reciprocal rank fusion de rangschikkingen voor woorden, tekentrigrammen en, indien ingeschakeld, semantische overeenkomsten met BGE-M3. De lokale embeddingserver ontvangt de vraag of de titel en de te indexeren passage. Qdrant slaat vectoren met 1.024 dimensies op waarvan de coördinaten met de sleutel van de kennisbank zijn getransformeerd. Het antwoord citeert maximaal drie zinnen uit bronnen die de lezer mag openen.
4. Open een citaat om de brontekst te controleren. Voor het lezen van een bron en voor elke zoekopdracht controleert het portaal het actuele tenantlidmaatschap en het recht op toegang tot de kennisbank. Zodra de maker een bron intrekt, verdwijnt die uit de leesweergave, citaten en woordzoekresultaten. Bij uitval van Qdrant blijft zoeken op woorden mogelijk. Voer in het portaal `python manage.py sync_workspace_knowledge` uit om openstaande schrijfbewerkingen en verwijderingen in de vectorindex opnieuw te proberen. Gebruik na herstel van de privévectorcollectie `--rebuild`. Verwijder een lege kennisbank zodra de ingetrokken bronnen zijn verwerkt.

Groepslezers kunnen de kennisbank doorzoeken en geciteerde bronnen openen. De maker beheert de lezerslijst, voegt bronnen toe of trekt ze in en kan de toegang ook tijdens een sessie intrekken. Elke volgende aanvraag controleert de opgeslagen rechten, ook bij het openen van een rechtstreeks citaatadres. Bewerk de lezerslijst op het subdomein van het ziekenhuis of team dat de kennisbank bezit.

Schakel semantisch zoeken in privébronnen afzonderlijk in met `WORKSPACE_EMBEDDING_URL` op het portaal. Gebruik het interne adres van de institutionele Ollama-server waarop `bge-m3:567m` is geïnstalleerd. Pas de migraties toe en voer in het portaal `python manage.py sync_workspace_knowledge` uit om bestaande bronnen te indexeren en openstaande bewerkingen te hervatten. Bij een leeg adres blijven zoeken op woorden in PostgreSQL en op trigrammen in Qdrant actief. Bij uitval van Qdrant kan PostgreSQL nog steeds woordtreffers leveren.

Qdrant bewaart ondoorzichtige bron- en passage-ID’s, toegangsbereiken, met een sleutel afgeleide sparse trigramvectoren en, indien ingeschakeld, dichte BGE-M3-vectoren met coördinaten die per kennisbank worden getransformeerd. Bescherm de indexen als vertrouwelijke afgeleide gegevens. Gebruik bij herstel bij elkaar horende back-ups van de database, het sleutelregister en de vectoren. [Zoeken met toegangscontrole](../../website/workspace_search.py) · [Isolatie- en hersteltests met drie ziekenhuizen](../../website/test_workspace_knowledge.py)

In de bronnenlijst opent **Bron intrekken** een bevestigingspagina met de kennisbank en de titel. U trekt de geselecteerde tekstbron in of alle edities van de gekozen PDF-reeks in die kennisbank. Links naar de betrokken bronpagina’s, passages en PDF’s werken daarna niet meer. Kies **Annuleren** om met hetzelfde formaatfilter naar de vorige lijstpagina terug te keren of **Intrekking bevestigen** om door te gaan. Het portaal controleert de beheerrechten opnieuw bij de bevestiging. Deze stap volgt de W3C-richtlijn voor het verwijderen van opgeslagen gegevens. [WCAG 2.2, criterium 3.3.4](https://www.w3.org/WAI/WCAG22/Understanding/error-prevention-legal-financial-data.html)

<a id="how-retrieval-works"></a>

## Hoe de catalogus zoekt

Het [schema voor wetenschappelijk zoeken](architecture.md#scientific-search-and-evidence) toont welke lokale gegevensbronnen, publieke zoekagents en optionele lokale generator aan het antwoord bijdragen.

1. Een architectuurnaam verwijst direct naar de geïnstalleerde modelcatalogus. Voor een onderzoeksonderwerp rangschikt PostgreSQL titels en samenvattingen met volledige-tekstzoekopdrachten. Qdrant vergelijkt hetzelfde corpus via cosinusgelijkenis. Latente semantische indexering leert lokaal een basis met 64 dimensies, of minder bij een klein corpus. Daarvoor zijn geen toegangsgegevens voor een externe embeddingdienst nodig.
2. Als terminologie is geïnstalleerd, koppelt de zoekdienst genormaliseerde woordgroepen, synoniemen en codes aan OMOP. Neo4j volgt met een geparametriseerde Cypher-query een directe vermelding, een direct onderliggend SNOMED CT-concept of een actieve `Maps to`-relatie. Vervolgens koppelt de dienst de publicatie via het toegeschreven citaat aan een model. Het antwoord vermeldt de publicatie, bron- en doelcode, relatie en terminologieversie. Lees de context van een vermelding voordat u die als onderbouwing gebruikt.
3. Reciprocal rank fusion combineert de rangschikkingen uit tekst, vectoren en graaf. Bij een vraag over een specifiek concept maakt de graaf het lokale zoekpad controleerbaar. Een overzicht van thema’s in het volledige corpus zou een andere analyse vereisen. De huidige benchmark meet hoe goed de zoekdienst afzonderlijke onderzoeksvragen beantwoordt. [Microsoft GraphRAG-querymodi](https://microsoft.github.io/graphrag/query/overview/) · [Qdrant hybride zoekopdracht](https://qdrant.tech/documentation/search/hybrid-queries/)
4. Naast de catalogusagent werkt een afzonderlijke LangChain-agent voor elke ingeschakelde zoekdienst. Elke publieke agent kan een geslaagde zoekopdracht met nul treffers één keer verruimen. arXiv zoekt in de samenvatting en PubMed in titel en samenvatting. Per agent geldt een totale tijdslimiet van 16 seconden. De agent controleert of de opgeslagen studiekaarten overeenkomen met de goedgekeurde versie voor hetzelfde model en dezelfde publicatie. Ontbreken beoordeelde bevindingen, dan doorzoekt de catalogus de geselecteerde studies en geeft hij geverifieerde kaarten voorrang. Publieke vondsten staan per aanbieder met hun canonieke links vermeld.

Als een zoekdienst dezelfde publicatie-ID teruggeeft als de catalogus, markeert de broncontrole het overeenkomstige citaat. De markering laat zien hoe de publicatie is gevonden. De studiekaart beschrijft de onderzochte populatie en de resultaten die de aanbeveling onderbouwen. Een nieuw gevonden artikel kan pas meewegen nadat de koppeling aan een model is beoordeeld.

### Automatische agentkeuze

`/recommend` gebruikt standaard RAG en vermeldt de gekozen agent in `route`. Bij *Welke modellen voor poliepen met externe validatie en Dice?* raadpleegt KAG de catalogus en de ontologie. Elk gevraagd gegeven moet voor hetzelfde model in dezelfde beoordeelde studie staan. Een benoemde metriek vereist een geciteerde tabelcel.

Zodra `OLLAMA_URL` is ingesteld, gebruiken de RAG-synthese en CAG standaard het lokale model MedGemma 2 26B. De kennisdienst laadt het 26B-model bij het starten op de achtergrond en houdt het tussen aanvragen in het geheugen. Stel `OLLAMA_PRELOAD=0` in om het model op aanvraag te laden. Installeer het model in de Compose-werkplaats met `docker compose exec ollama ollama pull medgemma2:26b`. Voor een geïnstalleerd ziekenhuis volgt u de [instructies voor lokale inferentie](hospital-installation.md#local-inference). Met `OLLAMA_MODEL` kiest u een ander geïnstalleerd model. CAG kan vragen zoals *Vergelijk Dice en IoU* beantwoorden. Ollama hergebruikt de versiegebonden publieke gids over Dice, IoU, precisie en recall als promptprefix. Het portaal toont de geselecteerde bronpassages. `guide.cached_tokens` bevat het door Ollama gemelde aantal hergebruikte tokens, of `null`. Bij een storing of een ongeldige selectie keert de dienst terug naar RAG met de reden in `cag_status`. Zoeken zonder generatie, privébronnen en geblindeerde vergelijkingen behouden hun eigen zoekwijze. [Publieke gids](../../imaging/evidence/method-guide.json) · [Ollama-API](https://docs.ollama.com/api/generate)

Bij beperkt werkgeheugen op een CPU-host kan `OLLAMA_CPU_REPACK=0` het starten versnellen. Het 26B-model leest de gewichten via geheugenmapping en genereert één token als gereedheidscontrole. Het portaal stuurt `Prefer: respond-async`. Als vooraf laden is ingeschakeld, wacht elke aanvraag hoogstens één seconde op de rangschikking. De literatuurlijst blijft zichtbaar en volgende aanvragen gebruiken dezelfde berekening op openbare bronnen. Voor het rangschikken van de catalogus op de achtergrond geldt een limiet van 90 seconden. Voor synchrone API-clients blijft de limiet voor rangschikking 40 seconden. Als Ollama tijdens deze controle herstart, blijft het portaal na de eerste twee mislukte pogingen de status opvragen. Tussen pogingen zit drie seconden. Bij een derde opeenvolgende mislukking verschijnt `unavailable`.

Een algemene onderzoeksvraag zoals *ulcera bij coloscopie* volgt RAG. Als de doelgroep niet aan een beoordeelde onderzoekspopulatie kan worden gekoppeld, krijgt het model een beknopte lijst met openbare studiepopulaties of publicatietitels. De volledige referenties blijven beschikbaar. `no_selection` betekent dat het model geen onderbouwde keuze heeft gemaakt. `advice.status=insufficient_evidence` betekent dat de studiekaarten de geschiktheid voor de gevraagde doelgroep niet onderbouwen.

De tijdslimiet geldt per catalogusaanvraag. Bij `warming` verschijnt de beschikbare literatuurlijst meteen. Met JavaScript ingeschakeld controleert de browser via `/modeles/synthese/` of er een nieuw openbaar antwoord is. Het ondertekende token is aan de gebruiker en de instelling gebonden. Als de openbare resultaten al overeenkomen met wat u leest, bevestigt het portaal dat ze actueel zijn. Kies **Bijgewerkte resultaten tonen** om het nieuwe antwoord te lezen zodra het klaar is. Tot die tijd blijven geopende studiekaarten open. Privéresultaten blijven zichtbaar. Herhaal de zoekopdracht als JavaScript uitstaat of het token na 300 seconden verloopt. De tijd tussen de klik en de synthese omvat ook het laden van het model. De [instructies voor ziekenhuisbeheer](hospital-installation.md#local-inference) beschrijven installatie, diagnose en een herhaalbare koude test.

Als de zoekopdracht passages uit PDF-bestanden oplevert, kan een synchrone `POST /recommend` de synthese al in het eerste antwoord teruggeven, ook bij een koude start. Na het ophalen van de passages heeft de dienst in totaal 240 seconden om het model te laden, het antwoord te formuleren en elke bewering aan de geciteerde passage te toetsen.

<a id="verify-a-running-search"></a>

## Een zoekopdracht controleren

Meld u aan op het subdomein van een ziekenhuis en open de **Wetenschappelijke catalogus**. Kies **Segmentatie** en vul bij **Openbare zoektermen voor onderzoek** `polyp segmentation` in. Om het antwoord in de dienst zelf te bekijken, opent u een Python-shell met `docker compose -p aimer -f compose.knowledge.yaml exec knowledge python` en voert u het onderstaande voorbeeld uit.

```python
import httpx

query = {
    "q": "Which models could segment colorectal polyps on colonoscopy images?",
    "goal": "segmentation", "format": "2d", "annotations": "masks", "audience": "researcher",
    "lang": "en", "public_query": "polyp segmentation colonoscopy",
}
response = httpx.post("http://127.0.0.1:8010/recommend", json=query, timeout=httpx.Timeout(300, connect=5))
response.raise_for_status()
answer = response.json()
print({key: answer[key] for key in ("catalog_status", "vector_status", "graph_status", "generation_status")})
print([(source["source"], source["status"], len(source["publications"])) for source in answer["literature"]])
print(answer["advice"]["status"], [entry["model"] for entry in answer["advice"]["candidates"]])
```

| Responsveld | Interpretatie |
| --- | --- |
| `advice` | `candidates`, `provisional`, `needs_annotations` of `insufficient_evidence`, plus de follow-upvraag en geciteerde studies. |
| `catalog_status` | `ok` betekent dat PostgreSQL heeft geantwoord. Een geldige zoekopdracht kan nul modellen opleveren. |
| `vector_status` | `ready` betekent dat de vectorzoekopdracht is afgerond. `not_requested` is normaal bij een directe modelopvraag. Bij uitval van Qdrant behoudt de dienst de PostgreSQL-resultaten en beschikbare ontologiepaden. |
| `graph_status` | `ready` betekent dat de zoekdienst de gepubliceerde ontologie heeft doorlopen. Bij `no_match` bevatte de terminologie geen actieve term die overeenkwam. `pending`, `no_vocabulary` en `unavailable` geven verschillende bedrijfstoestanden aan. |
| `literature` | Elke geraadpleegde aanbieder meldt `ok`, `busy`, `unavailable` of `local_only`. Zoeken vanuit een privékennisbank gebruikt `literature_scope=local` en levert een lege lijst op. Een openbare zoekopdracht kan het standaardonderwerp voor de taak gebruiken. De lijst is leeg als live zoeken is uitgeschakeld of er geen aanbieder wordt geraadpleegd. |
| `generation_status` | `warming` betekent dat het model start of dat een rangschikking op de achtergrond loopt. Bij RAG betekent `applied` dat voor minstens één geselecteerd model een bijbehorende publicatie-ID is herkend. In `advice` ziet u welke studieonderbouwing de adviseur voor uw vraag heeft gevonden. Bij CAG betekent `applied` dat de geselecteerde gidsfragmenten geldige, unieke ID’s hebben en samen de gevraagde onderwerpen dekken. Bij een definitievraag moet elke gevraagde definitie zelf geselecteerd zijn. Het CAG-antwoord citeert de gids en kiest geen model. `no_selection` behoudt de literatuurlijst na een lege selectie. `disabled` betekent dat generatie is uitgeschakeld en `unavailable` dat de poging mislukte. `not_requested` geldt bij KAG en aanvragen zonder te rangschikken kandidaten. |

Een geblindeerde vergelijking en een benchmark vereisen alle gevraagde zoekmethoden. Bij uitval van Qdrant tijdens een thematische zoekopdracht maakt de dienst geen onvolledige vergelijking onder de naam van de volledige methode aan. Controleer de trace afzonderlijk in het geconfigureerde Langfuse-project. [Sporenconfiguratie](observabilite.md#langfuse-traces)

### De getoonde referenties exporteren

Met **Deze referenties downloaden (CSL-JSON)** slaat u de getoonde records van één openbare bron op. Importeer het bestand in een referentiebeheerder zoals Zotero. Het behoudt de precisie van datums, aangeleverde DOI’s, PubMed-identificaties en gemelde intrekkingen. Ontbrekende auteurs en datums worden weggelaten. Het bestand gebruikt het al getoonde antwoord en werkt ook zonder JavaScript. [CSL-JSON](https://github.com/citation-style-language/schema/blob/master/schemas/input/csl-data.json) · [Zotero](https://www.zotero.org/support/kb/importing_standardized_formats)

arXiv vermeldt de eerste indiening en de datum van de opgehaalde versie afzonderlijk. Als de bron een versie noemt, verwijzen het portaal en de export naar die versie. De export gebruikt de datum van de eerste indiening. Bij oudere antwoorden met een onduidelijke datum laat de export die datum weg. [arXiv API, § 3.3.2.1](https://info.arxiv.org/help/api/user-manual.html#3321-title-id-published-and-updated)

<a id="input-and-output-safeguards"></a>

## Beveiliging van invoer en uitvoer

Het portaal verstuurt een POST-verzoek met CSRF-bescherming. Vóór er tools of traces starten, controleert de kennisdienst de veldnamen, typen, lengten, genormaliseerde tekst en toegestane keuzes. Dubbele sleutels, te grote verzoeken en herkenbare identificatiegegevens zoals e-mailadressen worden geweigerd. Gebruik alleen onderzoekstermen. Patroonherkenning kan niet vaststellen of klinische vrije tekst volledig geanonimiseerd is.

Alleen woordgroepen die volledig uit goedgekeurde wetenschappelijke termen bestaan, gaan naar externe literatuurdiensten. Bij een onbekende term blijft de zoekopdracht lokaal, net als modelnamen en de waarde van `q`. Laat u de openbare trefwoorden leeg, dan gebruiken de actieve literatuuragents automatisch het vooraf ingestelde onderwerp van de gekozen taak. Er volgt geen afzonderlijke toestemmingsvraag. Stel voor offline gebruik `LITERATURE_LIVE=0` in. Bij RAG kiest de optionele generator model- en publicatie-ID’s uit de gevonden bronnen. Bij CAG kiest hij passage-ID’s uit de publieke gids. De server levert de tekst en de bijbehorende links. Langfuse registreert per stap de duur, aantallen, bronstatus en openbare ID’s.

<a id="study-evidence"></a>

## Onderbouwing uit studies

Open **Onderzoeksbewijs** onder een publicatie om de annotaties, populatie, gemelde meetwaarden en externe validatie voor precies dat model en die studie te bekijken. Elke bevinding verwijst naar een korte bronpassage, publicatieversie en PDF-pagina. Resultaten staan per model en per dataset vermeld. Het portaal vermeldt wanneer een relatie nog niet is beoordeeld of een veld ontbreekt. Een test op een ongeziene dataset onderbouwt alleen wat de bron voor die dataset beschrijft.

Open de beoordeelde studiekaart in de wetenschappelijke catalogus en volg de downloadlink. Het UTF-8-JSON-bestand bevat de Engelse bevindingen uit het register, de status van ontbrekende velden en de geciteerde passages met hun pagina’s. De meetwaarden behouden de precisie van de gepubliceerde tabel. De SHA-256-waarde in het downloadadres identificeert de export. De waarde `pdf_sha256` in het bestand identificeert de bron-pdf. Bewaar het bestand bij het onderzoeksprotocol om de citaten ook na een catalogusupdate te kunnen terugvinden.

Voeg voor een nieuwe studie de publicatieversie, paginaverwijzingen, korte bronpassages, het exacte catalogusmodel, de studie-ID en de vier velden toe aan `imaging/evidence/study-cards.json`. Gebruik `null` voor gegevens die ontbreken in de beoordeelde passages. Bouw de catalogus opnieuw met `python -m workshop_ml.catalog` in de kennisomgeving. PostgreSQL koppelt de kaart aan het model en de publicatie en neemt haar op in de catalogushash. De CVC-ColonDB-kaarten verwijzen bijvoorbeeld naar verschillende rijen voor U-Net en U-Net++. [PraNet, tabel 2](https://arxiv.org/pdf/2006.11392v4#page=7)

<a id="three-hospital-blinded-evaluation"></a>

## Geblindeerde beoordeling door drie ziekenhuizen

Open als beheerder **Geblindeerde beoordelingen van aanbevelingen** in Django, kies **Toevoegen**, vul onderzoekstermen en een taak in en selecteer drie verschillende ziekenhuizen. Het panel legt in één PostgreSQL-momentopname per methode maximaal drie kandidaten vast. De ene lijst gebruikt lokaal tekst- en vectorzoeken, de andere combineert zoeken in de graaf met de beoordeling van studieonderbouwing. Het panel bewaart de broneditie en beide lijsten. Live gevonden artikelen en rangschikkingen van de optionele generator blijven buiten deze vergelijking.

Leden openen op hun eigen subdomein de **Wetenschappelijke catalogus → Geblindeerde beoordelingen van aanbevelingen**. Elk ziekenhuis ziet A en B in een vaste, willekeurig gekozen volgorde. Over de drie toewijzingen komen beide volgorden voor. Beoordelaars zien modelnamen, studies en passages. Ze geven de relevantie en onderbouwing elk een score van 1 tot 5. Per panel mag elk ziekenhuis en elke beoordelaar één keer indienen. Na de derde inzending zien de deelnemende ziekenhuizen de methoden en de gemiddelde scores. Die scores geven het oordeel van de beoordelaars over de aanbevelingen weer.

Filter de uitnodigingen van uw ziekenhuis op status en doel. **Open voor beoordeling** toont de dossiers waarvoor uw ziekenhuis nog moet stemmen. Na indiening geeft **In afwachting van de andere ziekenhuizen** aan dat de stemming nog loopt. Bij de status **Resultaten beschikbaar** kunt u de vraag openen voor de gemiddelden, het doel, de openingsdatum van de beoordeling en de bronversie die toen is vastgelegd. Zo ziet u al in de uitnodigingenlijst welke actie mogelijk is. [Harley, Visibility of System Status, Nielsen Norman Group, 2018](https://www.nngroup.com/articles/visibility-system-status/)

Kies na de derde stem **Gemiddelde scores downloaden (CSV)**. Het bestand `aimer-evaluation-<UUID>.csv` bevat één rij per methode. `panel_id` identificeert de beoordeling, `method` bevat de vaste code `hybrid` of `multiagent` en `hospitals` vermeldt het aantal ingediende stembiljetten (3). `mean_relevance` en `mean_evidence` bevatten de gemiddelde scores voor relevantie en onderbouwing op een schaal van 1 tot 5, afgerond op twee decimalen. Alle ziekenhuizen ontvangen dezelfde UTF-8-gegevens met komma’s tussen kolommen en een decimale punt. De vrije vraagtekst, identiteiten en individuele scores blijven in het portaal om de overdracht tot de samengevoegde resultaten te beperken. De kopregel en rijen volgen het gedocumenteerde CSV-formaat. [RFC 4180, § 2](https://www.rfc-editor.org/rfc/rfc4180#section-2)

Kopieer `panel_id` uit het bestand naar **Beoordelings-ID (UUID)** in de uitnodigingenlijst en pas de filters toe. Een uitgenodigd ziekenhuis ziet de link naar zijn eigen stembiljet. De beoordelings-ID werkt samen met de filters voor status en doel. Alle drie de ziekenhuizen gebruiken dezelfde UUID voor deze beoordeling. [RFC 9562](https://www.rfc-editor.org/rfc/rfc9562)

<a id="import-a-licensed-athena-dump"></a>

## Een Athena-export onder licentie importeren

Gebruik een gelicentieerde Athena-export van de instelling die SNOMED CT bevat. Een bevoegde beheerder downloadt het ZIP-bestand naar afgeschermde opslag. De importeur leest het oorspronkelijke ZIP-bestand of een map met uitgepakte TSV-bestanden. Hij verwerkt vijf OMOP CDM 5.4-tabellen tijdens het inlezen: `VOCABULARY`, `CONCEPT`, `CONCEPT_SYNONYM`, `CONCEPT_RELATIONSHIP` en `CONCEPT_ANCESTOR`. Hij leest de kolomkoppen, controleert of een gedateerde, actieve SNOMED-editie aanwezig is, legt de versie en SHA-256-hash vast en bouwt in één PostgreSQL-transactie de verwijzingen in publieke artikelen opnieuw op. Bij een fout wordt de transactie teruggedraaid. Andere klinische of terminologietabellen vallen buiten dit zoekschema. De oorspronkelijke taal-ID’s blijven in `omop.concept_synonym`. De beschikbare talen hangen af van de export. [OHDSI CDM 5.4](https://ohdsi.github.io/CommonDataModel/cdm54.html) · [Athena](https://athena.ohdsi.org/) · [SNOMED-licentie](https://www.snomed.org/get-snomed)

Stel afzonderlijke waarden in voor `KNOWLEDGE_DB_PASSWORD`, `KNOWLEDGE_APP_PASSWORD`, `QDRANT_API_KEY` en `NEO4J_PASSWORD` in de implementatieomgeving. De kennisdiensten kunnen onafhankelijk van het portaal starten. Gebruik dezelfde Compose-projectnaam als u de volledige werkplaats start.

```sh
docker compose -p aimer -f compose.knowledge.yaml up -d --build knowledge-graph-index
```

De kennis-API, de graafindexeerder, PostgreSQL, Qdrant en Neo4j gebruiken het herstartbeleid `unless-stopped`. Controleer na een herstart van Docker hun status met `docker compose -p aimer -f compose.knowledge.yaml ps`. Herhaal de [controle met een zoekopdracht](#verify-a-running-search) om te bevestigen dat de gepubliceerde catalogus en ontologie beschikbaar zijn.

Stel voor de import van één archief `ATHENA_EXPORT_DIR` in op een bestaande map, bijvoorbeeld `D:/OMOP` op Windows. De importeur koppelt de map alleen-lezen aan, wacht op één stabiel ZIP-bestand met een leesbare centrale directory, controleert de invoer tijdens het inlezen en stopt na de import. Zet alleen de bedoelde ZIP in de map. Gebruik voor een volgende editie dezelfde opdracht met `--force-recreate athena-import`.

```sh
docker compose -p aimer -f compose.knowledge.yaml --profile vocabulary up -d athena-import
docker compose -p aimer -f compose.knowledge.yaml logs -f athena-import
```

Wilt u binnen de gekoppelde map een specifiek bestand of een uitgepakte directory kiezen, start dan de importeur rechtstreeks.

```sh
docker compose -p aimer -f compose.knowledge.yaml run --rm athena-import python -m workshop_ml.terminology /athena/vocabulary.zip
docker compose -p aimer -f compose.knowledge.yaml exec knowledge-postgres psql -U aimer_knowledge -c 'SELECT version, imported_at, fingerprint FROM kb.vocabulary_release'
```

Bewaar het archief en de databaseback-ups op een locatie die onder de licentie valt. Reserveer in het PostgreSQL-volume ruimte voor de ongecomprimeerde tabellen, indexen, het transactielogboek (WAL) en tijdelijke bestanden. De containerpoorten zijn intern. Gebruik bij een installatie over meerdere hosts een beschermd netwerk en versleutelde verbindingen. Voer voor een herbouw van de catalogus in de kenniscontainer `python -m workshop_ml.catalog` uit. Pas na het uploaden van de vectoren en het valideren van de metadata schakelt de dienst over op de nieuwe Qdrant-collectie. Lopende zoekopdrachten kunnen de oude collectie blijven lezen. Maak samen een back-up van PostgreSQL en Qdrant. Controleer de actieve collectienaam in `kb.catalog`, wacht totdat lopende leesopdrachten klaar zijn en verifieer de back-up voordat u verouderde of onvoltooide `aimer_papers_*`-collecties verwijdert.

<a id="neo4j-projection-and-recovery"></a>

## De Neo4j-projectie herstellen

De dienst `knowledge-graph-index` controleert elke minuut of de hashes van de catalogus en terminologie overeenkomen. Hij publiceert uitsluitend de graaf die het artikelcorpus nodig heeft. Modellen, publicaties en concepten hebben per editie eigen ID’s. `CITES` en `MENTIONS` verbinden de onderbouwing. `HAS_CHILD` en `MAPS_TO` laten de zoekdienst één relatie verder kijken. Bij elke zoekopdracht controleert de dienst de geldigheidsdatums van mappings en de status van concepten. PostgreSQL levert namen, de reikwijdte van citaten en versiegegevens.

```mermaid
flowchart LR
    Model["Model"] -->|CITES| Paper["Artikel"]
    Paper -->|MENTIONS| Concept["Begrip"]
    Parent["Bovenliggend begrip"] -->|HAS_CHILD| Concept
    Source["Bron"] -->|MAPS_TO| Concept
```

De dienst schrijft een nieuwe Neo4j-editie, controleert elke batch en publiceert dan de ID in `kb.graph_release`. Bij onderbreking blijft de vorige editie beschikbaar. De zoekdienst gebruikt een editie alleen als beide hashes overeenkomen. Zolang de projectie wacht of onbeschikbaar is, meldt de API `graph_status` en zoekt ze verder met PostgreSQL en Qdrant. Voor directe modelopvragingen is de graaf overbodig. Met `docker compose exec knowledge python -m workshop_ml.graph` kunt u onmiddellijk synchroniseren. Houd het Neo4j-volume privé. Na verlies kan het worden opgebouwd uit de herstelde PostgreSQL-catalogus en terminologie. Verwijder oude edities pas nadat lopende leesopdrachten zijn afgerond en `kb.graph_release` is gecontroleerd. [Neo4j Query API](https://neo4j.com/docs/query-api/current/query/)

<a id="compare-retrieval-over-time"></a>

## Zoekresultaten over de tijd vergelijken

De beeldvormings-CI publiceert `benchmark-recherche/run.json` per commit, met Recall@5, reciprocal rank, ID’s en responstijd per vraag, de corpushash en de terminologieversie. De integratiesuite gebruikt vijf openbaar beoordeelde bibliografische voorbeelden en drie synthetische terminologiecasussen voor synoniemen, hiërarchie en mappings. Gebruik voor klinisch onderzoek onafhankelijke en goedgekeurde beoordelingen per instelling. Met de volgende opdracht vanuit `imaging/` toetst u een geïnstalleerde catalogus met eigen JSON-casussen.

```sh
uv run --locked --extra rag python -m benchmarks.retrieval --cases benchmarks/retrieval_reference.json
```
Het artefact `benchmark-knowledge-routing` bestrijkt 12 scenario’s in het Engels, Frans, Nederlands en Duits, elk met drie herhalingen. Het controleert of de standaardroute RAG de bibliografie toont en zich bij onvoldoende bewijs onthoudt, of KAG kandidaten uit gekoppelde studies vindt en of CAG de juiste begrippen uit de gids citeert. Een tweede rapport controleert of vier gelijktijdige verzoeken de bibliografie behouden en samen één modelaanroep voor de rangschikking starten. PostgreSQL, Qdrant en Neo4j gebruiken geïsoleerde testgegevens. Gecontroleerde HTTP-antwoorden van Ollama maken de test reproduceerbaar. Meet de laad- en generatietijd op de hardware waarop het model draait.

<a id="updating-the-timm-bibliography"></a>

## De timm-bibliografie bijwerken

Als een pull request de timm-versie bijwerkt, voert u vanuit `imaging/` onderstaande opdrachten uit. Leg de bijgewerkte bronbestanden vast op dezelfde branch als de nieuwe versiekeuze en het lockbestand. De opdracht leest de bijbehorende versie van de oorspronkelijke documentatie, zoekt nieuwe arXiv-referenties op en bewaart geverifieerde uitgevers-DOI’s voor architecturen zoals TinyNeXt. CI bouwt de catalogus offline en controleert of elk geïnstalleerd model een citaat heeft.

```sh
uv sync --locked --extra rag --python 3.15.2
uv run --locked --extra rag python tools/refresh_literature.py --catalog-only
```
