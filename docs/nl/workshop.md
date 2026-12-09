<a id="imaging-workshop-guide"></a>

# Beeldende workshop gids

[English](../workshop.md) · [Français](../fr/workshop.md) · **Nederlands** · [Deutsch](../de/workshop.md)

<a id="institutions-departments-and-teams"></a>

## Instellingen, afdelingen en teams

Op het publieke domein, maak een actieve account aan in **Accounts**, open dan **Website → Instellingen → Toevoegen**. Kies **Hospital**, **Onderzoekscentrum** of **Universiteit** en voer zijn naam, subdomein en eigenaar in. Een kogel als `north-hospital` creëert de gastheer `north-hospital.localhost` en schema `north_hospital`. Gebruik de schemanaam voor het werkteken. De centrale administrateur kan het soort instelling later wijzigen. De teams erven die veranderen en behouden hun domeinen, leden en studies. Bestaande instellingen beginnen als ziekenhuizen.

Eigenaren melden zich aan op hun subdomein van de instelling. Ze kunnen bestaande accounts toevoegen, uitnodigingen versturen, opnieuw verzenden en annuleren of leden verwijderen. Een persoon die tot meerdere instellingen behoort, heeft in elk van hen afzonderlijke machtigingen en sessies. Leden kunnen door de wetenschappelijke catalogus bladeren. Voor het indienen van werk, voortgang, downloads en studiemanagement is de huidige account van de eigenaar nodig.

1. Aanmelden als eigenaar van `alpha.localhost:8000`. Voeg indien nodig de toekomstige teameigenaar toe aan de instelling.
2. Selecteer **Maak een team** in het dashboard van klinische afdelingen, laboratoria of faculteiten sectie. Een kogel van `radiology` produceert `radiology.alpha.localhost:8000`. Een andere instelling kan dezelfde kogel gebruiken.
3. Meld je aan op het teamdomein om de leden en imaging jobs te beheren. De eigenaar van de instelling kan het team hernoemen of eigendom overdragen. Bestaande banen blijven in de werkruimte die ze heeft ingediend.

<a id="prepare-images-and-annotations"></a>

## Beelden en annotaties voorbereiden

| Formaat | Verwerkingseenheid | Binaire segmentatielabel |
| --- | --- | --- |
| PNG plat TIFF | 2D afbeelding | Uitgelijnd binair masker |
| DICOM `.dcm` | Enkel grijswaarden of RGB frame | Masker met dezelfde pixelafmetingen |
| NIfTI `.nii` of `.nii.gz` | Inheems rasterschijfje langs de z-as | Volume met bijpassende vorm en affijn |
| OpenSlide-compatibel SVS of piramidaal TIFF | Niveau-nultegel | Masker uitgelijnd met het schuifrooster |

DICOM Decodering is van toepassing op modality hercaling en honorering MONOCHROME1. Converteer multiframe bestanden of niet-ondersteunde gecomprimeerde coderingen voordat u wordt geüpload. De intensiteiten buiten het 8-bit bereik worden per veld geschaald. Voor studies die afhankelijk zijn van een bepaald fysiek venster, eerst de studie . windowing protocol toe te passen. Match afbeeldingen en maskers met bestandsnaamstam, zoals `scan.dcm` en `scan.png`. Positieve maskerwaarden vertegenwoordigen de voorgrond. Elke upload accepteert tot 64 gevallen.

<a id="train-a-segmentation-model"></a>

## Trein een segmentatiemodel

