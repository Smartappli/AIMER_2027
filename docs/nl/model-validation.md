<a id="research-model-release-and-practical-exercises"></a>

# Vrijgave van onderzoeksmodel en praktische oefeningen

[English](../model-validation.md) · [Français](../fr/model-validation.md) · **Nederlands** · [Deutsch](../de/model-validation.md)

Open **Praktische workshop** van de geauthentiseerde instelling header. Elk lid van de instelling kan een synthetische detectordrempel veranderen, gemiste objecten tellen, een model beoordelen op Alpha, Beta en Gamma, en longitudinale telfout vergelijken. De oefeningen maken gebruik van sessievooruitgang en creëren geen opleidingsbanen. De taalkiezer heeft betrekking op het Engels, Frans, Nederlands en Duits.

**Validatiegeschiedenis** in de imaging workshop toont de beoordelingen van een modeleigenaar, quarantaineredenen en JSON-LD kaarten. Een verandering in modelprofiel, ziekenhuis, apparaat of beleidsvertering start een andere vergelijkingsreeks. De rekenbenchmark meet afzonderlijk een gepinde synthetische dataset, checkpoint en protocol in CI, met opgeslagen historische statistieken en uitvoeringstijden [Telbenchmark](benchmark.md)

<a id="four-release-controls"></a>

## Vier bedieningselementen voor de vrijgave

| Controle | Bewijs en gevolg |
| --- | --- |
| Oorsprong opleiding | Komt overeen met de waargenomen image/annotation vingerafdruk, het werkelijke aantal monsters en het klasse histogram tegen het herziene manifest van de lokale steward. Controleer twee verschillende beoordelaars identiteiten en detecteer verschuivingen ten opzichte van het vorige histogram. Een afwijking is gebonden aan de exacte goedgekeurde vingerafdrukken. |
| Update integriteit en invloed | Vereist compatibele eindige tensors, vergelijk de relatieve L2-update met een vertrouwde basislijn en beperk het effectieve gemiddelde gewicht van elke instelling op de helft. Inheemse Flower updates zijn gebonden aan een opgenomen ziekenhuis en een unieke ronde uitdaging. |
| Onafhankelijke prestaties | Elk ziekenhuis beoordeelt de bevroren kandidaat en de referentie ervan op een apart ingeschreven holdout. Controleer op overlapping met lokale trainingspatiënten of beeldhashes. Meet dobbelsteen voor segmentering of matched recall en count MAE voor detectie, gesplitst per apparaat. |
| Geaggregeerde wederopbouw en toewijzing | Reconstrueren van het aggregaat uit goedgekeurde bijdragen en steekproeftellingen. Vergelijk tensorwaarden, bewaarde buffers en modelmetadata. Op een verdacht drie-ziekenhuistotaal, beoordelen alternatieven met elke bijdrage weggelaten. Ontbrekende diagnostiek laat het controlepunt niet los. |

Elke beoordelaar accepteert verzoeken om beoordeling met behulp van zijn eigen betrouwbaarheid. Opleiding van werknemers kan hun eigen uploads niet bevorderen. De release service bevriest de poging, verzamelt alle drie rapporten en rapporteert het besluit aan het portaal. Een in behandeling zijnde of in quarantaine geplaatst model kan niet worden gedownload als vrijgegeven artefact. Elke quarantaine wordt gehandhaafd in het lokale SQLite dagboek voor publicatie en opnieuw afgespeeld op het MLflow experiment `aimer/model-quality`. Voer het trackingprofiel van Compose of ingesteld MLFLOW_TRACKING_URI uit naar een erkende server. Houd het volume van de kwaliteitsaudit en volg de wachtrij. Een service outage laat de release in afwachting van de huurovereenkomst opnieuw kan worden aangevraagd.

<a id="poisoning-detection-tests"></a>

## Vergiftigingsdetectietests

Alpha, Beta en Gamma geven elk een pas terug, een veto of geen rapport. De test voor de integratie van het portaal bevat alle 27 combinaties via de introductie API. Eén combinatie geeft het controlepunt vrij. Zeven complete combinaties plaatsen het in quarantaine. De 19 combinaties met een ontbrekend rapport laten de release in afwachting. Een goedgekeurd besluit moet in overeenstemming zijn met de rapporten van het terrein. [Loslaten van API-tests](../../website/test_release.py)

