# Een masker tekenen, een gebied segmenteren en objecten tellen

[English](../image-annotation.md) · [Français](../fr/image-annotation.md) · **Nederlands** · [Deutsch](../de/image-annotation.md)

Met een masker geeft u aan welke pixels bij een gebied horen. Met een kader markeert u waar één te tellen object ligt. U kunt beide annotaties op hetzelfde beeld maken. Meld u aan in de juiste werkruimte en kies **Een beeld annoteren** op het dashboard. Als eigenaar kunt u de editor ook vanuit de werkplaats voor beeldvorming openen.

**Een maskerrand controleren.** Stel de **Dekking van het masker** in tussen 0 en 100% om de beeldpixels onder het aanvaarde masker te bekijken. Het gele voorstel en de telkaders blijven zichtbaar. Elk nieuw beeld begint op 52%. De PNG-export gebruikt steeds de maskerpixels. [Instellingen voor labellagen in napari](https://napari.org/stable/howtos/layers/labels.html#controls)

```mermaid
flowchart TD
    I["Eén beeld op dit apparaat openen"]
    I --> B["Een gebied met het penseel tekenen"]
    I --> S["Een beginpunt in het gebied kiezen"]
    S --> T["Tolerantie aanpassen en geel voorstel controleren"]
    T --> A["Accepteren of ander beginpunt kiezen"]
    A --> M["Masker controleren en als PNG exporteren"]
    B --> M
    I --> C["Eén kader per object tekenen"]
    C --> Y["Telkaders als YOLO-tekst exporteren"]
```

## Twee maskers op dezelfde afbeelding vergelijken

Open de afbeelding en het werkmasker, klap **Twee maskers vergelijken** open en kies een tweede ondoorzichtig PNG-masker in grijstinten met dezelfde afmetingen. Controleer of beide maskers bij dezelfde afbeelding en oriëntatie horen. De vergelijking gebruikt de voorgrond van het werkmasker zoals die geëxporteerd zou worden en alle positieve grijswaarden van het tweede masker. U ziet het aantal voorgrondpixels per masker, de gemeenschappelijke pixels en de pixels die alleen in een van beide maskers voorkomen. Kies na een bewerking **Vergelijking opnieuw berekenen**. Een nieuwe afbeelding openen wist de vergelijking.

Pas bij een 16-bits masker de voorgrondregel toe op de oorspronkelijke bitdiepte en sla vóór het openen of vergelijken een 8-bits PNG op met de waarden 0 en 255. Omzetten naar 8 bits vóór het binariseren kan kleine positieve waarden afronden naar nul.

De Dice-coëfficiënt is tweemaal het aantal gemeenschappelijke pixels gedeeld door de som van beide aantallen voorgrondpixels. Bij twee maskers van elk twee pixels met één gemeenschappelijke pixel bedraagt de Dice-coëfficiënt 0,5. Bij twee lege maskers is de noemer nul en wordt de uitkomst als ongedefinieerd weergegeven. Dice meet de overlap op dit raster. Bekijk voor de interpretatie van een verschil de bronafbeelding en de annotatie-instructies. De Dice-score wordt met maximaal drie decimalen weergegeven. De tekens < en > onderscheiden een kleine positieve overlap van nul en een bijna volledige overlap van één. [ITK, LabelOverlapMeasuresImageFilter](https://docs.itk.org/projects/doxygen/en/stable/classitk_1_1LabelOverlapMeasuresImageFilter.html) · [Maier-Hein et al., Metrics Reloaded, 2024](https://pubmed.ncbi.nlm.nih.gov/38347141/)

Een Dice van nul kan betekenen dat één masker leeg is of dat beide maskers een gebied markeren zonder gemeenschappelijke pixels. De melding boven de aantallen maakt dit onderscheid op basis van de pixels, vóór afronding. Bij de berekening voor een reeks beelden telt alleen het tweede geval mee als een overlap van nul tussen twee gemarkeerde gebieden.

## Overeenstemming tussen twee onafhankelijke beoordelaars meten

Leg de beelden en instructies vooraf vast. Laat beide beoordelaars dezelfde beelden bekijken zonder elkaars maskers te zien. Noteer hun ervaring, de gebruikte hulpmiddelen en de afspraken voor het oplossen van meningsverschillen. Bewaar de oorspronkelijke maskers. Maak in een afgeschermde map buiten de repository het bestand `readings.json` met één vermelding per gepland geval. Gebruik voor alle onderzoeken van dezelfde patiënt dezelfde code. Zet `independent` alleen op `true` bij onafhankelijke beoordelingen.

```json
{"readers":{"a":"R1","b":"R2"},"independent":true,"cases":[{"patient":"P1","image":"image.png","a":"a.png","b":"b.png"}]}
```

Voer deze opdrachten uit vanuit de hoofdmap van de repository. Vervang `/private/study` door de afgeschermde map. De paden naar de beelden en maskers zijn relatief ten opzichte van de map van het manifest. Kies een nieuwe bestandsnaam om een eerder rapport te behouden.

```sh
cd imaging
uv run --locked --no-dev python -m workshop_ml.reader_agreement "/private/study/readings.json" > "/private/study/agreement.json"
```

Gebruik maskers met waarden 0/1 of 0/255 op het oorspronkelijke raster. Een leeg masker betekent dat de beoordelaar geen doelstructuur zag. Vul `null` in als een beoordeling ontbreekt. Het rapport telt onvolledige paren apart en vergelijkt de aanwezigheid van de doelstructuur per volledig paar. De gemiddelde Dice per patiënt omvat alleen gevallen waarin beide beoordelaars een gebied markeerden. Voeg `--by-case` toe om de gevallen in de volgorde van het manifest te bekijken. Bewaar alle bestanden lokaal. [Methode en beperkingen in het Frans](../plans/validation-scientifique.fr.md#accord-entre-deux-lecteurs)

## Oefening met drie kunstmatige objecten

1. Kies **Voorbeeld proberen**. U ziet drie lichte schijven met een donkerder midden op een donkere achtergrond. Het beeld is 192 × 128 pixels. Beslis vooraf of het midden bij het object hoort en pas die regel op alle drie toe.
2. Kies **Een samenhangend gebied selecteren**. Klik in de lichte ring van de eerste schijf. Bij **0** worden alleen verbonden pixels met exact dezelfde helderheid geselecteerd. Bij **255** wordt het hele beeld voorgesteld. Probeer beide waarden en kies daarna een waarde die de rand volgt. Het getal bij het voorstel is de oppervlakte in pixels.
3. Accepteer het gele voorstel. Het geaccepteerde masker is turkoois. Voeg een ontbrekend midden toe met het penseel of een tweede beginpunt. Loopt de selectie over een grens, verwerp het voorstel of verlaag eerst de tolerantie. Corrigeer een geaccepteerd gebied met de gum of **Laatste bewerking ongedaan maken**.
4. Kies de kaderfunctie en teken een passende rechthoek rond elke schijf. De teller hoort **3** aan te geven. Elk kader staat voor één object, ook als kaders overlappen. Een binair masker alleen onderscheidt twee elkaar rakende objecten niet.
5. Exporteer het voorbeeldbeeld, het masker en de kaders. Sla het origineel op als `images/sample.png`, het masker als `masks/sample.png` en de kaders als `labels/sample.txt`. Open het origineel opnieuw en laad het masker. De contouren horen op dezelfde schijven te vallen.

## Eigen beelden gebruiken

De editor opent PNG-bestanden met één beeld, maximaal 4096 pixels per zijde en 80 MiB per bestand. Een geïmporteerd masker moet ondoorzichtig zijn, grijswaarden bevatten en dezelfde afmetingen hebben. Het geëxporteerde masker behoudt de oorspronkelijke resolutie met zwart (0) voor de achtergrond en wit (255) voor het gemarkeerde gebied. De bewerking gebeurt lokaal in de browser. Sluiten van het tabblad beëindigt de sessie. Kies een door uw instelling toegestane opslaglocatie en controleer de downloadmap vóór het exporteren.

Op een bevoegde werkplek kan een beheerder één DICOM-coupe of een ondersteund TIFF-bestand naar PNG omzetten. Voer dit uit vanaf de hoofdmap van het project. Bij een NIfTI-volume kiest `--plane 3` de vierde coupe. Gebruik een nieuwe bestandsnaam in een toegestane privémap.

```sh
cd imaging
uv run --locked python -m workshop_ml.annotation_image /private/slice.dcm /private/slice.png
```

De conversie behoudt het pixelraster van de coupe en maakt een 8-bits RGB-voorbeeld. Bij hogere bitdiepten wordt de helderheid met percentielen geschaald. Fysieke afstanden, volumegeometrie en oorspronkelijke intensiteitseenheden blijven in de bron. Noteer bron, coupenummer en beeldvenster. Controleer ingebakken tekst vóór u een PNG deelt. Gebruik het PNG-paar voor 2D-training.

## Een annotatie interpreteren

De pixels van een streek blijven behouden wanneer u van gereedschap wisselt of een latere streek ongedaan maakt. Aan de rand kunnen het penseel en de gum een pixel gedeeltelijk bedekken. De editor tekent het beginpunt en elk lijnstuk opnieuw in de oorspronkelijke volgorde om die dekking te reproduceren. [W3C, pixels samenstellen](https://www.w3.org/TR/compositing-1/#porterduffcompositingoperators)

- **Penseel of samenhangend gebied?** Gebruik het penseel bij grillige randen of aangrenzend weefsel met vergelijkbare helderheid. De assistent vergelijkt de helderheid van elke pixel met die van het beginpunt en volgt buren boven, onder, links en rechts. Het resultaat hangt af van het beginpunt, de helderheid in het bronbestand en de tolerantie. Controleer elke rand vóór gebruik als trainingslabel.
- **Muis of aanraakscherm.** Kies **Een object omkaderen door op twee hoeken te klikken of te tikken**. Klik of tik op de eerste hoek en daarna op de tegenoverliggende hoek. Annuleer het kader of druk op Escape om opnieuw te beginnen.
- **Toetsenbord** — ga met Tab naar het beeld, beweeg één pixel met de pijltjes en druk op de spatiebalk om te schilderen, wissen of een beginpunt te kiezen. Markeer voor een kader beide tegenoverliggende hoeken met de spatiebalk.
- **Telformaat** — elke YOLO-regel bevat `class x_center y_center width height` met coördinaten als fractie van de beeldafmetingen. Alle kaders hebben klasse `0`. Een leeg bestand betekent nul geannoteerde objecten. Vermeld deze klasse in de dataset en bewaar beelden, maskers en kaders in afzonderlijke mappen. [Trainingsgegevens voorbereiden](federation.md) · [Een resultaat evalueren](model-validation.md)

## Een telannotatie hervatten

Open dezelfde PNG en kies bij **YOLO-telkaders openen** het bijbehorende tekstbestand (maximaal 8 MiB). Elke geldige regel levert één kader op de huidige afbeelding. Controleer de afbeelding en de bestandsnaam samen, want het tekstbestand bevat geen beeldidentificatie. De import vervangt alle kaders in één stap die u ongedaan kunt maken en behoudt het masker. Een leeg bestand wist de kaders. Bij een ongeldige regel toont de editor het regelnummer en blijven de bestaande kaders behouden.

De coördinaten volgen het detectieformaat van Ultralytics. De editor ondersteunt één telklasse, `0`, en behoudt bij een nieuwe export de genormaliseerde coördinaten uit het geïmporteerde bestand. [Ultralytics-formaat voor objectdetectie](https://docs.ultralytics.com/datasets/detect/#ultralytics-yolo-format)

## Eén telkader corrigeren

Voer het nummer van het kader in de exportvolgorde in, beginnend bij 1. Het geselecteerde kader krijgt een zwart-witte stippellijn boven de overlappende kaders. Met **Geselecteerd kader verwijderen** verwijdert u die regel. Maak de laatste wijziging ongedaan om het kader op zijn oorspronkelijke positie terug te zetten. De andere kaders behouden hun coördinaten en volgorde. Het masker wordt afzonderlijk bewerkt. Ook in het zijpaneel van CVAT kunt u één object verwijderen. [Objectenpaneel van CVAT](https://docs.cvat.ai/docs/annotation/annotation-editor/objects-sidebar/)
