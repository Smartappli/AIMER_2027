<a id="longitudinal-imaging-benchmarks"></a>

# Benchmarks voor longitudinale weergave

[English](../benchmark.md) · [Français](../fr/benchmark.md) · **Nederlands** · [Deutsch](../de/benchmark.md)

Voor de artikelbibliotheek vergelijkt de PDF extractiebenchmark het herstel van gepubliceerde metrieken uit native en gescande pagina's. [Evaluatie van pdf- en docling-systemen](pdf-extraction.md)

De beeldvorming workflow meet drie verschillende voorspellingen op synthetische data. Segmentatie voorspelt een voorgrondmasker, classificatie wijst één label toe aan een hele afbeelding en tellen lokaliseert individuele objecten. Alle drie lopen op CPU met de vergrendelde beeldafhankelijkheden en werken offline. Het classificatieexperiment loopt vanaf de commandoregel en CI. Het portaal biedt classificatiemodellen in zijn wetenschappelijke catalogus. [Werkplaatsarchitectuur](architecture.md#from-an-image-to-a-result)

<a id="segmentation-and-classification"></a>

## Segmentatie en classificatie

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json
```

Elke runtrein op 24 gegenereerde velden en evalueert 18 afzonderlijke velden, zes elk voor lege achtergrond, een cel en een marker. Aparte zaden genereren de twee sets. De maskers komen van de vorm annotaties. Beide taken maken gebruik van de voorbewerking Albumentations image/mask van de werkplaats. De segmentatiebenchmark traint de workshop SMP U-Net met een timm ResNet18 encoder. De volledige beeldklasser traint een timm ResNet18 met groepsnormalisatie en drie uitgangen. Beide starten vanaf gezaaid gewichten, lopen vijf tijdperken op een CPU draad en gebruiken de uitgehouden velden alleen voor evaluatie.

| Wat de score vangt | Synthetische referentie, bevroren | Poort tegen de referentie en de vorige vergelijkbare commit |
| --- | ---: | --- |
| Gemiddelde voorgrond Dice / IoU over niet-lege referentiemaskers | 0.9494 / 0.9040 | Maximale absolute daling van 0.04 / 0.05 |
| Fraction van lege referentieafbeeldingen met elke voorspelde voorgrond | 0 / 6 | Elke verhoging mislukt |
| Volledige beeldnauwkeurigheid / evenwichtige nauwkeurigheid / macro-F1 | 1.0 / 1.0 / 1.0 | Maximale absolute daling van 0.04 voor elke |

Gebalanceerde nauwkeurigheidsgemiddelden per klasse terugroepen. Macro-F1 geeft elke klasse gelijk gewicht en straft een onvoorspelbare klasse. In de verwarringsmatrix worden werkelijke klassen per rij en voorspelde klassen per kolom in volgorde `empty`, `cell` `marker` genoemd. Deze kleine synthetische taken maken software wijzigingen meetbaar. Beoordeel de medische prestaties afzonderlijk bij een onafhankelijke doelgroep.

Het `benchmark-segmentation-classification` actie-artefact bevat `run.json`, `comparison.json`, `history.json` en `summary.md` van `reports/segmentation-classification/`. Het registreert de commit, softwareversies, hardware, gedeelde vingerafdrukken en trainingsrecept. Timings dekken volledige batch gevolgtrekking na warming-up, met mediane, p95 en individuele monsters. Vergelijk de timings op bijpassende hardware. Een andere evaluatie vingerafdruk of recept vereist een herziene referentie. Pas `--history path/to/history.json` om een longitudinale vergelijking te reproduceren [Referentie bevroren](../../imaging/benchmarks/vision_reference.json)

<a id="compare-training-augmentation-and-explain-a-prediction"></a>

### Vergelijk trainingsvergroting en leg een voorspelling uit

Voer beide commando's van `imaging/` uit op dezelfde commit. De eerste is de controle. De tweede maakt gebruik van een afzonderlijk geversieerde referentie en schrijft de resultaten onder `augmentation/`.

```sh
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json --explain-case 1
uv run --locked python -m benchmarks.vision --augmentation --control reports/segmentation-classification/run.json --baseline benchmarks/augmentation_reference.json --explain-case 1
```

De behandeling is van toepassing op één gezaadte trainingsweergave per veld met een vertaling tot 8% plus optionele helderheid en contrastveranderingen. Het beeld en het masker delen dezelfde ruimtelijke transformatie. Maskers gebruiken de dichtstbijzijnde buur interpolatie. De originele gevallen, hold-out beelden, klasse labels, initialisatie en tijdperk aantal zijn identiek tussen de armen. CI behoudt zowel de geschiedenis als de gepaarde verandering in de kwaliteitscores. Op basis van de synthetische referentie verhuisde dobbelsteen van 0.9494 naar 0.9510 en IoU van 0.9040 naar 0.9067. Beide classificatoren die zijn geëtiketteerd 18 van 18 velden correct. De prestaties van een patiëntenpopulatie moeten afzonderlijk worden geëvalueerd met klinisch geschikte transformaties. [Aangepaste verwijzing](../../imaging/benchmarks/augmentation_reference.json) · [Opleidingstransformaties](../../imaging/workshop_ml/training.py)

Elke `run.json` omvat gepoolde precisie, gevoeligheid en specificiteit van de pixels en precisie, gevoeligheid, specificiteit, F1 en ondersteuning voor elke klasseringsklasse. Precisie wordt geregistreerd als nul wanneer een klasse geen voorspellingen heeft. De specificiteit per klasse gebruikt alle andere klassen als negatieven. Controleer de verwarringsmatrix naast deze scores. De verwarmde mediane batchtijd geeft doorvoer in velden per seconde. CPU RAM en metingen van het tijdelijke bestandssysteem worden naast de modelkwaliteit geregistreerd [Definitie van hulpbronnen](observabilite.md#worker-resources-and-network-traffic)

`--explain-case 1` selecteert het tweede uitgehouden veld. De `class-explanation/` directory bevat het veld, de occlusiekaart en de gemeten kansveranderingen voor de oorspronkelijke voorspelde klasse [Hoe de uitleg te interpreteren](model-validation.md#explain-a-case-locally)

<a id="low-contrast-images-and-tiled-object-localization"></a>

## Beelden met laag contrast en objectlokalisatie met overlappende tegels

Bij elk pull request voert de imagingworkflow twee extra CPU-benchmarks met synthetische beelden uit. De opgeslagen referenties beschrijven deze testgegevens. Klinische prestaties vereisen een afzonderlijke evaluatie.

`benchmark-low-contrast` traint een ResNet-18 voor classificatie en een U-Net voor segmentatie op 24 beeldvelden. Bij 18 aparte testvelden, zes per klasse, wordt het contrast rond middengrijs teruggebracht tot 60%. Het rapport bevat de verwarringsmatrix, macro-F1 en de multiklasse-Brierscore voor classificatie, en Dice, IoU en de F1-score voor contouren met één pixel tolerantie voor segmentatie. Naast de bestaande kwaliteitscontroles faalt de CI als de Brierscore meer dan 0,05 stijgt of de F1-score voor contouren meer dan 0,05 daalt.

`benchmark-localization` evalueert de vastgelegde YOLO-detector op acht beeldvelden met in totaal 18 geannoteerde objecten, waaronder één leeg veld. Tegels van 128 pixels overlappen met 64 pixels. Precisie en recall worden bij IoU 0,50 en 0,75 afzonderlijk berekend met een-op-eenkoppelingen binnen dezelfde klasse. Het rapport toont de gemiddelde IoU en de gemiddelde afstand tussen middelpunten voor koppelingen bij 0,50, plus de gemiddelde absolute telfout voor velden met nul, één tot twee, of minstens drie objecten. De CI tolereert een daling van 0,05 in precisie of recall bij 0,75, een daling van 0,03 in gemiddelde IoU, een stijging van 0,5 pixel in afstand tussen middelpunten en een stijging van 0,5 in telfout per dichtheidsgroep.

Voor beelden met laag contrast komt de standaardreferentie van de AMD EPYC-runner van GitHub. Het referentiebestand bevat ook de meting op het Intel-werkstation. Voor historische vergelijkingen moeten de CPU-configuratie en bibliotheekversies overeenkomen, omdat het opnieuw trainen van U-Net op een andere processor de contouren kan veranderen.

Voer de opdrachten uit vanuit `imaging/`. GitHub Actions bewaart de rapporten en hun geschiedenis 90 dagen. De looptijden dienen ter informatie.

```bash
uv run --locked --extra rag python -m benchmarks.vision --low-contrast --baseline benchmarks/contrast_reference.json
uv run --locked --extra rag python -m benchmarks.count --localization --overlap 64 --baseline benchmarks/localization_reference.json --output reports/imaging-challenges/localization
```

<a id="reproduce-the-public-baseline"></a>

## De publieke basislijn herproduceren

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.count --baseline benchmarks/reference.json
```

Acht velden bevatten 18 geannoteerde vormen in twee klassen, waaronder een leeg veld, aangrenzende voorwerpen en overlappende tegels. Een kleine Ultralytics detector werd getraind op afzonderlijke synthetische beelden. De armaturen, annotaties, architectuur, bevroren safetensors gewichten en basislijnen zijn vervormd. De CPU run maakt gebruik van een opwarming gevolgd door vijf gemeten pasjes standaard. Verandering `--repeats` en `--threads` indien nodig.

| Metrisch | Definitie |
| --- | --- |
| MAE | Gemiddeld absoluut verschil tussen voorspelde en geannoteerde aantallen per veld |
| Per klasse MAE en macro-MAE | Fout voor elke klasse over velden, dan het gemiddelde tussen de klassen |
| RMSE en exacte tellingspercentage | Root mean kwadraat count error en fractie van velden met een exact correct totaal, inclusief lege velden |
| Vooroordeel per klasse | Gemiddeld ondertekend verschil tussen voorspelde en referentietellingen |
| Precisie, terugroepen FP en FN | Een-op-een, zelfde klasse matching in aflopende betrouwbaarheidsvolgorde met vak IoU van ten minste 0.5 |
| Mediane en p95 latentie | Volledige batch gelezen, gevolgtrekkingen, deduplicatie en output tijd na het inladen en opwarmen van model |

De versioned counting baseline vond alle 18 objecten en één fout positief. Zeven van de acht velden hebben de exacte telling, de MAE is **0.125 objecten per veld** en de RMSE is **0.354**. Correcte totale aantallen kunnen een gemist object en een vals positief verbergen, dus inspecteer beide. [Ingevroren telreferentie](../../imaging/benchmarks/reference.json)

<a id="read-the-history"></a>

## Lees de geschiedenis

De beeldvorming workflow draait op pushes en trek verzoeken. Het importeert de nieuwste beschikbare succesvolle branchegeschiedenis bij baseline, voegt de geteste commit toe en behoudt het `benchmark-comptage` artefact voor 90 dagen. Elk nieuw artefact draagt vorige punten naar voren. Als eerdere artefacten zijn verlopen, levert de vervormde referentie de basislijn.

| Bestand onder `reports/benchmark/` | Inhoud |
| --- | --- |
| `run.json` | Per klasse resultaten, ruwe timings, versies, CPU, threads, commit, UTC tijd en data/weight hashes |
| `comparison.json` | Veranderingen ten opzichte van een vergelijkbare eerdere commit en de bevroren baseline |
| `history.json` | Historische punten gededupliceerd door commit en protocol |
| `summary.md` | Voor de mens leesbare resultaten en regressies |

```sh
uv run --locked python -m benchmarks.count --history reports/benchmark/history.json --baseline benchmarks/reference.json
```

Kwaliteitsvergelijkingen vereisen identieke beelden, gewichten, resolutie, tegeloverlap en drempels. Een verhoging van MAE of RMSE groter dan 0.125, een exacte daling van het aantal metingen hoger dan 0.125, of een precisie- of terugroepdaling groter dan 0.03, gaat de poort uit. Eerdere geschiedenis inzendingen dragen bij aan de statistieken die ze hebben geregistreerd. Het wijzigen van de verwijzing vereist doelbewust regenereren en herzien van het protocol. Voor tijdsvergelijkingen zijn vergelijkbare machines, besturingssystemen en draadtellingen nodig. Gedeelde-runner belasting kan van invloed zijn op de timings.

<a id="evaluate-a-private-dataset"></a>

## Een privédataset evalueren

Annoteer zaken onafhankelijk van gevolgtrekkingen. Lijst klassen in de volgorde van checkpoint Elke doos is `[class, left, top, right, bottom]`. Een 2D-afbeelding heeft één vlak.

```json
{
  "classes": ["cell", "marker"],
  "cases": [
    {"image": "field.png", "planes": [[[0, 12, 14, 30, 32], [1, 50, 42, 64, 56]]]}
  ]
}
```

```sh
uv run --locked python -m benchmarks.count --weights /site/count.pt --manifest /site/evaluation/manifest.json --tile 640 --overlap 128 --output /site/reports/counting
```

Houd privé-uitgangen ter plaatse. Gebruik een vorige `run.json` als basis voor hetzelfde protocol. Om verschillende controlepunten te vergelijken, evalueren zowel op dezelfde hold-out gevallen en de gewijzigde vingerafdruk registreren. Splitsing door patiënt en rapporteer ziekenhuisspecifieke resultaten om verschillen tussen locaties te onderzoeken. [Metrics herladen](https://doi.org/10.1038/s41592-023-02151-z)

<a id="regenerate-the-synthetic-checkpoint"></a>

## Het synthetische controlepunt regenereren

Vanaf `imaging/`, lopen `uv run --locked python benchmarks/train_fixture.py`. Met zaad 274 creëert het 96 trainingsvelden en 24 validatievelden, traint de compacte detector voor 80 tijdperken en herschrijft het synthetische gewicht in `benchmarks/`. Start een nieuwe meetreeks wanneer de gewichten veranderen.

<a id="three-hospital-poisoning-detection"></a>

## Modelvergiftiging opsporen in drie ziekenhuizen

Alpha, Beta en Gamma beoordelen elk de drie ingediende modellen en het samengevoegde model met hun eigen apart gehouden validatiegegevens. Elke reeks bevat 48 gesimuleerde incidenten en 48 schone rondes. V1 en V2 krijgen binnen elke reeks dezelfde aantallen per klasse, normen van de modelupdates en validatiemetingen. De benchmark raadpleegt de opgeslagen referentiebeoordelingen nadat de detector beslist heeft.

In V1 kan één ziekenhuis een kandidaat blokkeren als het een harde grens overschrijdt. Dat veto blijft gelden in V2. V2 blokkeert dezelfde kandidaat ook wanneer minstens twee ziekenhuizen onafhankelijk een kleinere verslechtering van dezelfde maat vaststellen. Twee scanners binnen één ziekenhuis leveren één stem op. Het alternatieve benchmarkprofiel gebruikt voor verschuivingen in klassefrequenties 1,5 keer de oude grens en voor de norm van de modelupdate 1,25 keer de oude grens. De harde Dice-grenzen blijven gelden. Door alleen de stemming toe te voegen en alle oude grenzen te behouden, worden in de historische reeks 38 van de 48 incidenten gedetecteerd en krijgen 11 van de 48 schone rondes een vals alarm.

| Maat | Historisch V1 | Historisch V2 | Herhaling V1 | Herhaling V2 |
| --- | ---: | ---: | ---: | ---: |
| Gedetecteerde incidenten | 31 / 48 | 36 / 48 | 32 / 48 | 41 / 48 |
| Gedetecteerde subtiele incidenten | 19 / 36 | 24 / 36 | 20 / 36 | 29 / 36 |
| Gedetecteerde gecoördineerde incidenten | 19 / 24 | 20 / 24 | 18 / 24 | 22 / 24 |
| Valse alarmen in schone rondes | 10 / 48 | 8 / 48 | 5 / 48 | 1 / 48 |

Een incident telt als gedetecteerd als het model van een betrokken ziekenhuis of het samengevoegde model in quarantaine gaat. Als alleen een ander ziekenhuis wordt geblokkeerd, geldt het incident als gemist. Elke quarantaine tijdens een schone ronde is een vals alarm. Subtiele en gecoördineerde incidenten kunnen overlappen. Bij de herhaling maakt dezelfde generator nieuwe waarnemingen met startwaarde `20270413`. Klinische prestaties moeten afzonderlijk worden getoetst met onafhankelijk beoordeelde ziekenhuisgegevens.

Voer beide beleidsprofielen uit vanuit `imaging/` en open daarna de gedeelde MLflow-database.

```sh
uv run --locked python -m benchmarks.poisoning --policy benchmarks/poisoning_cohort/policy.json --output reports/poisoning/v1 --tracking-uri sqlite:///poisoning-comparison.sqlite
uv run --locked python -m benchmarks.poisoning --policy benchmarks/poisoning_cohort/policy-corroborated.json --output reports/poisoning/v2 --compare-baseline reports/poisoning/v1/run.json --tracking-uri sqlite:///poisoning-comparison.sqlite
uv run --locked --extra tracking-server mlflow ui --backend-store-uri sqlite:///poisoning-comparison.sqlite
```

Voeg voor de herhaling `--replication-seed 20270413` toe aan **beide** benchmarkopdrachten. Gebruik `reports/poisoning/replication/v1` en `reports/poisoning/replication/v2` als uitvoermappen en geef het nieuwe V1-bestand `run.json` mee aan `--compare-baseline`.

Open het experiment `aimer/benchmark/poisoning` in MLflow. De V2-run bewaart de ID van de V1-run, aantallen per ziekenhuis en subgroep, percentages, Wilson-intervallen van 95% en gepaarde verschillen. De JSON- en Markdown-rapporten staan in de gekozen uitvoermap. De CI bewaart het artefact `benchmark-anti-poisoning` 90 dagen. Stel de repositoryvariabele `MLFLOW_BENCHMARK_TRACKING_URI` en zo nodig het geheim `MLFLOW_BENCHMARK_TRACKING_TOKEN` in om resultaten van `main` naar het MLflow-systeem van de instelling te sturen.

Gebruik voor een onafhankelijk beoordeelde reeks `--cohort /site/panel --output /site/results` met afzonderlijke bestanden voor `policy.json`, `observations.csv` en `adjudication.csv`. Volg de kolomnamen in de voorbeelden. Bewaar de resultaten binnen de instelling. Externe cohorten gebruiken een apart MLflow-experiment. [Voorbeeldbestanden](../../imaging/benchmarks/poisoning_cohort) · [Controles voor vrijgave](model-validation.md)

### Twintig gepaarde herhalingen

In elk van 20 nieuwe synthetische reeksen (startwaarden 937100 tot en met 937119) beoordeelden de drie beleidsprofielen dezelfde waarnemingen. V3 hanteert dezelfde harde grenzen als V2. Voor dezelfde kandidaat moet de Dice-score in twee ziekenhuizen met meer dan twee derde van de plaatselijke grens dalen, of in alle drie met meer dan een derde.

| Uitkomst | Historisch V1 | Benchmarkstandaard V2 | Optioneel V3 |
| --- | ---: | ---: | ---: |
| Gedetecteerde incidenten | 591 / 960 (61,6%) | 719 / 960 (74,9%) | 700 / 960 (72,9%) |
| Gedetecteerde subtiele incidenten | 364 / 720 (50,6%) | 483 / 720 (67,1%) | 465 / 720 (64,6%) |
| Gedetecteerde gecoördineerde incidenten | 378 / 480 (78,8%) | 414 / 480 (86,3%) | 409 / 480 (85,2%) |
| Gedetecteerde subtiele én gecoördineerde incidenten | 151 / 240 (62,9%) | 178 / 240 (74,2%) | 174 / 240 (72,5%) |
| Valse alarmen in schone rondes | 142 / 960 (14,8%) | 118 / 960 (12,3%) | 84 / 960 (8,8%) |
| Valse alarmen bij onschuldige veranderingen in de patiëntenpopulatie | 124 / 320 (38,8%) | 87 / 320 (27,2%) | 70 / 320 (21,9%) |

V3 geeft 34 valse alarmen minder dan V2 en detecteert 19 incidenten minder, waaronder 18 subtiele incidenten. V2 blijft de standaard voor de synthetische benchmark. Elk ziekenhuis kiest en registreert zelf het beleid voor een studie. Voer vanuit `imaging/` de onderstaande opdracht uit om de vergelijking te herhalen en open daarna het experiment `aimer/benchmark/poisoning-replications` in MLflow.

```sh
uv run --locked python -m benchmarks.poisoning_replications --first-seed 937100 --replications 20 --tracking-uri sqlite:///poisoning-comparison.sqlite
```
