<a id="train-across-hospitals"></a>

# Treinen door ziekenhuizen

[English](../federation.md) · [Français](../fr/federation.md) · **Nederlands** · [Deutsch](../de/federation.md)

De workshop biedt onafhankelijke fine-tuning, opeenvolgende training en Flower gefedereerde gemiddelde. Elke eigenaar geeft toestemming voor lokale training. De site medewerker leest annotaties uit zijn eigen gemount directory.

De [architectuurgids](architecture.md#cross-institution-training-and-release) kaarten de rollen van het portaal, de medewerkers en de drie onafhankelijke modelbeoordelaars.

<a id="start-a-cross-hospital-study"></a>

## Start een cross-hospital onderzoek

1. Train een segmentatie of telmodel in de imaging workshop. Een voltooide gefedereerde segmentatie run kan ook het startmodel zijn. Een telrapport bevat detecties en kan niet als controlepost dienen.
2. Open bij **Studies tussen instellingen → Een getraind model delen** het formulier om een getraind model te delen. Kies het startmodel, de trainingsmodus en het profiel voor de detectie van vergiftiging. Geef in de juiste volgorde de domeinen op van de deelnemende ziekenhuizen, onderzoekscentra, universiteiten of teams. Het portaal bewaart een private, alleen-lezen kopie van de gekozen modelgewichten.
3. Elke deelnemer meldt zich aan op het uitgenodigde subdomein en opent de studie. De eigenaar voert de naam van een voorbereide lokale dataset en het aantal tijdperken in. De studiepagina toont elke site vooruitgang. Een mislukt stadium kan worden teruggehaald door de eigenaar van die site.

Klap de vergelijking open voor de resultaten op dezelfde 20 synthetische testreeksen. V2 detecteerde 719 van 960 incidenten en gaf 118 valse alarmen in 960 schone rondes. V3 detecteerde 700 incidenten en gaf 84 valse alarmen. Het profiel geldt voor alle deelnemers en rondes. De organisator kan het wijzigen tot de eerste trainingsopdracht is aangemaakt. Bestaande studies behouden hun ingeschreven beleid, tenzij de organisator vóór de training een profiel kiest. Elk ziekenhuis moet de gekozen regels goedkeuren voordat het startmodel wordt gevalideerd. [Profielen instellen](model-validation.md#study-poisoning-profiles) · [Benchmark](benchmark.md#three-hospital-poisoning-detection)

| Modus | Begingewichten op plaats B | Begingewichten op plaats C | Wie kan het resultaat downloaden |
| --- | --- | --- | --- |
| Individuele versies | Origineel controlepunt van A | Dezelfde originele controlepost | Elke eigenaar downloadt zijn eigen versie en kan deze expliciet delen in een nieuwe studie. |
| Opeenvolgende gedeelde model | Origineel controlepunt van A | Ingevulde versie van B | De initiërende en uitgenodigde sites kunnen het uiteindelijk gedeelde controlepunt downloaden na de laatste fase. |
| Flower gefedereerd gemiddelde | Het zaad in de eerste ronde, dan het vorige aggregaat | De begingewichten van dezelfde ronde | De opdrachtgever en deelnemers downloaden het gemeenschappelijke model na de gevraagde rondes. |

Het portaal kan voor een lokale demonstratie het gemiddelde van modelbestanden berekenen. De organiserende worker kan dan de individuele bijdragen lezen. Kies voor vertrouwelijke samenwerking **Federated training** en registreer drie onafhankelijke beoordelaars. [Versleutelde aggregatie](secure-aggregation.md)

De organisator kan het model, de modus, de deelnemers en de bestelling bewerken voordat de training begint. Uitnodigers kunnen een in behandeling zijnde uitnodiging weigeren. Annuleren van een studie trekt in de wachtrij en lopende banen en voorkomt nieuwe trainingen. De studiepagina verfrist de voortgang voor elke site. Personeel met toestemming kan zoeken studies, inspecteren deelnemers en annuleren geselecteerde studies in de centrale Django administratie.

Een ziekenhuiswerker kan uploads verwerken die door zijn afdelingen worden ingediend. Een team dat traint op een gemonteerde dataset heeft zijn eigen werknemer, token en mount nodig. In deze studies worden alleen modeltensors uitgewisseld. De ondertekende input URL verleent de toegewezen werknemer toegang tot het geselecteerde controlepunt. De bron hospitaal . beeld, annotaties, case manifest en privé job downloaden blijven beperkt.

<a id="prepare-a-dataset-at-each-participating-site"></a>

## Maak een dataset op elke deelnemende site

<a id="reserve-a-training-device"></a>

### Reserveer een trainingsapparaat

De eigenaar selecteert **Automatic**, **CPU**, **GPU** of **NPU** in de imaging workshop of bij het inschrijven van een site. Elk ziekenhuis kan zijn eigen keuze maken voor dezelfde studie. Later Flower rondes behouden de keuze van de site. Open **Compute capacity** in de imaging workshop om de lokale wachtrij, lopende banen en de apparaten gemeld door erkende werknemers te zien. Een afdeling kan ook de gedeelde capaciteit van zijn moederinstelling voor uploads zien.

Automatische selectie geeft de voorkeur aan een gratis trainingsversneller met het meest gerapporteerde vrije geheugen. Een CPU-only knoop geeft automatische training aan een stationaire versnelde knooppunt op dezelfde locatie. Een host wiens acceleratoren bezig zijn houdt automatische training in de wachtrij. Expliciete GPU of NPU verzoeken wachten tot die klasse van trainingsuitrusting beschikbaar is. De scheduler neemt de oudste in aanmerking komende baan. Een ontevreden verzoek laat compatibele banen achter zich. Telrapporten en checkpointaggregatie hebben een aparte CPU slot.

De werknemer ontdekt CUDA en ROCm GPUs, Intel XPU GPUs, Apple Metal GPUs en Ascend NPUs via hun PyTorch-runtimes. Intel OpenVINO NPUs worden vermeld voor gevolggeving. Op Windows en Linux heeft een apparaat dat alleen zichtbaar is via zijn stuurprogramma een aparte status in de inventaris. De werknemer start één geïsoleerd proces per opleidingssleuf, tot het proces CPU telt en `WORKER_MAX_JOBS` (standaard 8). `WORKER_MIN_FREE_MIB` defaults tot 512 en is van toepassing wanneer de backend gratis geheugen rapporteert. De werkelijke model-, batch- en invoerafmetingen bepalen het vereiste geheugen. [PyTorch CUDA](https://docs.pytorch.org/docs/stable/cuda.html) · [Intel XPU](https://docs.pytorch.org/docs/stable/notes/xpu.html) · [Apple Metal](https://docs.pytorch.org/docs/stable/notes/mps.html) · [PyTorch opklimmen](https://github.com/Ascend/pytorch) · [OpenVINO NPU](https://docs.openvino.ai/2026/openvino-workflow/running-inference/inference-devices-and-modes/npu-device.html)

De standaard Linux en Windows omgevingen gebruiken de vergrendelde CPU wielen. Om acceleratie voor één Docker werknemer mogelijk te maken, installeer de bijpassende gastheer chauffeur, ontmasker alleen dat ziekenhuis apparaten, en bouw de werknemer met zijn PyTorch distributie. Bijvoorbeeld ingesteld `ALPHA_TORCH_ACCELERATOR=cu134` voor NVIDIA CUDA of `xpu` voor Intel en Reconstruction `alpha-worker`. Het beeld installeert de gaspedaalvarianten van het project's gepinde PyTorch en torchvision releases uit de officiële wielindex. Op native installaties passen het bijpassende wielpaar in de werkomgeving. Een Ascend installatie vereist ook een compatibele CANN runtime en PyTorch uitbreiding. [PyTorch wielindex](https://download.pytorch.org/whl/)

Een voorbeeld Stel overschrijven voor een NVIDIA host wijst GPU 0 aan Alpha.

```yaml
services:
  alpha-worker:
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              device_ids: ["0"]
              capabilities: [gpu]
```

Voor Intel on Linux, geef de render node van de site door via Compose `devices`, bijvoorbeeld `/dev/dri/renderD128:/dev/dri/renderD128`, met toestemming om het te openen. Gebruik een aparte `WORKER_NODE_ID` voor elke fysieke knooppunt in het zwembad van een site. Werknemerprocessen die een apparaatnaamruimte delen gebruiken dezelfde node ID. Stuur afzonderlijke fysieke apparaten om ziekenhuizen te scheiden en de zichtbare apparaatvolgorde stabiel te houden over replica's. Na het starten van een werknemer, controleer de trainingsstatus van het apparaat in **Bereken capaciteit**. [GPU-reserveringen samenstellen](https://docs.docker.com/compose/how-tos/gpu-support/) · [Brongegevens](observabilite.md#worker-resources-and-network-traffic)

Om een versnelde installatie met een synthetisch beeld te controleren, wordt `AIMER_TEST_TRAIN_DEVICE` ingesteld op een door de werknemer getoonde identificatiecode, zoals `xpu:0`. Vanaf `imaging/`, rijden `python -m unittest discover -s tests -p test_worker.py` in die omgeving. De segmentatietest traint een timm/SMP model en opent het opgeslagen controlepunt.

Op de Windows verificatie host, PyTorch 2.15.0+xpu trainde een SMP U-Net met een timm ResNet-18 encoder voor één tijdperk op twee synthetische 128 × 128 beelden. De Intel Arc 140T meldde een piektoewijzing van 277.84 MiB. OpenVINO 2026.5 ontdekte ook de Intel AI Boost NPU en voerde een aparte synthetische inferentiecontrole uit. De workshop presenteert dat NPU als enige gevolgtrekking.

<a id="mount-the-local-training-data"></a>

### Aankoppelen van de lokale opleidingsdata

Monteer een prive dataset root en zet `SITE_DATASETS_DIR` op die werknemer. Gebruiken opstellen `/site/datasets`. Een eigenaar die binnenkomt `histology` selecteert `/site/datasets/histology/`. Elk ziekenhuis kan een andere lokale naam gebruiken.

Voor timm/SMP segmentatie, zet dit `manifest.json` in de geselecteerde directory. Gebruik paden relatief aan die map.

```json
{"cases": [{"image": "images/field-01.png", "mask": "masks/field-01.png"}]}
```

Voor Ultralytics segmentatie van detectie of instantie, bieden `data.yaml`, een afbeeldingsmap en de bijbehorende YOLO tekstetiketten. Gebruik gebonden dozen voor detectie en veelhoeken bijvoorbeeld segmentatie. De trainingssplit en klasseorder moeten overeenkomen met de sites vertrouwde detectorarchitectuur in `COUNT_WEIGHTS`. Uitwisseling van sites safetensors controlepunten. Teken het model van de lokale vertrouwde template.

```yaml
train: images/train
names: [cell, marker]
```

Plaats de afbeeldingen in `images/train/` en hun etiketten in `labels/train/`. In de workshop produceert **Train counting model** een deelbaar controlepunt uit deze dataset. `COUNT_TRAIN_SIZE` stelt de lokale trainingsresolutie en standaardinstellingen in op 640 pixels.

<a id="standalone-flower-grpc-deployment"></a>

## Standalone Flower gRPC-implementatie

Elk ziekenhuis traint op eigen beelden een U-Net van SMP met een ResNet-18-encoder van timm. Bij een versleutelde studie beoordelen bevoegde beoordelaars de drie voorgestelde modellen. De coördinator krijgt versleutelde bijdragen en de informatie die nodig is om het gemiddelde te berekenen. Alle drie de ziekenhuizen moeten instemmen. Elke worker bewaart hetzelfde vrijgegeven model.

Bereid op elke locatie een privé `manifest.json` in `FEDERATION_DATA_DIR` voor. Montages `sites/alpha/federation/` `sites/beta/federation/` en `sites/gamma/federation/` op hun respectievelijke werknemers samenstellen. Vermeld de gedeelde studie-identificatiecode.

```json
{
  "study": "segmentation-pilot",
  "cases": [{"image": "images/slice-001.png", "mask": "masks/slice-001.png"}]
}
```

Start de coördinator voor deze studie.

```sh
docker compose --profile federation up -d flower
```

Elke eigenaar opent **Federated training**, kiest `resnet18 / unet`, vult het aantal lokale epochs in en laat het uploadveld leeg. Er zijn precies drie ziekenhuizen nodig. Stel `FLOWER_ROUNDS` in op het afgesproken aantal rondes in het studieregister. Elke nieuwe ronde begint met het goedgekeurde gezamenlijke model.

Bij een ziekenhuisinstallatie zijn TLS en een vertrouwd deelnemersregister verplicht. Voor een afzonderlijke demonstratie met synthetische gegevens kan de beheerder leesbare bijdragen uitdrukkelijk inschakelen met `FLOWER_DEMO_INSECURE=1`. Stel `FLOWER_CA` in op de workers en `FLOWER_CA`, `FLOWER_CERT`, `FLOWER_KEY` op de coördinator. `FLOWER_ADDRESS` is het doeladres van de worker en `FLOWER_LISTEN` het luisteradres van de coördinator. [Versleutelde aggregatie en sleutelbeheer door drie ziekenhuizen](secure-aggregation.md).

De transport test heeft een echte gRPC coördinator en drie ziekenhuis processen op loopback. Het controleert dat Alpha, Beta en Gamma elke lokale training voltooien en dezelfde geaggregeerde gewichten ontvangen. Vanaf `imaging/`, lopen `uv run --locked python -m unittest discover -s tests -p test_federation_transport.py`.
