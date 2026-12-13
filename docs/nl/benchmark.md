<a id="longitudinal-imaging-benchmarks"></a>

# Prestaties van beeldmodellen vergelijken over de tijd

[English](../benchmark.md) · [Français](../fr/benchmark.md) · **Nederlands** · [Deutsch](../de/benchmark.md)

De PDF-benchmark meet hoe goed de artikelbibliotheek gepubliceerde meetwaarden terugvindt in digitale en gescande pagina’s. [Vergelijking van PDFium en Docling](pdf-extraction.md)

Leg de antwoorden vast en laat twee lezers ze onafhankelijk beoordelen. De [lokale controle van bronverwijzingen](../plans/decisions-atelier.fr.md) maakt onderscheid tussen de onderbouwing van een uitspraak en de bijdrage van elke aangehaalde passage. Ontbrekende beoordelingen, uitspraken zonder bron en onbeantwoorde vragen blijven zichtbaar. Bewaar de formulieren lokaal.

De benchmarks draaien offline op de CPU met synthetische beelden en de vastgelegde bibliotheekversies. Bij classificatie krijgt het hele beeld één klasse. Bij segmentatie voorspelt het model welke pixels tot de voorgrond behoren. De telproef controleert hoeveel objecten de detector vindt. De lokalisatieproef meet hoe nauwkeurig de voorspelde kaders overeenkomen met de annotaties. U kunt de classificatieproef vanaf de opdrachtregel uitvoeren. De proef draait ook in CI. In het portaal staan de classificatiemodellen in de wetenschappelijke catalogus. [Van beeld tot resultaat](architecture.md#from-an-image-to-a-result)

<a id="segmentation-and-classification"></a>

## Segmentatie en classificatie

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json
```

Elke uitvoering traint op 24 gegenereerde beeldvelden en evalueert op 18 andere velden, zes per klasse (lege achtergrond, cel en marker). De twee reeksen gebruiken verschillende startwaarden voor de toevalsgenerator. De maskers zijn afgeleid van de vormannotaties. Beide taken gebruiken Albumentations om beelden en maskers voor te bewerken. Voor segmentatie traint de benchmark het SMP U-Net van de werkplaats met een timm ResNet18-encoder. Voor beeldclassificatie traint hij een timm ResNet18 met groepsnormalisatie en drie uitgangen. Beide starten met reproduceerbare beginwaarden en trainen vijf epochen op één CPU-thread. De 18 evaluatievelden blijven buiten de training.

| Maatstaf | Vastgelegde synthetische referentie | Grens ten opzichte van de referentie en de vorige vergelijkbare commit |
| --- | ---: | --- |
| Gemiddelde Dice / IoU voor de voorgrond van niet-lege referentiemaskers | 0,9494 / 0,9040 | Maximale absolute daling van respectievelijk 0,04 en 0,05 |
| Aandeel lege referentiebeelden waarin het model voorgrond voorspelt | 0 / 6 | Elke toename laat de test falen |
| Nauwkeurigheid voor het hele beeld / gebalanceerde nauwkeurigheid / macro-F1 | 1,0 / 1,0 / 1,0 | Maximale absolute daling van 0,04 per maatstaf |

Gebalanceerde nauwkeurigheid is de gemiddelde recall over de klassen. Macro-F1 geeft elke klasse evenveel gewicht en daalt als het model een klasse nooit voorspelt. In de verwarringsmatrix staan de werkelijke klassen in de rijen en de voorspelde klassen in de kolommen, in de volgorde `empty`, `cell`, `marker`. Deze kleine synthetische taken meten het effect van softwarewijzigingen. Voor medische prestaties is een onafhankelijke evaluatie in de beoogde populatie nodig.

Het Actions-artefact `benchmark-segmentation-classification` bevat `run.json`, `comparison.json`, `history.json` en `summary.md` uit `reports/segmentation-classification/`. Het vermeldt de commit, softwareversies, hardware, hashes van de gegevensverdeling en trainingsinstellingen. Na het opwarmen rapporteert de benchmark de inferentietijd voor een volledige batch, zowel de losse metingen als de mediaan en p95. Vergelijk tijden op gelijkwaardige hardware. Een gewijzigde evaluatieset of trainingsconfiguratie vereist een nieuw beoordeelde referentie. Met `--history path/to/history.json` kunt u de vergelijking in de tijd herhalen. [Vastgelegde referentie](../../imaging/benchmarks/vision_reference.json)

<a id="compare-training-augmentation-and-explain-a-prediction"></a>

### Data-augmentatie vergelijken en een voorspelling verklaren

Voer de twee opdrachten vanuit `imaging/` uit op dezelfde commit. De eerste is de controleproef. De tweede gebruikt een apart beheerde referentie en schrijft de resultaten naar `augmentation/`.

```sh
uv run --locked python -m benchmarks.vision --baseline benchmarks/vision_reference.json --explain-case 1
uv run --locked python -m benchmarks.vision --augmentation --control reports/segmentation-classification/run.json --baseline benchmarks/augmentation_reference.json --explain-case 1
```

De tweede proef past op elk trainingsveld één reproduceerbare verplaatsing van maximaal 8% toe, eventueel met aangepaste helderheid en contrast. Beeld en masker ondergaan dezelfde ruimtelijke transformatie. Voor maskers gebruikt de proef naaste-buurinterpolatie. Beide proeven gebruiken dezelfde oorspronkelijke casussen, testbeelden, klasselabels, initialisatie en hetzelfde aantal epochen. CI bewaart beide meetreeksen en het verschil in kwaliteit per paar. Op de synthetische referentie steeg Dice van 0,9494 naar 0,9510 en IoU van 0,9040 naar 0,9067. Beide classificatoren herkenden alle 18 velden correct. Toepassing op patiëntbeelden vereist een afzonderlijke evaluatie met klinisch passende transformaties. [Referentie met augmentatie](../../imaging/benchmarks/augmentation_reference.json) · [Trainingstransformaties](../../imaging/workshop_ml/training.py)

Elk `run.json` vermeldt precision, sensitiviteit en specificiteit over alle pixels samen. Voor elke beeldklasse rapporteert het bestand daarnaast precision, sensitiviteit, specificiteit, F1 en het aantal voorbeelden. Zonder voorspellingen voor een klasse is de precision nul. Bij de berekening van specificiteit voor één klasse gelden alle andere klassen als negatief. Lees deze scores samen met de verwarringsmatrix. De mediane batchtijd na opwarming levert de doorvoer in velden per seconde op. Naast de modelkwaliteit vindt u metingen voor CPU, RAM en het tijdelijke bestandssysteem. [Definities van resourcegebruik](observabilite.md#worker-resources-and-network-traffic)

Met `--explain-case 1` kiest u het tweede veld uit de apart gehouden evaluatieset. In `class-explanation/` vindt u het veld, de occlusiekaart en de gemeten kansveranderingen voor de oorspronkelijk voorspelde klasse. [De occlusiekaart interpreteren](model-validation.md#explain-a-case-locally)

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

## De openbare referentiemeting herhalen

```sh
cd imaging
uv sync --locked --python 3.15.2
uv run --locked python -m benchmarks.count --baseline benchmarks/reference.json
```

De acht beeldvelden bevatten samen 18 geannoteerde vormen in twee klassen. De reeks omvat een leeg veld, aangrenzende objecten en overlappende tegels. Een kleine Ultralytics-detector is op andere synthetische beelden getraind. De testbeelden, annotaties, architectuur, vastgelegde safetensors-gewichten en referentie staan onder versiebeheer. Na het opwarmen meet de benchmark standaard vijf CPU-uitvoeringen. U kunt `--repeats` en `--threads` aanpassen.

| Maatstaf | Definitie |
| --- | --- |
| MAE | Gemiddelde absolute afwijking tussen het voorspelde en het geannoteerde aantal per veld |
| MAE per klasse en macro-MAE | Eerst de fout per klasse over alle velden, daarna het gemiddelde over de klassen |
| RMSE en aandeel exacte tellingen | Wortel uit de gemiddelde kwadratische telfout en het aandeel velden met precies het juiste totaal, inclusief lege velden |
| Systematische afwijking per klasse | Gemiddeld verschil tussen de voorspelde telling en de referentietelling, met behoud van het teken |
| Precision, recall, FP en FN | Een-op-eenkoppeling binnen dezelfde klasse, in aflopende volgorde van betrouwbaarheid, bij een IoU van de begrenzingskaders van minstens 0,5 |
| Mediane responstijd en p95 | Tijd voor inlezen, inferentie, ontdubbelen en wegschrijven van een volledige batch nadat het model is geladen en opgewarmd |

De vastgelegde referentiemeting vond alle 18 objecten en gaf één fout-positieve detectie. In zeven van de acht velden klopte de telling precies. De MAE bedroeg **0,125 object per veld** en de RMSE **0,354**. Een gemist object en een fout-positieve detectie kunnen elkaar in het totaal opheffen. Controleer daarom beide soorten fouten. [Referentiemeting voor tellingen](../../imaging/benchmarks/reference.json)

<a id="read-the-history"></a>

## De meetgeschiedenis interpreteren

De workflow voor beeldvorming draait bij pushes en pull requests. Per benchmark zoekt hij op de referentiebranch naar een `history.json` met eerdere meetpunten. Hij begint met maximaal de 60 recentste geslaagde uitvoeringen op die branch. Binnen dat venster controleert hij hoogstens de zes recentste uitvoeringen die door een push of handmatig zijn gestart. Per artefact gebruikt hij het eerste bruikbare bestand uit die selectie. Ontbreekt het bij al deze uitvoeringen, dan begint de meetreeks opnieuw met de geteste commit en blijft de vastgelegde referentie beschikbaar voor vergelijking. Dit kan ook gebeuren als een oudere uitvoering nog een bruikbaar artefact heeft. GitHub bewaart `benchmark-comptage` 90 dagen.

| Bestand onder `reports/benchmark/` | Inhoud |
| --- | --- |
| `run.json` | Resultaten per klasse, afzonderlijke tijdmetingen, versies, CPU, aantal threads, commit, UTC-tijd en hashes van gegevens en gewichten |
| `comparison.json` | Verschillen ten opzichte van een vergelijkbare eerdere commit en de vastgelegde referentie |
| `history.json` | Historische meetpunten, ontdubbeld per commit en protocol |
| `summary.md` | Leesbaar overzicht van resultaten en regressies |

```sh
uv run --locked python -m benchmarks.count --history reports/benchmark/history.json --baseline benchmarks/reference.json
```

De beelden, gewichten, resolutie, tegeloverlap en drempels moeten gelijk zijn voor een kwaliteitsvergelijking. De test faalt als MAE of RMSE meer dan 0,125 stijgt, het aandeel exacte tellingen meer dan 0,125 daalt of precision of recall meer dan 0,03 daalt. Voor oudere meetpunten tellen de destijds geregistreerde maatstaven mee. Genereer en beoordeel het protocol opnieuw als de referentie verandert. Vergelijk tijden op gelijkwaardige machines met hetzelfde besturingssysteem en aantal threads. De belasting van gedeelde runners kan de meting beïnvloeden.

<a id="evaluate-a-private-dataset"></a>

## Een privédataset evalueren

Annoteer de casussen onafhankelijk van de modelvoorspellingen. Geef de klassen op in de volgorde van het checkpoint. Gebruik voor begrenzingskaders de oorspronkelijke beeldcoördinaten met een exclusieve rechter- en ondergrens. Elk kader heeft de vorm `[class, left, top, right, bottom]`. Een 2D-beeld heeft één beeldvlak.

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

Bewaar de privéresultaten bij de instelling. Gebruik voor hetzelfde protocol de eerdere `run.json` als referentie. Vergelijkt u twee checkpoints, evalueer ze dan op dezelfde apart gehouden casussen en noteer de gewijzigde hash. Verdeel de gegevens per patiënt en rapporteer de resultaten per ziekenhuis om verschillen tussen instellingen te kunnen onderzoeken. [Metrics Reloaded](https://doi.org/10.1038/s41592-023-02151-z)

<a id="regenerate-the-synthetic-checkpoint"></a>

## Het model voor de synthetische test opnieuw trainen

Voer vanuit `imaging/` de opdracht `uv run --locked python benchmarks/train_fixture.py` uit. Met startwaarde 274 genereert het script 96 trainingsvelden en 24 validatievelden. Het traint de compacte detector gedurende 80 epochen en overschrijft de synthetische modelgewichten in `benchmarks/`. Begin na een wijziging van de gewichten een nieuwe meetreeks.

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

V3 spoorde in 10 van de 20 reeksen minder incidenten op dan V2, in 3 evenveel en in 7 meer. V3 gaf in 15 reeksen minder valse alarmen, in 3 evenveel en in 2 meer.

De tabel **Paired changes across panels** toont voor elke gesimuleerde reeks het percentage van V3 min dat van V2. Een positief verschil bij detectie betekent meer opgespoorde incidenten. Een negatief verschil bij valse alarmen betekent dat minder schone rondes zijn gemeld. Elke evalueerbare reeks telt één keer mee voor de mediaan en voor het aantal lagere, gelijke of hogere percentages. Reeksen zonder evalueerbare rondes tellen voor die uitkomst niet mee. Het gepoolde verschil weegt elke reeks naar haar aantal evalueerbare rondes. Het minimum en maximum beschrijven de waargenomen reeksen. Opeenvolgende startwaarden hergebruiken een toevalsstroom voor verschillende onderdelen van de simulatie. De spreiding heeft daarom een beschrijvende betekenis. De verschillen per startwaarde staan in `run.json` onder `panel_deltas_pp`. Zie voor de interpretatie van herhaalde simulaties [Morris, White en Crowther (2019)](https://doi.org/10.1002/sim.8086). [NumPy over overlappende toevalsstromen](https://numpy.org/doc/stable/reference/random/parallel.html#sequence-of-integer-seeds)
