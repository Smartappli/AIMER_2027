# Hoe drie ziekenhuizen één gedeeld model ontsleutelen

[English](../secure-aggregation.md) · [Français](../fr/secure-aggregation.md) · **Nederlands** · [Deutsch](../de/secure-aggregation.md)

Stel dat Alpha, Beta en Gamma van elkaars beelden willen leren. Elk ziekenhuis traint lokaal een kopie van hetzelfde beginmodel. Een model bevat getallen, gewichten genoemd. De coördinator kan versleutelde gewichten optellen en met openbare aantallen vermenigvuldigen. Pas na toestemming van alle drie de bevoegde beoordelaars wordt de som ontsleuteld. Bij gelijke aantallen en gewichten van 2, 4 en 6 wordt het gezamenlijke gewicht 4.

```mermaid
sequenceDiagram
    participant H as Ziekenhuistrainers
    participant E as Drie onafhankelijke beoordelaars
    participant C as Coördinator
    H->>E: Model van elke locatie via privékanaal
    E->>E: Herkomst, invloed en lokale prestaties controleren
    E->>C: Ondertekende controlesommen en versleutelde bijdragen
    E->>E: Alle drie ondertekenen en ontsleutelen dezelfde som privé
    E->>E: Elk gewicht vergelijken en het nieuwe model testen
    E->>C: Vrijgave na drie overeenstemmende handtekeningen
```

## Een studiemodus kiezen

Gebruik **Federatief trainen** voor Flower-segmentatie met de timm ResNet-18-encoder en de SMP U-Net-decoder. Studies die een eigen aangepaste kopie bewaren of een model aan de volgende locatie doorgeven, delen uitdrukkelijk een goedgekeurd beginmodel. Bij de vroegere portaalmiddeling krijgt de organiserende worker afzonderlijke modellen. Op externe domeinen is versleutelde middeling standaard vereist. Stel op een lokaal portaal `FEDERATION_REQUIRE_FHE=1` in voor dezelfde beperking.

**Wie ziet wat?** Trainingsbeelden en validatiegevallen blijven in het eigen ziekenhuis. Bevoegde onafhankelijke beoordelaars kunnen alle drie de afzonderlijke modellen lezen om vergiftiging op te sporen. De coördinator ziet versleutelde bijdragen, aantallen, ondertekende controlesommen, beoordelingscijfers van het gemiddelde en het vrijgegeven model. Wie twee invoerwaarden en de exacte som kent, kan de derde afleiden. Leg deelname, toegangsrechten, bewaring en risico op samenspanning vast.

## Configuratie voor beheerders

1. Gebruik de container van de beeldvormingsdienst met `aimer-fhe`. Bouw desgewenst lokaal met Go 1.27.5 in `imaging/secureagg` met de onderstaande opdrachten. Zet `AIMER_FHE_BIN` op het absolute pad als het programma buiten het zoekpad staat. Elk ziekenhuis maakt één eigen ondertekeningsidentiteit op de beoordelingsmachine. Beveilig de privémap en verifieer publieke sleutels en vingerafdrukken van beleid langs een onafhankelijk kanaal.

```sh
go test -mod=readonly ./...
go build -mod=readonly -o /opt/aimer/bin/aimer-fhe .
```

2. Maak in de Python-omgeving van de beeldvormingsdienst de locatie-identiteit aan. Verzamel op de inschrijfmachine de drie **openbare** sleutels en goedgekeurde beleidsbestanden. Maak één deelnemersregister en bezorg een identieke vertrouwde, alleen-lezen kopie aan de locaties, coördinator en vrijgavedienst. Vervang de voorbeeldpaden door de paden van de studie.

```sh
python -m workshop_ml.secure_round identity /private/authority
python -m workshop_ml.secure_round enroll /trusted/roster.json --study segmentation-pilot \
  --baseline /trusted/seed.safetensors --policy v1 --rounds 2 \
  --hospital alpha /trusted/alpha.pub /trusted/alpha-policy.json \
  --hospital beta /trusted/beta.pub /trusted/beta-policy.json \
  --hospital gamma /trusted/gamma.pub /trusted/gamma-policy.json
```

| Instelling | Wie deze nodig heeft en waarom |
| --- | --- |
| `FHE_ROSTER`, `FHE_PUBLIC_EXCHANGE` | Alle vier de rollen. De studieruimte bevat ondertekende berichten, versleutelde bijdragen en goedgekeurde gemiddelden. |
| `FLOWER_BASELINE` | Coördinator, trainers en beoordelaars. Gebruik hetzelfde gecontroleerde oorspronkelijke safetensors-bestand. |
| `FHE_SITE_INBOX` | Alleen de trainer en beoordelaar van één ziekenhuis. Bevat het te beoordelen model. |
| `FHE_REVIEW_EXCHANGE` | Alleen de drie beoordelaars. Bevat leesbare kandidaatmodellen, ontsleutelingsbijdragen en het voorgestelde gemiddelde. |
| `FHE_SITE_STATE`, `REVIEW_SITE`, `REVIEW_ROOT`, `QUALITY_AUDIT_DB` | Per beoordelaar de afgeschermde signeersleutel en rondehistoriek, geregistreerde sitenaam, alleen-lezen validatiegegevens en het duurzame alarmjournaal. Stel `MLFLOW_TRACKING_URI` in voor aflevering. |

3. Isoleer de mappen met afzonderlijke volumes, toegangsidentiteiten, versleutelde opslag en geauthenticeerd transport. Het doelbestandssysteem moet atomaire publicatie via harde koppelingen ondersteunen. De coördinator mag de beoordelaarsruimte, lokale inboxen en sleutelmappen niet kunnen lezen. Configureer `FLOWER_STUDY`, `FLOWER_ROUNDS`, `HOSPITAL_HOST` van de worker, TLS en de eigen dataset volgens de federatiegids. Start één beoordelaar per locatie en de coördinator. Elke eigenaar start dezelfde studie.

```sh
python -m workshop_ml.secure_round peer
```

## Storing, herstel en beveiligingsgrenzen

Elk ziekenhuis kan vrijgave tegenhouden. Een ontbrekende deelnemer, gewijzigd beleid, conflicterende handtekening of afwijkende som houdt het model tegen. Bekijk het lokale journaal en het MLflow-experiment `aimer/model-quality`. Bewaar na een storing de controle-informatie, herstel de oorzaak en schrijf een nieuwe sessie met nieuw toevalsgetal in. Verwijder nooit de rondeclaim om een tweede ontsleuteling af te dwingen. Elke ronde krijgt nieuwe sleutelbijdragen.

Het BGV-circuit in Lattigo verwerkt begrensde vaste-kommagetallen (absolute waarde maximaal 32, schaal 2²⁰), met versleutelde optelling en vermenigvuldiging met een openbaar geheel getal. Elke locatie levert 1–1.000.000 goedgekeurde voorbeelden en maximaal de helft van het effectieve gewicht. De lokale training gebeurt leesbaar in het ziekenhuis. ML-DSA-65 ondertekent de berichten. BGV steunt op wiskundige roosteraannames. De functionele tests gebruiken synthetische gegevens. Voor ziekenhuisgebruik zijn onafhankelijke cryptografische beoordeling, lokale toegangscontroles en klinische validatie nodig.

[Federation](federation.md) · [Lattigo security model](https://github.com/tuneinsight/lattigo/blob/v6.2.0/SECURITY.md) · [ML-DSA / FIPS 204](https://csrc.nist.gov/pubs/fips/204/final)
