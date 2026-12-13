<a id="research-model-release-and-practical-exercises"></a>

# Onderzoeksmodellen beoordelen en vrijgeven

[English](../model-validation.md) · [Français](../fr/model-validation.md) · **Nederlands** · [Deutsch](../de/model-validation.md)

Open vanuit de kopbalk van uw instelling de **Oefenworkshop**. Elk lid kan de detectiedrempel op synthetische beelden aanpassen, gemiste objecten tellen, een model voor Alpha, Beta en Gamma beoordelen en de telfout in de tijd vergelijken. De oefeningen bewaren de voortgang in uw sessie en maken geen trainingstaken aan. U kunt Engels, Frans, Nederlands of Duits kiezen.

Kies in de eerste oefening 50% en werk de detecties bij. Bekijk welke symbolen een kader hebben. Open **Precisie en sensitiviteit vergelijken** en herhaal de oefening met 60%. Welke detectie verdwijnt? De precisie geeft aan welk deel van de detecties juist is. De sensitiviteit geeft aan welk deel van de geannoteerde objecten is gedetecteerd.

Maak in de volgende twee oefeningen eerst een keuze en controleer daarna de berekening. Vergelijk de verandering per ziekenhuis met het gemiddelde waarin elk ziekenhuis even zwaar meetelt. Overschrijdt een van de ziekenhuizen de grens? Controleer voor de telling eerst het protocol en deel dan de totale absolute fout door het aantal beelden. Met een ander protocol kunt u in deze oefening geen verbetering ten opzichte van A aantonen.

Onder **Validatiegeschiedenis** ziet de modeleigenaar de beoordelingen, quarantaineredenen en JSON-LD-kaarten. Bij een ander modelprofiel, ziekenhuis, apparaat of andere beleidshash begint een nieuwe vergelijkingsreeks. In CI meet een afzonderlijke telbenchmark de prestaties op een vaste synthetische dataset, met een vast checkpoint en protocol. De historische meetwaarden en doorlooptijden blijven bewaard. [Telbenchmark](benchmark.md)

Elke meting verwijst naar de JSON-LD-kaart van de run. **Kandidaat min referentie** vergelijkt twee meetwaarden uit dezelfde beoordeling. **Kandidaat min vorige kandidaat** verwijst naar de voorafgaande run met een kandidaatwaarde in dezelfde reeks. De aanmaaktijd van de taak bepaalt de volgorde. Bij gelijke tijdstippen bepaalt de taak-ID de volgorde. Een ontbrekende meting verschijnt als niet beschikbaar. Een ontbrekende of ongeldige beleidshash sluit een meting uit van historische vergelijkingen. Verschillen staan in de oorspronkelijke eenheid. Een stijging van de Dice-score van 0,80 naar 0,85 bedraagt bijvoorbeeld 0,05.

