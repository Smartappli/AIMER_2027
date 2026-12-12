<a id="imaging-workshop-guide"></a>

# Werken met medische beelden

[English](../workshop.md) · [Français](../fr/workshop.md) · **Nederlands** · [Deutsch](../de/workshop.md)

<a id="institutions-departments-and-teams"></a>

## Instellingen, afdelingen en teams

Maak op het centrale domein een actief account aan onder **Accounts**. Open **Website → Instellingen → Toevoegen** en kies het type instelling (ziekenhuis, onderzoekscentrum of universiteit), de naam, het subdomein en de eigenaar. De identificatiecode `north-hospital` levert de hostnaam `north-hospital.localhost` en het databaseschema `north_hospital` op. Gebruik de schemanaam voor het workertoken. De centrale beheerder kan het type instelling later wijzigen. Teams nemen die wijziging over met behoud van hun domeinen, leden en studies. Bestaande instellingen krijgen aanvankelijk het type ziekenhuis.

Eigenaars melden zich aan op het subdomein van hun instelling. Ze kunnen bestaande accounts toevoegen, uitnodigingen versturen, opnieuw verzenden of intrekken en leden verwijderen. Wie bij meerdere instellingen werkt, heeft per instelling een eigen sessie en afzonderlijke rechten. Alle leden kunnen de wetenschappelijke catalogus raadplegen. Alleen de huidige eigenaar kan taken indienen en volgen, resultaten downloaden en studies beheren.

1. Meld u als eigenaar aan op `alpha.localhost:8000`. Voeg de toekomstige teameigenaar zo nodig toe aan de instelling.
2. Kies **Team aanmaken** in het dashboard bij de klinische afdelingen, laboratoria of faculteiten. Met `radiology` als identificatiecode krijgt het team het adres `radiology.alpha.localhost:8000`. Een andere instelling kan dezelfde code gebruiken.
3. Meld u aan op het teamdomein om leden en beeldverwerkingstaken te beheren. De instellingseigenaar kan het team hernoemen of het eigenaarschap overdragen. Bestaande taken blijven in de werkruimte van waaruit ze werden ingediend.

<a id="prepare-images-and-annotations"></a>

## Beelden en annotaties voorbereiden

| Formaat | Verwerkingseenheid | Label voor binaire segmentatie |
| --- | --- | --- |
| PNG of niet-piramidale TIFF | 2D-beeld | Uitgelijnd binair masker |
| DICOM `.dcm` | Eén grijswaarden- of RGB-frame | Masker met dezelfde pixelafmetingen |
| NIfTI `.nii` of `.nii.gz` | Coupe langs de z-as van het oorspronkelijke raster | Volume met dezelfde afmetingen en affiene transformatie |
| OpenSlide-compatibel SVS of piramidale TIFF | Tegel op niveau 0 | Masker uitgelijnd met het raster van het preparaat |

Bij het decoderen van DICOM worden de intensiteiten volgens de modaliteit geschaald en wordt rekening gehouden met MONOCHROME1. Converteer multiframe-bestanden en bestanden met niet-ondersteunde compressie vóór het uploaden. Intensiteiten buiten het 8-bits bereik worden per beeldveld geschaald. Vereist het studieprotocol een specifiek intensiteitsvenster, pas dat dan vooraf toe. Geef beeld en masker dezelfde basisnaam, bijvoorbeeld `scan.dcm` en `scan.png`. Positieve maskerwaarden markeren de voorgrond. Per upload zijn maximaal 64 gevallen toegestaan.

<a id="train-a-segmentation-model"></a>

## Een segmentatiemodel trainen

