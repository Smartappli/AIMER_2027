# Hoe drie ziekenhuizen één gedeeld model ontsleutelen

[English](../secure-aggregation.md) · [Français](../fr/secure-aggregation.md) · **Nederlands** · [Deutsch](../de/secure-aggregation.md)

Alpha, Beta en Gamma willen een model trainen met beelden uit de drie ziekenhuizen. Elk ziekenhuis traint ter plaatse een kopie van hetzelfde startmodel. De modelgewichten zijn getallen. De coördinator kan met de versleutelde gewichten rekenen, bijvoorbeeld ze optellen of vermenigvuldigen met openbare aantallen. De som kan pas worden ontsleuteld wanneer alle drie de bevoegde beoordelaars toestemming hebben gegeven. Als de ziekenhuizen evenveel voorbeelden aanleveren en hun gewichten voor één parameter 2, 4 en 6 zijn, wordt het gezamenlijke gewicht 4.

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

Voer vóór de inschrijving `python -m workshop_ml.secure_round plan` uit in de beeldvormingsomgeving. Het programma telt de federatieve parameters van U-Net met ResNet-18 op basis van hun vorm en vraagt het geïnstalleerde hulpprogramma om het profiel. De standaarduitvoer vermeldt het aantal tensoren, coördinaten en blokken en het aantal bytes per versleutelde bijdrage, gewogen som en ontsleutelingsaandeel. Een bijdrage en de som zijn even groot. Gebruik bij een bekend aantal coördinaten rechtstreeks `aimer-fhe profile 16385`. Deze offline schatting betreft de protocolbestanden. Begroot tijdelijke kopieën, sleutels en transport afzonderlijk.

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

Geef elke uitwisselingsmap onder Linux een eigen bevoegde groep. Stel de setgid-bit in en gebruik een overerfbare ACL die de groep toegang geeft tot nieuwe mappen. De groep kan de gepubliceerde bestanden lezen. Alleen de betreffende beoordelaar heeft toegang tot de ondertekeningsmap. Gebruik onder Windows overerfbare rechten voor de juiste serviceaccounts op elke gedeelde map.

```sh
python -m workshop_ml.secure_round peer
```

## Elke rol op een eigen host installeren

Kopieer de [configuratie van de rekennode](../../deploy/hospital/secure-worker.yaml) naar het privébestand `compose.local.yaml` van de geïnstalleerde node. Vul in `settings.env` de TLS-hostnaam en poort van de coördinator in bij `FLOWER_ADDRESS` en hervat de installatie. Gebruik op de afzonderlijke beoordelingshost de [configuratie voor de beoordelaar](../../deploy/hospital/secure-evaluator.yaml). Combineer op het centrale portaal de [coördinatorconfiguratie](../../deploy/hospital/secure-coordinator.yaml) met het Compose-bestand van de repository. Voer de opdrachten uit vanaf de hoofdmap van de repository op de betreffende host.

Vul per rol de absolute paden in een privé-omgevingsbestand in. `FHE_ENROLLMENT_DIR` bevat alleen het goedgekeurde register `roster.json`, het beginmodel `seed.safetensors` en `flower-ca.pem`. Alle deelnemers gebruiken `FHE_PUBLIC_DIR`. Een ziekenhuis deelt `FHE_INBOX_DIR` met zijn eigen beoordelaar. Alleen de drie beoordelaars delen `FHE_REVIEW_DIR`. Elke beoordelaar vult ook de eigen `FHE_AUTHORITY_DIR`, `FHE_VALIDATION_DIR`, geregistreerde `REVIEW_SITE` en toegestane `MLFLOW_TRACKING_URI` in. De coördinator heeft het IP-adres van het studienetwerk als `FHE_BIND_ADDRESS` nodig en een eigen `FHE_TLS_DIR` met `server.pem` en `server.key`. Stel `FLOWER_STUDY` en `FLOWER_ROUNDS` in volgens het register. Koppel de gedeelde mappen vooraf via versleutelde, geauthenticeerde opslag.