| Wat de tests variëren | Wat ze verifiëren. |
| --- | --- |
| Trainingsannotaties en herkomst | Een herzien masker met identieke klassen telt vereist een nieuwe beoordeling in elk ziekenhuis. Bij de tests worden herhaalde beoordelaars, de klasse-druftdrempel en een ontheffing aan een bepaalde inventaris onderworpen. |
| Ingediende tensors en bijdragegewichten | Ongeldige tensors, monstertellingen, site identiteiten en ronde handtekeningen blokkeren promotie. Twee-site en drie-site voorbeelden controleren de effectieve dop op het gewicht van een ziekenhuis tegen de werkelijke gemiddelde tensor. |
| Onafhankelijke uitvallers | Een gedeeld beeld of patiënt, een gewijzigd referentiemasker en een lege holdout leiden tot duidelijke beoordelingsfouten. Segmentatie loopt oefening van de exacte dobbelsteen en update drempels. Een echte Ultralytics detector en een ongetrainde controleoefening terugroepen en op synthetische velden rekenen MAE |
| Geaggregeerde wederopbouw | Een veranderde bevroren integer buffer wordt gedetecteerd zelfs met identieke trainbare gewichten. Dubbele of ontbrekende bijdragen en niet-geverifieerde tellingen zijn gedekt. Wanneer een verlaten één-ziekenhuis-uit diagnose mislukt, is de oorspronkelijke quarantaine nog steeds van toepassing. |
| Mislukkingen en terugvordering | Een niet-beschikbare beoordelaar, onvolledige apparaatscores, een gewijzigd beleid of onbruikbaar numeriek bewijs verlaten levering in afwachting. Flower behoudt het laatste goedgekeurde model in geheugen en on-disk. De waarschuwingsdagboektests hebben betrekking op MLflow onderbrekingen, herhaling en deduplicatie. |
| Verdeling in elke studiemodus | Individuele training isoleert de geweigerde versie, opeenvolgende training stopt bij de afgewezen voorganger, en gefedereerde gemiddelde blokken downloaden en de volgende ronde in alle drie ziekenhuizen. |

Start de beeldvormingsscenario's van `imaging/` met `uv run --locked python -m unittest discover -s tests -p test_poisoning_detection.py`. Vanuit de root van de repository, `uv run --locked python manage.py test website.test_release website.test_studies` loopt de portal cases tegen PostgreSQL. De armaturen maken gebruik van synthetische beelden en ingeschreven onderzoeksdrempels. Er is een locatiespecifieke valideringsstudie nodig om de gevoeligheid en vals-positieve percentages van ziekenhuisgegevens te schatten. [Afbeeldingsscenario's](../../imaging/tests/test_poisoning_detection.py) · [Inheemse ronde- en ML-stroomtests](../../imaging/tests/test_model_review.py) · [Onderzoeksmodetests](../../website/test_studies.py)

<a id="enroll-a-policy"></a>

## Een beleid inschrijven

Monteer de privé-evaluatiemap van elke site apart van de trainingsgegevens. Bijvoorbeeld, een tellerstudie gebruikt `review/alpha/v1/count/policy.json`, met bijbehorende mappen voor Beta en Gamma. Segmentatieprofielen gebruiken `<decoder>-<encoder>`. Voeg een alleen-lezen locale vertrouwde detectorsjabloon toe als `count.pt` bij elke review mount en op de centrale referentiemount voor telleraggregatie. Voor inheemse Flower, schrijf `review/reference/segmentation.safetensors` in als het vertrouwde initiële model. Voorzien van unieke tokens uit het milieu voorbeeld. Gebruik TLS en verschillende identiteiten van de marktdeelnemers voor afzonderlijke instellingen.

Het beleid heeft deze vereiste gebieden. Zorgen voordat u een trainingsbaan inlevert en houd de policy en holdouts buiten de schrijfrechten van de trainer.