Kies eerst de taak in het atelier. Elke link opent het bijbehorende formulier en werkt met het toetsenbord en met uitgeschakeld JavaScript. Voor segmentatie kiest u beeld-maskerparen. Voor het tellen kiest u beelden of een ingeschakelde Orthanc-bron. Voor het trainen van de lokale detector geeft u de naam van de geregistreerde dataset op. Federatieve training gebruikt de lokale studiegegevens. Lees bij een afgewezen inzending de melding boven de velden, corrigeer de getoonde instellingen en selecteer de benodigde bestanden opnieuw. De instructies bij de velden en de aanwijzingen voor het herstellen van fouten volgen de aanbevelingen van de W3C WAI. [Formulierinstructies](https://www.w3.org/WAI/tutorials/forms/instructions/) · [Terugkoppeling](https://www.w3.org/WAI/tutorials/forms/notifications/)

Kies in het beeldvormingsatelier voor segmentatietraining. Selecteer de beelden, maskers, encoder, decoder en het aantal trainingsepochen. Albumentations past dezelfde ruimtelijke transformatie toe op het beeld en het masker en normaliseert het beeld. SMP bouwt het netwerk met een timm-encoder. De training gebruikt AdamW en binaire kruisentropie met logits. U kunt de getrainde modelgewichten als safetensors-bestand downloaden. Het formulier biedt de geteste trainingsarchitecturen. In de catalogus vindt u ook andere modellen. [timm-encoders](https://huggingface.co/docs/timm/main/reference/models) · [SMP-modellen](https://smp.readthedocs.io/en/latest/models.html) · [Gezamenlijke transformaties](https://albumentations.ai/docs/3-basic-usage/semantic-segmentation/)

<a id="train-and-use-an-instance-counter"></a>

## Een model trainen en gebruiken om objecten te tellen

De beheerder van de locatie levert een vertrouwd lokaal `count.pt`-model voor detectie of instantiesegmentatie. Leg de klassen, betrouwbaarheidsdrempel, tegelinstellingen en het evaluatieprotocol vast. U kunt een eigen startmodel trainen met Ultralytics.

```sh
uv run --locked yolo detect train model=yolo11n.yaml data=/site/annotations/data.yaml pretrained=False
```

Gebruik voor maskers per object `yolo segment train model=yolo11n-seg.yaml` met polygoonannotaties. Maak het gekozen checkpoint via een mount beschikbaar bij het juiste ziekenhuis. Kies in het portaal **Telmodel trainen** en de naam van de geannoteerde lokale dataset om het model verder te trainen. U kunt getrainde segmentatie- en telmodellen delen in een [studie met meerdere ziekenhuizen](federation.md).

Kies **Instanties tellen** en upload de beelden. De worker verdeelt grote beelden in tegels, zet de voorspellingen terug in de oorspronkelijke beeldcoördinaten en verwijdert dubbele detecties in de overlap. Het JSON-resultaat bevat de hash, drempels, tellingen per beeld en per vlak, klasse, betrouwbaarheid en coördinaten. Vergelijk met onafhankelijke annotaties om fout-positieven en gemiste objecten te vinden. [Telbenchmark](benchmark.md)

<a id="follow-a-job"></a>

## De voortgang van een taak volgen

In de wachtrij van het atelier en de deelnemerslijst van een studie verschijnt een bericht als het bijwerken wordt onderbroken. De laatst ontvangen gegevens blijven zichtbaar. Een tweede bericht bevestigt dat het bijwerken weer lukt. De toetsenbordfocus blijft op de resultaatkoppeling zolang het resultaat in de lijst staat.

Duurt een leesverzoek langer dan 30 seconden, dan breekt de browser het af, blijven de laatst ontvangen gegevens staan en volgt bij de volgende cyclus een nieuwe poging. Met de pauzeknop onderbreekt u deze pogingen.

Kies **Automatisch bijwerken pauzeren** om de weergave vast te zetten terwijl de taken op de server doorlopen. **Automatisch bijwerken hervatten** vraagt meteen de actuele gegevens op. Als JavaScript uitstaat, herlaadt u de pagina voor nieuwe gegevens.

Open **Taakgeschiedenis** om ook taken buiten de 50 meest recente terug te vinden. Filter op taaktype en status of voer de volledige UUID in. Elke rij toont het tijdstip van indiening. Voltooide taken hebben een link naar het resultaat. Kies **Validatieverslag lezen** bij een beoordeelde taak die is voltooid of in quarantaine staat om direct naar het besluit en de vastgelegde redenen te gaan. **Validatiekaart (JSON-LD)** opent de gestructureerde gegevens van dezelfde taak. De linkteksten geven binnen de taakrij aan waar elke link naartoe leidt. [WCAG 2.2, doel van de link in zijn context](https://www.w3.org/WAI/WCAG22/Understanding/link-purpose-in-context.html)

De eigenaar kan op hetzelfde subdomein de voortgang volgen en het resultaat downloaden. De worker verlengt tijdens het rekenen de reservering van de taak. Verloopt de reservering, dan kan een worker een nieuwe poging starten met een nieuwe sleutel voor de uitvoer. Bij een gezamenlijke studie ziet elke eigenaar ook de voortgang bij de andere deelnemende instellingen.

Als de worker deze metingen rapporteert, ziet u de verstreken tijd, het CPU-gebruik, het piekgeheugen, tijdelijke opslag en gemeten netwerkverkeer. Bij de werkruimteactiviteit op het dashboard ziet alleen de eigenaar de gebruikershandelingen per pagina, waaronder geslaagde aanmeldingen, afmeldingen en geweigerde toegang voor bekende gebruikers. [Wat de metingen en logboeken bevatten](observabilite.md#worker-resources-and-network-traffic)

<a id="search-the-scientific-catalogue"></a>

## Zoeken in de wetenschappelijke catalogus

Elk lid kan voor de eigen werkruimte een presentator kiezen, het catalogusantwoord laten voorlezen of de tekst zelf lezen. [Een presentator kiezen en gebruiken](scientific-avatars.md)

Selecteer de taak en het beeldformaat en geef eventueel een architectuur op. De catalogus koppelt geïnstalleerde timm- en SMP-modellen via PostgreSQL en Qdrant aan officiële modelkaarten, documentatie en gearchiveerde publicaties. Bij elke link staat het verband, bijvoorbeeld een architectuurartikel, een beschrijving van gewichten, een modelfamilie, een modulebibliotheek of een verwante methode. Bij CSATv2 is de verwijzing naar frequentiemethoden bedoeld als achtergrond. Het oorspronkelijke artikel over MA-Net is bij IEEE verschenen. [CSATv2](https://huggingface.co/docs/timm/main/models/csatv2) · [MA-Net](https://ieeexplore.ieee.org/document/9201310)

Kies voor een eerste zoekopdracht **Segmentatie**, laat de architectuur leeg en vul bij de openbare zoektermen `polyp segmentation` in. Open een studiekaart en volg de verwijzing naar de geciteerde pdf-pagina. Onder arXiv en PubMed staan actuele zoekresultaten. Bij een publicatie die ook in de catalogus staat, wordt de externe bron vermeld. Een geconfigureerde privéserver met Ollama kan de kandidaten rangschikken aan de hand van geverifieerde bron-ID’s. Beoordeel kandidaatmodellen op gegevens van andere patiënten en waar mogelijk van een ander ziekenhuis. [Zoekstatus en Athena-import](knowledge.md#verify-a-running-search) · [Corpus en tracering](observabilite.md) · [Metrics Reloaded](https://doi.org/10.1038/s41592-023-02151-z)

Voer de volgende opdrachten uit vanuit `imaging/` om de openbare verwijzingen te vernieuwen.

```sh
uv run --locked python tools/refresh_cards.py
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

[Een voorbeeld annoteren en een gebied segmenteren](image-annotation.md).