De JSON-LD-kaart toont de instellingen die bij de taak zijn opgeslagen. Voor lokale of gefedereerde segmentatie vermeldt de kaart de encoder, decoder en het ingestelde aantal lokale epochs. Voor detectortraining vermeldt ze het ingestelde aantal epochs. Aggregatie en het tellen van instanties via inferentie zijn afzonderlijke bewerkingen zonder lokale training. Bij ingeschakelde MLflow-tracking volgen het veld `operation` en de trainingsparameters hetzelfde onderscheid. Om te bepalen hoeveel van de aangevraagde epochs zijn voltooid, zijn gegevens over de uitvoering nodig. CLAIM-item 25 vraagt om een beschrijving van de trainingsprocedure en de hyperparameters. [CLAIM 2024, item 25](https://rsna.github.io/claim/item-25.html)

Voor elke kandidaat toont de validatiegeschiedenis welke ziekenhuizen een waarschuwing op de onafhankelijke validatieset meldden, voor welke metriek en hoeveel stemmen de regel vereist. Elk ziekenhuis telt één keer per metriek en regel, ook als meerdere apparaten de drempel overschrijden. Twee stemmen zijn dus onvoldoende voor een regel die er drie vereist. Een afzonderlijke reden die door één ziekenhuis is gemeld, kan de vrijgave ook blokkeren. De JSON-LD-kaart bewaart de redencodes per locatie en bevat `holdout_warnings` wanneer het rapport dat veld levert. Zonder dit veld in een ouder rapport kan de stem van elke locatie niet worden gereconstrueerd. De geschiedenis en de vrijgavebeslissing gebruiken dezelfde telfunctie zodat de eigenaar de beslissing kan controleren. MEASURE 2.8 in het AI RMF Playbook van NIST beveelt aan risico’s rond transparantie en verantwoording te documenteren. De stemdrempels komen uit het vrijgavebeleid van het project. [NIST AI RMF Playbook, MEASURE 2.8](https://airc.nist.gov/airmf-resources/playbook/measure/)

In de validatiegeschiedenis kan de eigenaar na het lezen van de rapporten **Quarantaine in behandeling nemen** kiezen. Het portaal bewaart wie de quarantaine als eerste in behandeling nam en wanneer. Het model blijft geblokkeerd. Controleer de redenen en de gegevensversie met de betrokken instellingen voordat u een gecorrigeerd model opnieuw onafhankelijk laat beoordelen. Het vastleggen van deze stap volgt de NIST-aanbeveling voor het documenteren van een onderzoek. [NIST SP 800-61 Rev. 3, RS.AN-06](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf)

Elke kaart in de validatiegeschiedenis toont wanneer de taak is aangemaakt en wanneer het portaal het eerste beoordelingsbesluit heeft vastgelegd. In JSON-LD geeft `dateCreated` op het hoogste niveau de aanmaaktijd van de taak aan. Het beoordelingsdocument in `subjectOf` heeft een eigen `dateCreated`, omdat Schema.org deze eigenschap aan de creatie van een werk koppelt. Bij herhaalde inzending van hetzelfde rapport blijft de oorspronkelijke tijd behouden. Bij oudere rapporten toont het portaal dat de tijd onbekend is en laat het de datum van het beoordelingsdocument in de export weg. Bij elk tijdstip staat de tijdzone. [Schema.org, dateCreated](https://schema.org/dateCreated) · [Schema.org, DigitalDocument](https://schema.org/DigitalDocument)

<a id="four-release-controls"></a>

## Vier controles vóór vrijgave

| Controle | Bewijs en gevolg |
| --- | --- |
| Herkomst van de training | Vergelijk de hash van beelden en annotaties, het werkelijke aantal voorbeelden en de klasseverdeling met het lokaal beoordeelde manifest. Controleer of twee verschillende personen hebben beoordeeld en of de klasseverdeling is verschoven. Een goedgekeurde afwijking geldt alleen voor de exacte hash van die inventaris. |
| Integriteit en invloed van een update | Vereis compatibele tensoren met eindige waarden. Vergelijk de relatieve L2-norm van de update met een vertrouwde referentie. Elke instelling mag voor maximaal de helft meewegen in het gemiddelde. Een native Flower-update hoort bij één geregistreerd ziekenhuis en een unieke rondeverificatie. |
| Onafhankelijke prestaties | Elk ziekenhuis toetst het vastgezette kandidaat- en referentiemodel op een eigen geregistreerde evaluatieset. Controleer via patiënt-ID’s en beeldhashes op overlap met de lokale training. Meet per apparaat Dice voor segmentatie of recall van gekoppelde detecties en MAE van de tellingen. |
| Reconstructie en herleiding van het gemiddelde | Bereken het gezamenlijke model opnieuw uit de goedgekeurde bijdragen en aantallen. Vergelijk tensorwaarden, bewaarde buffers en modelmetadata. Bij een verdacht gemiddelde van drie ziekenhuizen wordt telkens één bijdrage weggelaten en het resultaat opnieuw beoordeeld. Bij ontbrekende diagnostiek blijft het checkpoint geblokkeerd. |

Elke beoordelingsdienst gebruikt eigen toegangsgegevens. Een trainingsworker kan zijn eigen upload niet vrijgeven. De vrijgavedienst zet de uitvoerpoging vast, verzamelt de drie rapporten en meldt de beslissing aan het portaal. Zolang een model wacht op beoordeling of in quarantaine staat, blijven verdere training en downloaden als vrijgegeven model geblokkeerd. De dienst schrijft elke quarantaine vóór publicatie naar het lokale SQLite-logboek en levert de melding aan het MLflow-experiment `aimer/model-quality`. Activeer het trackingprofiel van Compose of laat `MLFLOW_TRACKING_URI` naar een toegestane server verwijzen. Bewaar het volume `quality-audit` en volg de wachtrij. Bij een storing blijft de vrijgave openstaan totdat een nieuwe taaklease kan worden verkregen.

<a id="poisoning-detection-tests"></a>

## Tests voor modelvergiftiging

Alpha, Beta en Gamma leveren elk een goedkeuring, een veto of geen rapport. De portaaltest doorloopt alle 27 combinaties via de vrijgave-API. Eén combinatie geeft het checkpoint vrij. Zeven volledige combinaties leiden tot quarantaine. Bij de overige 19 ontbreekt een rapport en blijft de beoordeling open. Een goedkeuring moet overeenkomen met de drie rapporten. [Loslaten van API-tests](../../website/test_release.py)

| Onderdeel van de test | Verwacht gedrag |
| --- | --- |
| Trainingsannotaties en herkomst | Een gewijzigd masker vraagt bij elk ziekenhuis om een nieuwe beoordeling, ook als de aantallen per klasse gelijk blijven. De tests controleren dubbele beoordelaars, de drempel voor verschuiving in de klasseverdeling en de koppeling van een uitzondering aan één inventaris. |
| Tensoren en bijdragegewichten | Ongeldige tensoren, aantallen, instellings-ID’s of rondehandtekeningen blokkeren de vrijgave. Voorbeelden met twee en drie instellingen toetsen het maximale gewicht van een ziekenhuis aan de werkelijk gemiddelde tensor. |
| Onafhankelijke evaluatiesets | Een gedeeld beeld of een gedeelde patiënt, een gewijzigd referentiemasker en een lege evaluatieset geven elk een eigen fout. Segmentatietests toetsen de exacte Dice- en updatedrempels. Een echte Ultralytics-detector en een ongetraind controlemodel toetsen recall en tel-MAE op synthetische velden. |
| Reconstructie van het gemiddelde | Een gewijzigde bevroren integerbuffer wordt herkend, ook als de trainbare gewichten gelijk zijn. De tests omvatten dubbele of ontbrekende deelnemers en ongeverifieerde aantallen. Als de controle waarbij één ziekenhuis wordt weggelaten mislukt, blijft de quarantaine gelden. |
| Storingen en herstel | Bij een onbereikbare beoordelaar, onvolledige apparaatscores, gewijzigd beleid of onbruikbare meetwaarden blijft de vrijgave open. Flower behoudt het laatste goedgekeurde model in het geheugen en op schijf. De logboektests omvatten uitval van MLflow, opnieuw verzenden en ontdubbelen. |
| Verdeling per trainingsvorm | Bij individuele training blijft de afgewezen versie geïsoleerd. Opeenvolgende training stopt bij de afgewezen voorganger. Federatief middelen blokkeert de download en volgende ronde voor de drie ziekenhuizen. |

Voer de beeldvormingstests vanuit `imaging/` uit met `uv run --locked python -m unittest discover -s tests -p test_poisoning_detection.py`. Voer voor de portaaltests met PostgreSQL vanuit de hoofdmap van de repository `uv run --locked python manage.py test website.test_release website.test_studies` uit. Deze tests gebruiken synthetische beelden en vooraf geregistreerde onderzoeksdrempels. De sensitiviteit en het percentage valse alarmen voor ziekenhuisgegevens vereisen een afzonderlijke validatiestudie per instelling. [Beeldvormingstests](../../imaging/tests/test_poisoning_detection.py) · [Tests voor native rondes en MLflow](../../imaging/tests/test_model_review.py) · [Tests per trainingsvorm](../../website/test_studies.py)

<a id="enroll-a-policy"></a>

## Het beoordelingsbeleid registreren

Koppel voor elke instelling een afgeschermde beoordelingsmap aan die losstaat van de trainingsgegevens. Voor tellingen gebruikt Alpha bijvoorbeeld `review/alpha/v1/count/policy.json`, met overeenkomstige mappen voor Beta en Gamma. Segmentatieprofielen gebruiken `<decoder>-<encoder>`. Koppel bij elke beoordelingsdienst en de centrale referentie voor middeling een alleen-lezen vertrouwde detector aan als `count.pt`. Registreer voor native Flower `review/reference/segmentation.safetensors` als vertrouwd startmodel. Stel unieke tokens in volgens het voorbeeldbestand. Gebruik TLS en afzonderlijke beheerdersidentiteiten per instelling.

Vul onderstaande beleidsvelden in voordat u een trainingstaak indient. Geef de trainer geen schrijfrechten op het beleid of de evaluatiesets.

| Veld | Inhoud |
| --- | --- |
| `baseline`, `baseline_sha256` | Relatief pad van het referentiecheckpoint en de SHA-256-hash die de lokale onderzoeksverantwoordelijke heeft gecontroleerd. |
| `datasets` | Koppeling per geregistreerde lokale datasetnaam, of `uploads` en `federation` voor de overeenkomstige taken. Elke vermelding bevat `version`, `fingerprint`, `samples`, `class_counts`, `previous_class_counts`, `reviewers`, `patients` en `image_hashes`. Een uitdrukkelijk goedgekeurde verschuiving kan `reviewed_drift` bevatten met de goedgekeurde hash. |
| `holdout` | Records met pseudonieme patiënt- en apparaatcodes, `image` en `image_sha256`. Voeg voor segmentatie `mask` en `mask_sha256` toe. Detectie gebruikt `planes` met per beeldvlak klasse-index en begrenzingskader in pixels `[class,x0,y0,x1,y1]`. |
| `limits` | Niet-negatieve grenzen voor `class_shift`, `relative_update` en de toegestane prestatieverandering (`dice` voor segmentatie, `recall` en `mae` voor tellingen). Het studieteam valideert de grenzen en bepaalt de benodigde omvang van de evaluatieset. |
| `count_options` | Optionele vaste telparameters, waaronder `confidence`, `tile`, `overlap_px` en `iou`. Leg ze vast met het goedgekeurde protocol. |
| `corroboration` | Optionele waarschuwingsdrempel voor een maat op de apart gehouden validatiegegevens. Bij `limits.dice` van 0,055 geeft `{"dice": 0.0275}` bijvoorbeeld een waarschuwing als de Dice-score met meer dan 0,0275 daalt. |

Registreer elk beeldbestand één keer per lokale validatieset. De beoordelaar controleert de geregistreerde SHA-256 van het bestand en vervolgens de uniciteit van die hash voor alle apparaten in de set, voordat de twee modellen worden beoordeeld. Bij een herhaling gaat het kandidaatmodel in quarantaine met de reden `duplicate_holdout_image`. De bestandsnaam, het patiëntpseudoniem en de hash van de afbeelding blijven lokaal. De set mag meerdere verschillende beelden van één patiënt en meerdere vlakken van één volume bevatten en opnieuw worden gebruikt voor volgende modelvergelijkingen. De controle herkent bestanden die byte voor byte identiek zijn. Gröger en collega’s beschrijven hoe duplicaten bepaalde waarnemingen extra gewicht kunnen geven bij de evaluatie. [Gröger et al., NeurIPS 2024](https://proceedings.neurips.cc/paper_files/paper/2024/hash/a7ce9b6a4db012cdaac28dd48989a17d-Abstract-Datasets_and_Benchmarks_Track.html)

Als twee verschillende ziekenhuizen voor dezelfde kandidaat een achteruitgang van dezelfde maat melden, gaat het model in quarantaine. Meerdere scanners in één ziekenhuis tellen als één stem. Eén ziekenhuis dat zijn harde grens overschrijdt, blokkeert de vrijgave. Laat de drempels vóór de training in het studieprotocol van elke locatie goedkeuren. Het synthetische profiel verhoogt ook de grenzen voor veranderingen in de klassefrequentie en voor de norm van de modelupdate. Een verandering die alleen de oude grens overschrijdt, kan daardoor onopgemerkt blijven. Toets deze grenzen op onafhankelijk beoordeelde lokale gevallen.

Bij drie onafhankelijke ziekenhuizen aanvaardt het concordantieprofiel twee waarschuwingsdrempels voor dezelfde maat. Bij een harde Dice-grens van 0,06 blokkeert `{"dice": {"two_sites": 0.04, "three_sites": 0.02}}` het model als twee ziekenhuizen elk meer dan 0,04 verliezen of alle drie elk meer dan 0,02. Een verlies van meer dan 0,06 in één ziekenhuis blokkeert de vrijgave ook.

Gebruik dezelfde implementatie voor de trainingsinventaris als de trainer in `workshop_ml.quality_data`. Beoordeel populatie, labels en gebruiksrechten onafhankelijk. De hashes verbinden de beoordeelde inventaris aan de bytes die de trainer werkelijk leest. De synthetische testgegevens illustreren een volledige registratie voor beide modeltypen. Evaluatiesets, identiteiten en bronbeelden blijven bij de beoordelende instelling.

Keur de SHA-256-hash van elke vertrouwde Ultralytics-sjabloon goed voordat u ze laadt. Geef de gecontroleerde hash op via `COUNT_WEIGHTS_SHA256` of een alleen-lezen bestand `count.pt.sha256` naast `count.pt`. De lader controleert een privékopie voordat Ultralytics die opent. Alleen de modelbeheerder van de instelling mag de goedgekeurde hash wijzigen. Deelnemers wisselen modelgewichten uit in safetensors-formaat.

<a id="investigate-a-change-in-category-labels"></a>

### Een checkpoint controleren vóór hergebruik

Het portaal geeft voor het bovenliggende checkpoint en elke bijdrage aan een onderzoeksronde de SHA-256 uit de eerdere goedkeuring mee. De trainingsworker en de onafhankelijke beoordelingsworker berekenen de hash tijdens het downloaden. Voor training, aggregatie of beoordeling moet elk bestand niet-leeg zijn en overeenkomen met de geregistreerde hash. Bij een afwijking mislukt de trainingstaak of blijft de onafhankelijke beoordeling in afwachting. Ook een overdrachtsfout voorkomt hergebruik en behoudt zijn eigen fouttype in het logboek.

Ontbreekt bij een oudere goedkeuring een bruikbare hash, kies dan een checkpoint met een verifieerbare goedkeuring of laat het model opnieuw beoordelen. Rol het portaal en beide workers samen uit, zodat de taak en de lezers ervan de controle ondersteunen. De vergelijking koppelt het bestand aan de goedgekeurde versie en vereist een betrouwbaar opgeslagen goedkeuring. SLSA beschrijft deze vergelijking als één stap bij het verifiëren van de herkomst en behandelt de controles van de ondertekening en het vertrouwen afzonderlijk. [SLSA v1.2, artefactverificatie, stap 1](https://slsa.dev/spec/v1.2/verifying-artifacts)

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

De benchmark met drie ziekenhuizen rapporteert valse alarmen bij onschuldige wijzigingen in de patiëntenmix en gevoeligheid voor veranderingen in klassefrequentie en coderingsincidenten. Een verandering in prevalentie kan reëel zijn. Als beoordelaars met een onafhankelijk goedgekeurde labelmapping een coderingsfout bevestigen, corrigeer dan de bron in een nieuwe datasetversie. Train opnieuw vanaf het laatste goedgekeurde checkpoint en herhaal de beoordeling door drie ziekenhuizen. Bij blijvende twijfel over labels blijft het model in quarantaine. [Meetprotocol en basislijn](benchmark.md#three-hospital-poisoning-detection)

<a id="explain-a-case-locally"></a>

## Een voorspelling voor één beeld lokaal verklaren

Voer in de beeldvormingsomgeving `python -m workshop_ml.explain reviewed.safetensors image.png annotation.png private-output --patch 0` uit. Gebruik een beoordeeld binair segmentatiemodel met een uitgelijnd beeld en masker. De opdracht schrijft een voorgrondkanskaart, een occlusiekaart met positieve en negatieve waarden en JSON met de coördinaten, checkpointhash en meetwaarden. Standaard wordt elk vak van het raster achtereenvolgens vervangen door het gemiddelde per kanaal. De kaart toont hoeveel daardoor de gemiddelde voorgrondkans binnen het geannoteerde gebied verandert. Rood staat voor een afname, blauw voor een toename. De uitkomst hangt af van het gekozen gebied, de bewerking en de voorbewerking. Onderzoek opnameartefacten met domeindeskundigen. De kaart op zichzelf onderbouwt geen oorzakelijk of diagnostisch verband.

De standaardinstellingen zijn `--grid 4 --baseline mean`. Herhaal voor een vergelijking de opdracht met `--baseline zero` in een andere uitvoermap, met hetzelfde raster en dezelfde annotatie. Een raster met N cellen per as vraagt één oorspronkelijke en N² verstoorde voorspellingen. In `explanation.json` vermeldt `fill_values` de vervangende waarde voor elk invoerkanaal. Een rechthoek omvat de linker- en bovenrand en sluit de rechter- en onderrand uit.

Bij detectie vermeldt het privé-telrapport in JSON voor elk object de klasse, de betrouwbaarheidsscore en het begrenzingskader in pixels van het oorspronkelijke beeldvlak. Leg de voorspellingen naast het geannoteerde veld en bekijk fout-positieve en gemiste objecten afzonderlijk. Houd beelden, kaarten en geëxporteerde casusrapporten binnen de goedgekeurde omgeving van de instelling.

Voor beeldclassificatie accepteert de synthetische timm-benchmark `--explain-case N`, met een evaluatieveld van 0 tot en met 17. De uitvoer vermeldt de oorspronkelijke voorspelde klasse, kans, referentieklasse en hash van de evaluatieset. Elk afgedekt rastervak meet de kansverandering voor die oorspronkelijke klasse, ook wanneer na afdekking een andere klasse bovenaan staat. Bekijk de kaart samen met het oorspronkelijke veld en de getallen. Deze verklaring geldt voor de benchmarkclassificator. [Reproduceren van de twee runs](benchmark.md#compare-training-augmentation-and-explain-a-prediction)

Het lokale bestand `roi.png` toont het geschaalde masker waarmee de score is berekend. De witte pixels behoren tot de regio. `roi.foreground_pixels` geeft de oppervlakte in pixels. `source_window` situeert de tegel in het oorspronkelijke beeldvlak. De rechthoeken van de kaart gebruiken de pixels van de modelinvoer. Gebruik bij classificatie `--explain-grid` en `--explain-baseline`. Controleer bij vergelijking van vervangingswaarden of `input_tensor.sha256`, `model_state_sha256` en de klasse `target` overeenkomen. `evaluation_contrast` beschrijft de transformatie van het beeldveld. Vergelijk bij segmentatie ook de hashes van het checkpoint en het masker.

[Versleutelde aggregatie en sleutelbeheer door drie ziekenhuizen](secure-aggregation.md).

## Twee reeksen binaire maskers lokaal vergelijken

Maak in `imaging/` het bestand `pairs.json` met één rij per apart gehouden beeld of volume. Gebruik per patiënt hetzelfde lokale pseudoniem, één referentiemasker en twee voorspellingen op hetzelfde raster, met waarden 0/1 of 0/255. Vervang de voorbeeldnamen door lokale bestanden.

```json
{"cases":[{"patient":"P1","image":"a.png","mask":"label.png","baseline":"first.png","candidate":"second.png"}]}
```

```sh
uv run --locked python -m workshop_ml.paired_masks pairs.json > comparison.json
```

Versie 2 van het verslag behoudt de eerdere scores. Bij positieve referenties telt `positive_case_transitions.counts` de gevallen per rij van het oorspronkelijke model en per kolom van de kandidaat. `empty` betekent een lege voorspelling, `disjoint` een gebied volledig buiten de referentie en `overlap` minstens één gedeelde pixel. `no_overlap_fraction_on_positive_cases` combineert de eerste twee uitkomsten en neemt het gemiddelde van de fracties per patiënt. Een lagere waarde is hier gunstiger. Eén gedeelde pixel bewijst niet dat het masker voldoet. [Rekenvoorbeeld (Frans)](../plans/decisions-atelier.fr.md)

Elke patiënt telt binnen elke groep even zwaar mee. Een positief verschil in Dice bij aanwezige doelstructuren is gunstig voor het kandidaatmodel. Als het aandeel gevallen met een leeg referentiemasker en toch een voorspelling toeneemt, scoort het oorspronkelijke model beter. Ontbrekende schattingen krijgen de waarde `null`. Bij kleine steekproeven kan het verkennende gepaarde bootstrapinterval onbetrouwbaar zijn. Bewaar het verslag lokaal. De analyse verandert de vrijgavebeslissing niet. [Methode en beperkingen (Frans)](../plans/validation-scientifique.fr.md)