| Veld | Inhoud |
| --- | --- |
| basislijn, baseline_sha256 | Relatieve referentie-checkpointpad en SHA-256 geverifieerd door de lokale onderzoekssteward. |
| datasets | In kaart gebracht door de geregistreerde lokale dataset-slak, of `uploads` of `federation` voor hun overeenkomstige taken. Elke vermelding bevat versie, vingerafdruk, monsters, class_counts, previous_class_counts, beoordelaars, patiënten en image_hashes. Een uitdrukkelijk aanvaarde klasseverschuiving kan reviewed_drift gelijk zijn aan de goedgekeurde vingerafdruk. |
| uithoudingsvermogen | Records met pseudonieme patiënten- en apparaataliassen, afbeeldingen en image_sha256. Segmentatie voegt masker en mask_sha256. Detectie voegt vlakken toe met per-vlak arrays van klasse index en pixel-ruimte dozen [class,x0,y0,x1,y1]. |
| grenswaarden | Niet-negatieve grenzen voor class_shift, relative_update en de toegestane prestatieveranderingen (dice for segmentation, recall and mae for counting). Het onderzoeksteam moet deze waarden valideren en passende retentiematen vaststellen. |
| count_options | Facultatief vaste telparameters, met inbegrip van betrouwbaarheid, tegel, overlap_px en iou. Neem deze op met het goedgekeurde protocol. |
| `corroboration` | Optionele waarschuwingsdrempel voor een maat op de apart gehouden validatiegegevens. Bij `limits.dice` van 0,055 geeft `{"dice": 0.0275}` bijvoorbeeld een waarschuwing als de Dice-score met meer dan 0,0275 daalt. |

Als twee verschillende ziekenhuizen voor dezelfde kandidaat een achteruitgang van dezelfde maat melden, gaat het model in quarantaine. Meerdere scanners in één ziekenhuis tellen als één stem. Eén ziekenhuis dat zijn harde grens overschrijdt, blokkeert de vrijgave. Laat de drempels vóór de training in het studieprotocol van elke locatie goedkeuren. Het synthetische profiel verhoogt ook de grenzen voor veranderingen in de klassefrequentie en voor de norm van de modelupdate. Een verandering die alleen de oude grens overschrijdt, kan daardoor onopgemerkt blijven. Toets deze grenzen op onafhankelijk beoordeelde lokale gevallen.

Bij drie onafhankelijke ziekenhuizen aanvaardt het concordantieprofiel twee waarschuwingsdrempels voor dezelfde maat. Bij een harde Dice-grens van 0,06 blokkeert `{"dice": {"two_sites": 0.04, "three_sites": 0.02}}` het model als twee ziekenhuizen elk meer dan 0,04 verliezen of alle drie elk meer dan 0,02. Een verlies van meer dan 0,06 in één ziekenhuis blokkeert de vrijgave ook.

Gebruik dezelfde canonieke training inventaris implementatie als de trainer in `workshop_ml.quality_data`. Bekijk de werkelijke bevolking, labels en gegevensrechten onafhankelijk. Digests binden de beoordeelde inventaris aan de bytes gezien door training. De rookarmaturen illustreren een complete synthetische inschrijving voor beide modeltypes. Ophouden, identiteiten en ruwe beelden blijven bij de evaluerende instelling.

Het SHA-256 van elk vertrouwd Ultralytics model goedkeuren voordat het wordt geladen. Geef de geverifieerde samenvatting in COUNT_WEIGHTS_SHA256 of een alleen-lezen bestand met de naam `count.pt.sha256` naast `count.pt`. De lader controleert een prive-exemplaar voordat het wordt doorgegeven aan Ultralytics. Alleen de modelbewaarder van de instelling mag het goedgekeurde overzicht wijzigen. Gefedereerde deelnemers wisselen safetensors uit.

<a id="investigate-a-change-in-category-labels"></a>

<a id="study-poisoning-profiles"></a>

### De studieprofielen registreren

Vóór de goedkeuring van het startmodel legt de onderzoeksverantwoordelijke van elk ziekenhuis de ondersteunde profielen vast in het eigen bestand `policy.json`. De SHA-256-controlesom die bij het startmodel is opgeslagen, bindt alle rondes en geaggregeerde modellen aan die versie. Om later een profiel toe te voegen, registreert u een nieuwe beleidsversie en laat u een startmodel onder die versie goedkeuren.