In **Imaging workshop**, selecteer segmentatietraining, afbeeldingen, maskers, encoder, decoder en tijdperk tellen. Albumentations past dezelfde ruimtelijke transformatie toe op afbeelding en masker en normaliseert het beeld. SMP bouwt het netwerk met een timm encoder. Training gebruikt AdamW en binaire kruis-entropie met logits. Download het getrainde staatswoordenboek in safetensors formaat. Het formulier biedt de geteste trainingsarchitecturen. De wetenschappelijke catalogus heeft betrekking op bijkomende kandidaten. [timm encoders](https://huggingface.co/docs/timm/main/reference/models) · [SMP-modellen](https://smp.readthedocs.io/en/latest/models.html) · [Gezamenlijke transformaties](https://albumentations.ai/docs/3-basic-usage/semantic-segmentation/)

<a id="train-and-use-an-instance-counter"></a>

## Trein en gebruik een instantieteller

Een siteoperator levert een vertrouwde lokale `count.pt` detector of instance segmenter. Registreer de klassen, betrouwbaarheidsdrempel, tegelinstellingen en evaluatieprotocol. U kunt een lokale startdetector trainen met Ultralytics.

```sh
uv run --locked yolo detect train model=yolo11n.yaml data=/site/annotations/data.yaml pretrained=False
```

Bijvoorbeeld maskers, gebruik `yolo segment train model=yolo11n-seg.yaml` en veelhoekannotaties. Monteer het geselecteerde controlepunt in het juiste ziekenhuis. Om het te verfijnen via de portal, kies **Train counting model** en de naam van de geannoteerde lokale dataset. Voltooide segmentatie- en telmodellen kunnen gedeeld worden via een [cross-hospital onderzoek](federation.md).

Kies voor gevolgtrekkingen **Instance counting** en upload afbeeldingen. De werker tilt grote beelden, kaarten voorspellingen in het oorspronkelijke coördinatensysteem en verwijdert duplicaten in overlappende tegels. In het JSON resultaat worden de hash, drempels, per-beeld en per-vlaktellingen, klasse, vertrouwen en coördinaten geregistreerd. Controleer valse positieven en gemiste objecten met onafhankelijke annotaties. [Telbenchmark](benchmark.md)

<a id="follow-a-job"></a>

## Een baan volgen

De eigenaar kan de voortgang volgen en een voltooid resultaat downloaden van de workshop op hetzelfde subdomein. Een werknemer vernieuwt zijn huurcontract tijdens de berekening. Na een verlopen lease kan de job opnieuw worden opgeëist met een nieuwe pogings- en outputsleutel. In een cross-hospital studie, kan elke eigenaar ook de deelnemende sites en hun vooruitgang te zien.

De voortgangsweergave omvat verstreken tijd CPU, piek RAM, krasopslag en gemeten netwerkoverdrachten wanneer de werknemer ze rapporteert. Open **Workspace activiteit** op het dashboard voor de gepagineerde, eigenaar-alleen geschiedenis van gebruikersacties in deze werkruimte. Het omvat succesvolle inlog-ins, afmelden en weigeringen van toestemming voor geïdentificeerde gebruikers. [Meetdefinities en toepassingsgebied van tijdschriften](observabilite.md#worker-resources-and-network-traffic)

<a id="search-the-scientific-catalogue"></a>

## Zoeken in de wetenschappelijke catalogus

In de wetenschappelijke adviseur kan elk lid een medische avatar kiezen voor zijn eigen werkplek, naar het antwoord luisteren of in tekst verdergaan. [Kies een hulplijn en gebruik spraakweergave](scientific-avatars.md)

Selecteer de taak, afbeeldingsformaat en optionele architectuur. Een hybride PostgreSQL en Qdrant catalogus verbindt geïnstalleerde timm/SMP vermeldingen met officiële modelkaarten, documentatie en gearchiveerde publicaties. Links identificeren architectuurpapieren, gewichtskaarten, modelfamilies, modulebibliotheken en aanverwante methoden. CSATv2 heeft een contextuele verwijzing naar frequentiemethoden. Het geverifieerde origineel MA-Net papier is gepubliceerd bij IEEE. [CSATv2](https://huggingface.co/docs/timm/main/models/csatv2) · [MA-Net](https://ieeexplore.ieee.org/document/9201310)

Kies voor een eerste zoekopdracht **Segmentatie**, laat de architectuur leeg en voer `polyp segmentation` in **Public research keywords**. Open een studiekaart en volg een passage naar de geciteerde PDF pagina. De arXiv en PubMed secties tonen actuele ontdekkingen. Een bijpassende catalogus citaat noemt de provider die ook vond het. Wanneer dit is geconfigureerd, kan een private Ollama-server kandidaten rangschikken met behulp van door de dienst geverifieerde aanhaling IDs. Evaluatie van modellen op de shortlist voor afzonderlijke patiënten en, indien mogelijk, gegevens over een ander ziekenhuis. [Zoekstatus en Athena-import](knowledge.md#verify-a-running-search) · [Corpus en tracing](observabilite.md) · [Metrics herladen](https://doi.org/10.1038/s41592-023-02151-z)

Vernieuwen van de publieke verwijzingen uit `imaging/`.

```sh
uv run --locked python tools/refresh_cards.py
uv run --locked --extra rag python tools/refresh_literature.py
uv run --locked --extra rag python -m workshop_ml.catalog
```

[Een voorbeeld annoteren en een gebied segmenteren](image-annotation.md).
