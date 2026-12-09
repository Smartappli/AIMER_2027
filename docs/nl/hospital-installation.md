# Het atelier in een ziekenhuis installeren

[English](../hospital-installation.md) · [Français](../fr/hospital-installation.md) · **Nederlands** · [Deutsch](../de/hospital-installation.md)

De ICT-dienst van het ziekenhuis voert de installatie uit. Bent u uitgenodigd voor een bestaand portaal, open dan het instellingsadres uit de uitnodiging. Open onder Windows `install-hospital.cmd`. Start op macOS of Linux `./install-hospital.command` vanuit de projectmap. De assistent opent in de lokale browser. Laat het terminalvenster open en kies uw taal.

De assistent heeft standaard toegang tot de persoonlijke map van de beheerder. Stel vóór het starten `AIMER_INSTALLER_ROOTS` in voor afzonderlijke volumes. Geef bestaande absolute mappaden op, gescheiden door `;` op Windows of `:` op Linux en macOS. De lijst geldt ook voor handmatig ingevoerde paden.

```mermaid
flowchart TD
    Q{"Heeft dit ziekenhuis al een AIMER-portaal?"}
    Q -->|Nee| P["Zelfstandig portaal: accounts, opslag en rekenwerk"]
    Q -->|Ja| N["Rekenknooppunt: aansluiten bij bestaand portaal"]
    P --> R["Bestemming en toegang controleren"]
    N --> R
    R --> F["Alleen voorbereiden: privéconfiguratie schrijven"]
    R --> D["Installeren: diensten bouwen en starten"]
```

## Wat elke keuze verandert

| Keuze | Wanneer kiezen | Gevolg op deze machine |
| --- | --- | --- |
| Zelfstandig portaal | De instelling wil een eigen portaal. | Draait accounts, databank, catalogus, opslag en een worker. De instelling beheert back-ups, toegangen, TLS en sleutels. |
| Rekenknooppunt | Een bestaande installatie heeft extra rekencapaciteit nodig. | Leest een lokale gegevensmap, maakt uitgaande HTTPS-verbindingen en stuurt resultaten naar het portaal. Een token van het ziekenhuis is nodig. |
| Alleen voorbereiden | DNS, certificaten of Docker zijn nog in voorbereiding. | Schrijft configuratie en geheimen buiten de projectmap. U kunt ze nakijken en later starten. |
| Installeren | Docker Compose en een Linux-containerengine zijn beschikbaar. | Downloadt of bouwt ook images en start diensten. De eerste bouw vereist schijfruimte en netwerktoegang. |

## Zelfstandig portaal, stap voor stap

1. Vul de instellingsnaam, een kort subdomein zoals `north-hospital`, het beheerdomein en twee verschillende e-mailadressen in. De beheerder beheert instellingen. De eigenaar beheert het team, de studies en de taken van deze werkruimte.
2. Kies een nieuwe privé-installatiemap buiten de projectmap en buiten bestaande gegevensvolumes. Beperk de toegangsrechten tot beheerders, ook via Windows-ACL’s. De map bevat de versleutelde toegangsgegevens in `credentials.enc`. De worker krijgt alleen-lezen toegang tot de gegevensmap.
3. Gebruik voor een proef `localhost` en twee verschillende vrije poorten. Voor de instelling laat u de DNS-namen voor beheer en ziekenhuis naar de proxy verwijzen. Pas `ingress.nginx.conf.example` aan voor het TLS-certificaat. Portaal en gateway luisteren op loopback. Kies zo nodig de private certificaatbundel voor de worker.
4. Lees het overzicht en kies een actie. De installatie migreert PostgreSQL 19, maakt de instelling aan, activeert RustFS-versiebeheer, start de catalogus en controleert de worker. Bij een proef op poort 8000 opent de eigenaar `http://north-hospital.localhost:8000/workshop/` en de beheerder `http://localhost:8000/admin/`. Registreer vóór gebruik met medische dossiers de instellingssleutels in `keys/registry.json` onder het numerieke tenant-ID, koppel de KMS-dienstidentiteit en kies **Medische opslag controleren** voor een synthetische test.

## De eerste inloggegevens opvragen en de sleutel bewaren

Het installatieprogramma versleutelt de portaalwachtwoorden en het token van de worker met AES-256-GCM. De sleutel van de beheerder staat standaard in `~/.aimer/installer.key`. Wilt u een sleutel van uw instelling gebruiken, stel dan vóór het starten `AIMER_INSTALLER_KEY_FILE` in op het pad naar een extern bestand dat de 32 ruwe bytes van de sleutel bevat. De grafische assistent en de terminal moeten dezelfde sleutel gebruiken. Bewaar een afgeschermde back-up van de sleutel apart van de installatiemap. Voor herstel hebt u beide nodig.

Docker ontvangt de toegangsgegevens voor elke dienst. Beheerders van de Docker-engine kunnen de gebruikte geheimen lezen. Beperk ook de toegang tot containerexports en back-ups van de host.

Voor een optioneel wachtwoord gebruikt u `uv run --locked python -m tools.install_hospital --directory /srv/aimer/north credential-set SMTP_PASSWORD`. De invoer is afgeschermd. Gewone instellingen zoals `FLOWER_ADDRESS` blijven in `settings.env`.

Voer vanuit de projectmap de volgende opdracht uit in een afgeschermde interactieve terminal. Vervang het voorbeeldpad door uw installatiemap. Gebruik `owner-password` voor de eigenaar van de werkruimte of `worker-token` voor een rekenknooppunt.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north credential admin-password
```

Voor een installatie uit een oudere versie maakt u eerst een back-up van de privé-installatiemap. Voer vervolgens `uv run --locked python -m tools.install_hospital --directory /srv/aimer/north migrate-credentials` uit voor u de installatie hervat. De bestaande toegangsgegevens blijven geldig. Als de sleutel verloren gaat, zet u de afzonderlijke back-up terug.

## Een rekenknooppunt aansluiten

Vul de exacte HTTPS-oorsprong van het portaal in. Controleer de hostnaam bij de beheerder voordat u het token invoert. Kies een unieke knooppunt-ID en een lokale gegevensmap voor goedgekeurde studies. De worker ziet deze als `/site`. Plaats trainingsgegevens in `datasets/` en federatieve manifesten in `federation/`. Start de worker en bekijk de verbinding, apparaten en wachtrij op het eigenaarsdashboard. De standaardworker gebruikt de CPU. Voor GPU of NPU zijn een geschikte driver, runtime, apparaattoegang en trainingsbackend nodig.

## Hervatten, controleren, stoppen en back-ups maken

Kies na een storing of herstart **Installatie hervatten** en de map met `hospital.json`. Lees de mislukte stap in het startvenster, herstel de oorzaak en hervat vanuit dezelfde map om toegang en volumes te behouden. Hieronder staan Unix-voorbeelden. De interface start ook met `uv run --locked python -m tools.install_hospital gui`.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north status
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north up
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north check
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north check --medical
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north stop
```

Stoppen behoudt de volumes. Maak back-ups van PostgreSQL, objectversies, privéconfiguratie en sleutelregister. Oefen herstel met de sleutelbeheerders van het ziekenhuis. Aanvullende Compose-instellingen horen in de private `compose.local.yaml`. De assistent installeert portaal of knooppunt. Versleutelde ziekenhuisstudies vereisen aparte inschrijving en beoordelaars. [Sleutelbeheer](medical-records.md) · [Federatie instellen](secure-aggregation.md) · [Beheer](exploitation.md)