Dit fragment toont beide profielen voor een synthetische segmentatiestudie met `limits.dice` gelijk aan 0,06. Bepaal de drempels aan de hand van onafhankelijke lokale validatiegegevens. Elk ziekenhuis bepaalt zijn eigen harde grenzen.

```json
{
  "poisoning_profiles": {
    "v2": {"dice": 0.03},
    "v3": {"dice": {"two_sites": 0.04, "three_sites": 0.02}}
  }
}
```

Voor tellingen heeft elk profiel regels nodig voor `recall` en `mae`. V2 gebruikt één drempel per maat. V3 gebruikt voor elke maat `two_sites` en `three_sites`. Elke waarschuwingsdrempel moet positief zijn en onder de bijbehorende harde grens liggen. De drempel voor drie ziekenhuizen moet lager zijn dan die voor twee ziekenhuizen.

Oudere studies behouden hun oorspronkelijke beleid. Een ziekenhuis kan het gekozen profiel bevestigen met het bestaande veld `corroboration` als de regels volledig overeenkomen met het profiel en de maten van het model. Als de sleutel `poisoning_profiles` aanwezig is, moet het gekozen profiel daarin staan. Een ontbrekend profiel, onverenigbare regels of een gewijzigde controlesom verhindert de vrijgave.

## Onderzoek naar een wijziging van de categorielabels

De drie-ziekenhuis benchmark rapporteert valse positieven op goedaardige case-mix veranderingen en gevoeligheid voor categorie frequentie en codering incidenten. Een prevalentieverandering kan echt zijn. Als beoordelaars een coderingsfout bevestigen tegen een onafhankelijk goedgekeurde labelmapping, de broncode corrigeren in een nieuwe datasetversie, opnieuw trainen vanaf het laatst goedgekeurde controlepunt en de drie-site beoordeling herhalen. Onopgeloste dubbelzinnigheid van het etiket blijft in quarantaine. [Meetprotocol en basislijn](benchmark.md#three-hospital-poisoning-detection)

<a id="explain-a-case-locally"></a>

## Een zaak lokaal uitleggen

In de beeldvormingsomgeving, lopen `python -m workshop_ml.explain reviewed.safetensors image.png annotation.png private-output --patch 0`. Gebruik een herzien binair segmentatiemodel en uitgelijnd beeld en masker. Het commando schrijft een voorgrond waarschijnlijkheidskaart, een getekende occlusion-sensibiliteitskaart en JSON met input-venstercoördinaten, checkpoint verteerbaarheid en gemeten waarden. Het meet de verandering in gemiddelde voorgrond waarschijnlijkheid binnen het geannoteerde gebied wanneer elke rastercel wordt vervangen door het per-kanaal gemiddelde. Rood duidt op een kansdaling en blauw op een toename. Waarden zijn afhankelijk van de ROI, verstoring en voorbewerking. Onderzoek verwervingsartefacten en valideer met domeinexperts. Een warmtekaart wijst geen causaal of diagnostisch verband aan.

Voor detectie worden in de privételling JSON de klasse, het vertrouwen en het aangrenzende vak van elke instantie vastgelegd in bron-vlakpixels. Controleer het geannoteerde veld naast de voorgestelde detecties en controleer vals positief en gemiste objecten. Houd case-level beelden, kaarten en geëxporteerde rapporten in de goedgekeurde omgeving van de instelling.

Voor de indeling van het gehele beeld, de synthetische timm benchmark accepteert `--explain-case N` voor een genummerd veld met uitgehouden velden 0–17. Het registreert de oorspronkelijke voorspelde klasse, waarschijnlijkheid, referentieklasse en evaluatie vingerafdruk. Elke occlusiecel meet de verandering in waarschijnlijkheid voor dezelfde oorspronkelijke klasse, zelfs als een andere klasse de nieuwe voorspelling wordt. Lees de getekende kaart samen met het oorspronkelijke veld en numerieke waarden. Deze uitleg geldt momenteel voor de benchmarkklassering [Reproduceren van de twee runs](benchmark.md#compare-training-augmentation-and-explain-a-prediction)

[Versleutelde aggregatie en sleutelbeheer door drie ziekenhuizen](secure-aggregation.md).
