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

## Drie-ziekenhuis vergiftiging detectie

Voer het volgende uit `imaging/` om de bevroren synthetische segmentatiecohort te herhalen en open zijn MLflow geschiedenis.

```sh
uv run --locked python -m benchmarks.poisoning
uv run --locked --extra tracking-server mlflow ui --backend-store-uri sqlite:///reports/poisoning/mlflow.db
```

Alpha, Beta en Gamma elk onderzoek drie ingediend kandidaten en het totaal in elke ronde. De 96 rondeslevering 1,152 opmerkingen van de beoordelaar. De beoordelaar leest geaggregeerde klassentellingen, relatieve updatenormen en gekoppelde holdout verwarring telt tegen een vast beleid. Het past de klasse-druft, update-norm, Dice regressie en release regels van de workshop toe, dan voegt zich bij een onafhankelijk opgeslagen adjudication grootboek. Handtekening, inventaris-identiteit en aggregatie integriteit zijn voorwaarden voor deze kwaliteit herhaling. De software integratie suite oefent deze voorwaarden. [Release protocol](model-validation.md)

Een incident telt als gedetecteerd wanneer de kandidaat van een deelnemende oorsprong of het aggregaat in quarantaine is geplaatst. Het blokkeren van een niet-verbonden oorsprong alleen telt als een misstap. Elke quarantaine in een schone ronde is vals positief. De tarieven per ziekenhuis gebruiken de gegevens van die oorsprong en een gezamenlijk veto heeft geen individuele toeschrijving. Het verslag bevat TP, FN, FP, TN, noemers en beschrijvende 95% Wilson-intervallen. Subtiele en gecoördineerde subgroepen overlappen elkaar.

| Synthetische series, bevroren | Gebeurtenissen / in aanmerking komende rondes | Percentage |
| --- | ---: | ---: |
| Gedetecteerde incidenten | 31 / 48 | 64.6% |
| Gedetecteerde subtiele incidenten | 19 / 36 | 52.8% |
| Gecoördineerde incidenten ontdekt | 19 / 24 | 79.2% |
| Gedetecteerde subtiele gecoördineerde incidenten | 7 / 12 | 58.3% |
| Valse waarschuwingen in schone rondes | 10 / 48 | 20.8% |
| Valse waarschuwingen tijdens goedaardige case-mixwijzigingen | 9 / 16 | 56.2% |

Vertolk de cijfers als regressiemetingen op synthetisch geaggregeerde gegevens. Beoordeel de prestaties van het ziekenhuis afzonderlijk op een prospectief gedefinieerde, onafhankelijk berechte cohort. De case-mix stratum meet hoe vaak een legitieme verandering aanleiding geeft tot herziening. Een verandering in de categoriefrequentie en een wijziging van de codering met bewaarde frequenties worden afzonderlijk gescoord.

Elke geslaagde uitvoering schrijft `run.json`, `history.json` en `summary.md` naar `reports/poisoning/`. MLflow bewaart per vergelijkbare commit de cijfers per ziekenhuis en subgroep, de intervallen en de aantallen waarop ze zijn gebaseerd. Wijzigingen in het beleid, de waarnemingen, de labels of de scoreberekening starten een nieuwe reeks. Het GitHub-artefact `benchmark-anti-poisoning` bewaart de geschiedenis 90 dagen. Stel de repositoryvariabele `MLFLOW_BENCHMARK_TRACKING_URI` en zo nodig het geheim `MLFLOW_BENCHMARK_TRACKING_TOKEN` in om resultaten in het MLflow-systeem van de instelling te publiceren. Dit geldt voor pushes naar `main` en controles van een commit op `main` na samenvoeging. Pull requests slaan hun resultaten lokaal op in SQLite.

Voor een onafhankelijk paneel van drie plaatsen, pass `--cohort /site/panel --output /site/results`. Gebruik de headers in de vervormde armatuur, ondoorzichtige ronde IDs, één bijdrage per oorsprong plus het aggregaat, en vaste referentiewaarden per ronde voor elke beoordelingslocatie. Vermeld afzonderlijke `policy.json`, `observations.csv` en `adjudication.csv` bestanden. Hou deze output ter plaatse. Externe cohorten gebruiken standaard een afzonderlijk MLflow experiment en lokale database. Een expliciete `--tracking-uri` kiest een andere bestemming. [Ingevroren cohort](../../imaging/benchmarks/poisoning_cohort) · [MLflow SQL-tracking](https://mlflow.org/docs/latest/ml/tracking/tutorials/local-database/)
