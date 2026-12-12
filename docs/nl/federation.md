<a id="train-across-hospitals"></a>

# Samen een model trainen in meerdere ziekenhuizen

[English](../federation.md) · [Français](../fr/federation.md) · **Nederlands** · [Deutsch](../de/federation.md)

De werkplaats ondersteunt zelfstandig verder trainen, opeenvolgend trainen en federatief middelen met Flower. Elke eigenaar geeft toestemming voor de training bij de eigen instelling. De lokale worker leest de annotaties uit de map die daar is aangekoppeld.

De [architectuurgids](architecture.md#cross-institution-training-and-release) beschrijft de taken van het portaal, de workers en de drie onafhankelijke modelbeoordelaars.

<a id="start-a-cross-hospital-study"></a>

## Een studie met meerdere ziekenhuizen starten

1. Train een segmentatie- of telmodel in de werkplaats voor beeldvorming. U kunt ook beginnen met het model van een afgeronde federatieve segmentatietraining. Een telrapport bevat alleen detecties. Om verder te trainen hebt u de opgeslagen modelgewichten nodig.
2. Open bij **Studies tussen instellingen → Een getraind model delen** het formulier om een getraind model te delen. Kies het startmodel, de trainingsmodus en het profiel voor de detectie van vergiftiging. Geef in de juiste volgorde de domeinen op van de deelnemende ziekenhuizen, onderzoekscentra, universiteiten of teams. Het portaal bewaart een private, alleen-lezen kopie van de gekozen modelgewichten.
3. Elke deelnemer meldt zich aan op het uitgenodigde subdomein en opent de studie. De eigenaar vult de naam van een voorbereide lokale dataset en het aantal trainingsepochen in. Op de studiepagina ziet u de voortgang per instelling. De plaatselijke eigenaar kan een mislukte stap opnieuw starten.

Klap de vergelijking open voor de resultaten op dezelfde 20 synthetische testreeksen. V2 detecteerde 719 van 960 incidenten en gaf 118 valse alarmen in 960 schone rondes. V3 detecteerde 700 incidenten en gaf 84 valse alarmen. Het profiel geldt voor alle deelnemers en rondes. De organisator kan het wijzigen tot de eerste trainingsopdracht is aangemaakt. Bestaande studies behouden hun ingeschreven beleid, tenzij de organisator vóór de training een profiel kiest. Elk ziekenhuis moet de gekozen regels goedkeuren voordat het startmodel wordt gevalideerd. [Profielen instellen](model-validation.md#study-poisoning-profiles) · [Benchmark](benchmark.md#three-hospital-poisoning-detection)

| Trainingsvorm | Begingewichten bij B | Begingewichten bij C | Wie kan het resultaat downloaden? |
| --- | --- | --- | --- |
| Individuele versies | Oorspronkelijk checkpoint van A | Hetzelfde checkpoint van A | Elke eigenaar kan de eigen versie downloaden en die desgewenst delen in een nieuwe studie. |
| Eén opeenvolgend getraind model | Oorspronkelijk checkpoint van A | Versie die B heeft getraind | Na de laatste stap kunnen de organisator en de uitgenodigde instellingen het gezamenlijke checkpoint downloaden. |
| Federatief middelen met Flower | Het startmodel in de eerste ronde, daarna het resultaat van de vorige ronde | Dezelfde begingewichten als B voor die ronde | Na het afgesproken aantal rondes kunnen de organisator en deelnemers het gezamenlijke model downloaden. |

Open de **Bijdragegeschiedenis** voor elke geregistreerde trainings- of aggregatieopdracht, de verantwoordelijke instelling en de huidige status. Bij opeenvolgende training volgen de stappen de volgorde van de uitnodigingen. Bij een Flower-studie toont elke ronde de lokale trainingen, gevolgd door de aggregatie zodra die opdracht is aangemaakt. Dit onderscheid volgt uit de lokale updates en de herhaalde middeling die McMahan en collega’s beschrijven. Wie een opdracht opnieuw start, ziet de nieuwe status op dezelfde regel. De eigenaar van de opdracht kan de validatiekaart openen zodra er een rapport beschikbaar is voor het voltooide model of het model in quarantaine. [McMahan et al., AISTATS 2017](https://proceedings.mlr.press/v54/mcmahan17a.html)

Het portaal kan voor een lokale demonstratie het gemiddelde van modelbestanden berekenen. De organiserende worker kan dan de individuele bijdragen lezen. Kies voor vertrouwelijke samenwerking **Federatief trainen** en registreer drie onafhankelijke beoordelaars. [Versleutelde aggregatie](secure-aggregation.md)

Vóór de training kan de organisator het model, de trainingsvorm, de deelnemers en hun volgorde wijzigen. Uitgenodigde instellingen kunnen een openstaande uitnodiging weigeren. Annulering beëindigt wachtende en lopende taken en blokkeert nieuwe trainingen. De studiepagina houdt de voortgang per instelling bij. Bevoegde medewerkers kunnen studies opzoeken, deelnemers bekijken en geselecteerde studies annuleren in het centrale Django-beheerscherm.

Een ziekenhuisworker kan uploads van afdelingen verwerken. Voor training op een aangekoppelde dataset heeft het team een eigen worker, toegangstoken en gekoppelde map nodig. Deelnemers wisselen alleen modeltensoren uit. De toegewezen worker krijgt via een ondertekende invoer-URL toegang tot het gekozen checkpoint. Beelden, annotaties, het casusmanifest en het te downloaden privéresultaat blijven afgeschermd bij het ziekenhuis van oorsprong.

<a id="prepare-a-dataset-at-each-participating-site"></a>

## Op elke deelnemende locatie een dataset voorbereiden

<a id="reserve-a-training-device"></a>

### Reserveer een trainingsapparaat

Kies als eigenaar **Automatisch**, **CPU**, **GPU** of **NPU** in de werkplaats voor beeldvorming of bij de inschrijving voor een studie. Elk ziekenhuis kiest zijn eigen apparaat. Flower bewaart die keuze voor volgende rondes. Onder **Rekencapaciteit** ziet u de lokale wachtrij, de lopende taken en de apparaten die de bevoegde workers melden. Afdelingen zien bij uploads ook de gedeelde capaciteit van hun moederinstelling.

Bij automatische selectie krijgt de beschikbare trainingsversneller met het meeste gemelde vrije geheugen voorrang. Een CPU-knooppunt laat een automatische training over aan een beschikbaar knooppunt met versneller binnen dezelfde instelling. Zijn alle versnellers op een host bezet, dan blijft de automatische training in de wachtrij. Bij een expliciet GPU- of NPU-verzoek wacht de taak totdat een geschikte trainingsversneller vrijkomt. De planner start de oudste uitvoerbare taak. Andere taken kunnen dus doorgaan terwijl een aanvraag wacht. Voor telrapporten en het middelen van checkpoints is een afzonderlijke CPU-plaats beschikbaar.

De worker herkent CUDA- en ROCm-GPU’s, Intel XPU, Apple Metal en Ascend-NPU’s via PyTorch. Intel OpenVINO-NPU’s staan als inferentieapparaat in het overzicht. Op Windows en Linux krijgen apparaten die alleen via hun stuurprogramma zichtbaar zijn een eigen status. Per trainingsplaats start de worker één geïsoleerd proces, begrensd door het beschikbare aantal CPU’s en `WORKER_MAX_JOBS` (standaard 8). `WORKER_MIN_FREE_MIB` is standaard 512 en geldt wanneer de backend vrij geheugen rapporteert. Het benodigde geheugen hangt af van het model, de batchgrootte en de invoerafmetingen. [PyTorch CUDA](https://docs.pytorch.org/docs/stable/cuda.html) · [Intel XPU](https://docs.pytorch.org/docs/stable/notes/xpu.html) · [Apple Metal](https://docs.pytorch.org/docs/stable/notes/mps.html) · [Ascend PyTorch](https://github.com/Ascend/pytorch) · [OpenVINO NPU](https://docs.openvino.ai/2026/openvino-workflow/running-inference/inference-devices-and-modes/npu-device.html)

De standaardomgevingen voor Linux en Windows gebruiken vastgelegde CPU-wheels. Voor hardwareversnelling op een Docker-worker installeert u het juiste stuurprogramma op de host. Geef de worker uitsluitend toegang tot de apparaten van dat ziekenhuis en bouw hem met de bijbehorende PyTorch-distributie. Stel bijvoorbeeld `ALPHA_TORCH_ACCELERATOR=cu134` in voor NVIDIA CUDA of `xpu` voor Intel en bouw `alpha-worker` opnieuw. De image installeert de versnellervarianten van de vastgelegde PyTorch- en torchvision-versies uit de officiële wheel-index. Installeer op een native systeem het bijbehorende paar wheels in de workeromgeving. Ascend vereist ook een compatibele CANN-runtime en PyTorch-uitbreiding. [PyTorch-wheelindex](https://download.pytorch.org/whl/)

Deze Compose-override wijst GPU 0 van een NVIDIA-host toe aan Alpha.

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

Geef op Linux voor Intel de rendernode via `devices` door aan Compose, bijvoorbeeld `/dev/dri/renderD128:/dev/dri/renderD128`. Geef de worker toestemming om het apparaat te openen. Gebruik een aparte `WORKER_NODE_ID` voor elk fysiek knooppunt van een instelling. Workerprocessen die dezelfde apparaatnaamruimte delen, gebruiken dezelfde ID. Wijs verschillende fysieke apparaten toe aan verschillende ziekenhuizen en houd de zichtbare apparaatvolgorde gelijk op alle replica’s. Controleer na het starten van de worker de trainingsstatus onder **Rekencapaciteit**. [GPU’s reserveren in Compose](https://docs.docker.com/compose/how-tos/gpu-support/) · [Resourcegebruik](observabilite.md#worker-resources-and-network-traffic)

Controleer de versneller met een synthetisch beeld. Stel `AIMER_TEST_TRAIN_DEVICE` in op een apparaat-ID uit het overzicht van de worker, bijvoorbeeld `xpu:0`. Voer in de workeromgeving vanuit `imaging/` de opdracht `python -m unittest discover -s tests -p test_worker.py` uit. De segmentatietest traint een timm/SMP-model en opent het opgeslagen checkpoint.

Op de Windows-testhost trainde PyTorch 2.15.0+xpu een SMP U-Net met een timm ResNet-18-encoder gedurende één epoche op twee synthetische beelden van 128 × 128 pixels. De Intel Arc 140T meldde een piekgebruik van 277,84 MiB. OpenVINO 2026.5 herkende ook de Intel AI Boost-NPU en voerde daarmee een afzonderlijke synthetische inferentietest uit. De werkplaats toont voor deze NPU alleen ondersteuning voor inferentie.

<a id="mount-the-local-training-data"></a>

### Lokale trainingsgegevens beschikbaar maken

Koppel een privémap met datasets aan en stel op de worker `SITE_DATASETS_DIR` in. De Compose-configuratie gebruikt `/site/datasets`. Vult een eigenaar `histology` in, dan kiest de worker `/site/datasets/histology/`. Elk ziekenhuis kan zijn eigen lokale naam gebruiken.

Plaats voor segmentatie met timm/SMP het volgende `manifest.json` in de geselecteerde map. Geef de bestandspaden relatief ten opzichte van die map op.

```json
{"cases": [{"image": "images/field-01.png", "mask": "masks/field-01.png"}]}
```

Lever voor detectie of instantiesegmentatie met Ultralytics een `data.yaml`, beeldmap en bijbehorende YOLO-labelbestanden aan. Gebruik begrenzingskaders voor detectie en polygonen voor instantiesegmentatie. De trainingsindeling en klassevolgorde moeten overeenkomen met de vertrouwde lokale detectorarchitectuur in `COUNT_WEIGHTS`. Instellingen wisselen checkpoints uit in safetensors-formaat. De lokale, vertrouwde modelsjabloon bepaalt de architectuur.

```yaml
train: images/train
names: [cell, marker]
```

Plaats de beelden in `images/train/` en de labels in `labels/train/`. **Telmodel trainen** maakt van deze dataset een deelbaar checkpoint. `COUNT_TRAIN_SIZE` bepaalt de lokale trainingsresolutie en staat standaard op 640 pixels.

<a id="standalone-flower-grpc-deployment"></a>

## Flower zelfstandig via gRPC draaien

Elk ziekenhuis traint op eigen beelden een U-Net van SMP met een ResNet-18-encoder van timm. Bij een versleutelde studie beoordelen bevoegde beoordelaars de drie voorgestelde modellen. De coördinator krijgt versleutelde bijdragen en de informatie die nodig is om het gemiddelde te berekenen. Alle drie de ziekenhuizen moeten instemmen. Elke worker bewaart hetzelfde vrijgegeven model.

Maak voor elke instelling een eigen `manifest.json` in `FEDERATION_DATA_DIR`. Compose koppelt `sites/alpha/federation/`, `sites/beta/federation/` en `sites/gamma/federation/` aan bij de respectieve workers. Vermeld dezelfde studie-ID in elk manifest.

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

Elke eigenaar opent **Federatief trainen**, kiest `resnet18 / unet`, vult het aantal lokale epochs in en laat het uploadveld leeg. Er zijn precies drie ziekenhuizen nodig. Stel `FLOWER_ROUNDS` in op het afgesproken aantal rondes in het studieregister. Elke nieuwe ronde begint met het goedgekeurde gezamenlijke model.

Bij een ziekenhuisinstallatie zijn TLS en een vertrouwd deelnemersregister verplicht. Voor een afzonderlijke demonstratie met synthetische gegevens kan de beheerder leesbare bijdragen uitdrukkelijk inschakelen met `FLOWER_DEMO_INSECURE=1`. Stel `FLOWER_CA` in op de workers en `FLOWER_CA`, `FLOWER_CERT`, `FLOWER_KEY` op de coördinator. `FLOWER_ADDRESS` is het doeladres van de worker en `FLOWER_LISTEN` het luisteradres van de coördinator. [Versleutelde aggregatie en sleutelbeheer door drie ziekenhuizen](secure-aggregation.md).

De transporttest start op het loopbackadres een echte gRPC-coördinator en drie ziekenhuisprocessen. De test controleert of Alpha, Beta en Gamma hun lokale training voltooien en dezelfde gemiddelde modelgewichten ontvangen. Voer vanuit `imaging/` de opdracht `uv run --locked python -m unittest discover -s tests -p test_federation_transport.py` uit.