Vul in het centrale omgevingsbestand bij `MODEL_REVIEW_SITES` de drie ingeschreven subdomeinnamen in, gescheiden door komma’s, bijvoorbeeld `north-hospital,university-centre,research-clinic`. Gebruik voor `HOSPITAL_WORKER_TOKENS` een privé-JSON-object dat elke PostgreSQL-schemanaam (zoals `north_hospital`) koppelt aan het eigen workertoken. Voor gewone modelbeoordelingen koppelt `REVIEW_ENDPOINTS` elke ingeschreven subdomeinnaam aan een beoordelaar met de velden `url` en `token`. Stel op een extern domein `INTERNAL_PORTAL_URL` in op het HTTPS-adres van het portaal dat de vrijgavedienst kan bereiken. De lokale demo gebruikt standaard Alpha, Beta en Gamma.

```sh
docker compose --project-directory . --env-file /private/evaluator.env -f deploy/hospital/secure-evaluator.yaml run --build --rm evaluator
docker compose --env-file /private/central.env -f compose.yaml -f deploy/hospital/secure-coordinator.yaml --profile federation up -d --build portal model-release flower
```

De beoordelaar start `evaluator-alerts` op zijn eigen host. Beide diensten delen het lokale volume `evaluator-audit`. Als MLflow offline is, probeert de dienst elke 30 seconden opnieuw te verzenden. Bewaar dit volume wanneer de diensten stoppen. Stel `MLFLOW_TRACKING_TOKEN` in als de server een token vereist. Voer bij een bestaande installatie die `/authority/quality.sqlite3` gebruikte de volgende opdracht uit op de host van de beoordelaar zodra MLflow beschikbaar is. De opdracht slaagt zodra alle waarschuwingen uit het oude logboek zijn verzonden.

```sh
docker compose --project-directory . --env-file /private/evaluator.env -f deploy/hospital/secure-evaluator.yaml run --build --rm --no-deps -e QUALITY_AUDIT_DB=/authority/quality.sqlite3 evaluator python -m workshop_ml.quality_audit --drain
```

## Storing, herstel en beveiligingsgrenzen

Elk ziekenhuis kan vrijgave tegenhouden. Een ontbrekende deelnemer, gewijzigd beleid, conflicterende handtekening of afwijkende som houdt het model tegen. Bekijk het lokale journaal en het MLflow-experiment `aimer/model-quality`. Bewaar na een storing de controle-informatie, herstel de oorzaak en schrijf een nieuwe sessie met nieuw toevalsgetal in. Verwijder nooit de rondeclaim om een tweede ontsleuteling af te dwingen. Elke ronde krijgt nieuwe sleutelbijdragen.

Het BGV-circuit in Lattigo verwerkt begrensde vaste-kommagetallen (absolute waarde maximaal 32, schaal 2²⁰), met versleutelde optelling en vermenigvuldiging met een openbaar geheel getal. Elke locatie levert 1–1.000.000 goedgekeurde voorbeelden en maximaal de helft van het effectieve gewicht. De lokale training gebeurt leesbaar in het ziekenhuis. ML-DSA-65 ondertekent de berichten. BGV steunt op wiskundige roosteraannames. De functionele tests gebruiken synthetische gegevens. Voor ziekenhuisgebruik zijn onafhankelijke cryptografische beoordeling, lokale toegangscontroles en klinische validatie nodig.

TLS authenticeert de coördinator. De versleutelde integratietest gebruikt een conventioneel testcertificaat. Voor kwantumveilige bescherming van de verbinding moet het ziekenhuis het onderhandelde transport en de opslag voor de beoordelaars afzonderlijk controleren.

[Federation](federation.md) · [Lattigo security model](https://github.com/tuneinsight/lattigo/blob/v6.3.0/SECURITY.md) · [ML-DSA / FIPS 204](https://csrc.nist.gov/pubs/fips/204/final)
