# Het atelier in een ziekenhuis installeren

[English](../hospital-installation.md) · [Français](../fr/hospital-installation.md) · **Nederlands** · [Deutsch](../de/hospital-installation.md)

De ICT-dienst installeert het portaal voor het ziekenhuis. Bent u uitgenodigd voor een bestaand portaal? Open dan het adres van uw instelling uit de uitnodiging. Voor een nieuwe installatie opent u onder Windows `install-hospital.cmd`. Start op macOS of Linux `./install-hospital.command` vanuit de projectmap. De installatieassistent opent in uw browser. Laat het terminalvenster open en kies uw taal.

De assistent heeft standaard toegang tot de persoonlijke map van de beheerder. Stel vóór het starten `AIMER_INSTALLER_ROOTS` in voor afzonderlijke volumes. Geef bestaande absolute mappaden op, gescheiden door `;` op Windows of `:` op Linux en macOS. De lijst geldt ook voor handmatig ingevoerde paden.

## Starten met een pakket voor uw systeem

Controleer eerst de GitHub-attestatie van het Windows-zipbestand. Open [PowerShell](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/get-authenticodesignature) in een nieuwe, lege map en geef op verzoek het volledige pad naar datzelfde zipbestand op. Pak het uit en controleer de handtekening voordat u het installatieprogramma start. Controleer de status `Valid`, de aanwezigheid van een tijdstempelcertificaat en de exacte uitgeversnaam die uw beheerder apart heeft meegedeeld.

```powershell
$archive = Read-Host 'Volledig pad naar het gecontroleerde zipbestand'
Expand-Archive -LiteralPath $archive -DestinationPath . -ErrorAction Stop
$sig = Get-AuthenticodeSignature -LiteralPath .\aimer\aimer.exe
$sig.Status
$sig.SignerCertificate.Subject
$sig.TimeStamperCertificate.Subject
```

Het nieuwe Windows-installatieprogramma controleert na de GitHub-verificatie de ingebouwde Authenticode-handtekening. Bij de overstap moet de uitgeversnaam overeenkomen met die van het actieve programma. Oudere, niet-ondertekende versies kunnen deze vergelijking niet uitvoeren. Controleer het eerste ondertekende pakket afzonderlijk vóór de migratie. Het offline GitHub-bewijs levert de Windows-vertrouwensketen niet. Voeg een test-CA nooit aan de vertrouwde Windows-certificaten toe.

Open `aimer.exe` in Windows zodra alle controles geslaagd zijn. Pak in Linux of macOS het volledige gecontroleerde archief uit en voer `./aimer` uit in de uitgepakte map `aimer`. Laat `app` en `_internal` naast het uitvoerbare bestand staan. [PyInstaller](https://pyinstaller.org/en/stable/runtime-information.html) levert Python en de bibliotheken van de assistent mee. Voor het bouwen van de images hebt u nog Docker, Compose en netwerktoegang nodig. Vervang in de opdrachten hieronder `uv run --locked python -m tools.install_hospital` door dit programma. In een voorbereide map controleert `validate` de Compose-configuratie zonder diensten te starten.

Bouw het pakket op het doelsysteem met `uv run --managed-python --locked --only-group installer python tools/build_hospital_package.py --output packages --compose`. De workflow **Native hospital installers** maakt ook testpakketten. De Git-tree in `version.json` identificeert de broncode. Het bijgevoegde SHA-256-bestand helpt overdrachtsfouten te vinden. Controleer de herkomst apart vóór ingebruikname.

## Een nieuwe machine controleren

Kies in de assistent **Deze computer controleren** voordat u een e-mailadres of token invoert. De controle gebruikt alleen de doelmap, de installatiemodus en bij een portaal beide poorten. De assistent controleert de toegang tot de schijf, Docker in de modus voor Linux-containers en Compose. Kies bij een bezette poort **Poort wijzigen** om naar het juiste veld te gaan. Vul een vrije poort in en controleer opnieuw. **Installeren** herhaalt de controles voordat er bestanden voor een nieuwe locatie worden geschreven. **Alleen voorbereiden** werkt ook zonder Docker. Gebruik `doctor` hieronder voor capaciteitsdrempels of netwerktests.

Onderbreekt een proxy met TLS-inspectie de downloads van Go of Python, vraag dan het openbare CA-certificaat in PEM-formaat aan de IT-dienst. Controleer de vingerafdruk via een onafhankelijk kanaal. Bewaar het bestand buiten de broncode. Stel in dezelfde terminal vóór `up` of `update apply` de variabele `AIMER_BUILD_CA_FILE` in op het absolute pad.

```powershell
$env:AIMER_BUILD_CA_FILE = "C:\AIMER-IT\proxy-ca.pem"
```

```sh
export AIMER_BUILD_CA_FILE=/etc/aimer/proxy-ca.pem
```

[BuildKit](https://docs.docker.com/build/building/secrets/) koppelt het certificaat alleen voor de installatie van afhankelijkheden. Go en [uv](https://docs.astral.sh/uv/concepts/authentication/certificates/) gebruiken een tijdelijke bundel met dit certificaat en de systeemcertificaten van de image. De [vingerafdruk maakt oude cachegegevens ongeldig](https://docs.docker.com/build/cache/invalidation/) als de CA verandert. Lever geen privésleutel aan. `--ca-file` configureert de actieve rekennode afzonderlijk. Docker gebruikt zijn eigen vertrouwde certificaten om images op te halen.

Zorg voor de broncode, uv, Docker en de Compose-plug-in met Linux-containers. Het startprogramma werkt ook met Python 3.15 en cryptography. Voer de opdracht uit in de hoofdmap van het project. Kies een map die nog niet bestaat. Gebruik in Windows een privépad op uw eigen schijf.

```sh
uv run --locked --no-dev python -m tools.install_hospital --directory /srv/aimer/north doctor
```

De controle maakt geen bestanden in de doelmap en genereert geen inloggegevens. Pas de twee lokale poorten aan met `--port` en `--gateway-port` of sla de poortcontrole over met `--node`. Geef uw eigen grenzen in MiB op met `--min-disk-mib` en `--min-memory-mib`. Beide staan standaard op nul. De vrije ruimte geldt voor de doelschijf. Docker kan een andere schijf gebruiken. De geheugenwaarde komt van de [Docker-engine](https://docs.docker.com/reference/cli/docker/system/info/). Een herkend apparaat of stuurprogramma garandeert nog geen werkende hardwareversnelling.

Met `--online` test u directe verbindingen via [TLS 1.2 of hoger](https://www.rfc-editor.org/rfc/rfc8996.html) met registry-1.docker.io, ghcr.io en pypi.org. De proxy of de engine kan een andere route gebruiken. Zonder deze optie worden die verbindingen overgeslagen. Gebruik `--json` voor automatisering. Afsluitcode 1 wijst op een mislukte controle. Los het gemelde probleem op voordat u de assistent opent.

Behoud de toegangsrechten van de installatie wanneer u images vanuit een privémap bouwt. [Docker neemt de bestandsrechten over](https://docs.docker.com/reference/dockerfile/#copying-from-the-build-context) uit de lokale bouwcontext. Met `umask 077` kan `manage.py` in de image eigendom van root zijn met modus `0600`. De images maken hun kopieën van de openbare programmabestanden leesbaar voor services zonder verhoogde rechten. De rechten van de hostbestanden, de beheerderssleutel en de aanmeldgegevens blijven gelijk. Meldt een oudere image `Permission denied` voor `/app/manage.py`, bouw deze dan opnieuw met een pakket dat deze correctie bevat. Geef het serviceaccount geen extra rechten.

## De eerste start oefenen

Voer deze opdracht uit in de hoofdmap van het project op een tijdelijke Ubuntu-machine met uv, Docker en Compose. Houd poorten 8000 en 8002 vrij en reserveer tijd om de images voor het eerst te bouwen.

```sh
uv run --locked --no-dev python -m tools.smoke_hospital
```

De workflow **Hospital installation** voert dezelfde proef uit op een [machine van GitHub](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners). Het script maakt een tijdelijke sleutel en een fictief ziekenhuis, controleert de rekennode en het versiebeheer van de opslag, meldt zich aan als eigenaar en opent het atelier. Na het stoppen en herstarten herhaalt het de controles met de oorspronkelijke inloggegevens. Het verwijdert het eigen project en de volumes. De gebouwde images kunnen op de machine achterblijven. De proef geldt voor de lokale CPU-configuratie. Test het TLS-certificaat en de medische sleutels van uw instelling afzonderlijk.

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

Laad het Nginx-sjabloon in de `http`-context. Voor het portaal en de gateway registreert `/var/log/nginx/aimer-access.log` de tijd, de ingestelde site, een door Nginx gegenereerde aanvraag-ID, de methode, de status, de grootte van de antwoordinhoud en de duur. Het formaat sluit IP-adressen, URL’s, verwijzende pagina’s, cookies en autorisatieheaders uit. Controleer bij bestaande installaties de actieve `access_log`-richtlijnen, bestandsrechten en logrotatie. Voer `nginx -t` uit voordat u de configuratie herlaadt. Foutlogboeken, logverzamelaars en archieven hebben eigen instellingen. [Nginx](https://nginx.org/en/docs/http/ngx_http_log_module.html) · [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#data-to-exclude)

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

## Een gestopt systeem kopiëren en het herstel oefenen

Kies een afgeschermde, permanente map buiten de tijdelijke systeemmappen. Het installatieprogramma plaatst een klein bestand `.aimer-mount` in elke lokale map `keys`, `trust` en `data` die het beheert. Bewaar die bestanden ook vóór de eerste sleutelregistratie. Externe datasets blijven ongemoeid.

Gebruik `status` en `stop` als een beheerde map verdwijnt. U kunt de onvolledige installatie niet starten of er een nieuwe back-up van maken. U kunt de oorspronkelijke map terughalen uit een gecontroleerde kopie, inclusief `keys/registry.json` als er sleutels zijn geregistreerd. U kunt ook met `restore` een volledige back-up in een nieuwe map herstellen, zoals hieronder beschreven. Daarvoor is de beschadigde installatie niet nodig. Laat die uitgeschakeld. Een lege map vervangt het sleutelregister niet. Voer `validate` uit en na de herstart `check --medical` voordat u het klinische gebruik hervat.

Wacht tot de taken en federatieve rondes klaar zijn. Stop alle diensten, ook de optionele, en laat ze tijdens de kopie uitgeschakeld. Een [bestandskopie van PostgreSQL](https://www.postgresql.org/docs/current/backup-file.html) vereist een consistente set bestanden. Kies een nieuwe privémap buiten de broncode, de installatie en de externe gegevens. Docker gebruikt [Restic 0.20.0](https://hub.docker.com/r/restic/restic/tags?name=0.20.0) met een vaste imagehash. Download de image zo nodig vóór het onderhoud.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north stop
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north backup /secure/north-01
```

De versleutelde kopie omvat de privémap, het sleutelregister en de lokale permanente Compose-volumes. Regel afzonderlijke voorzieningen voor externe gegevens, de beheerderssleutel, externe sleuteldiensten en images. Een los rekenknooppunt heeft geen portaalvolumes. De opdracht weigert aangepaste Compose-configuraties. Het wachtwoord wordt afgeleid van de beheerderssleutel. Bewaar deze sleutel apart. Wacht tot `complete` verschijnt voordat u de hele back-up naar een andere machine kopieert. Het installatieprogramma voert [`restic check --read-data`](https://restic.readthedocs.io/en/stable/045_working_with_repos.html#checking-integrity-and-consistency) uit vóór het maken van deze markering en vóór het herstel. Houd rekening met de tijd om alle gegevens te lezen.

Gebruik dezelfde softwareversie, compatibele images en de oorspronkelijke sleutel. Kies een nieuwe map. Controleer externe paden en houd het oorspronkelijke systeem uitgeschakeld voordat u `up` uitvoert. Beide projecten gebruiken dezelfde ziekenhuisidentiteit, hetzelfde rekenknooppunt en dezelfde poorten.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/recovered restore /secure/north-01
uv run --locked python -m tools.install_hospital --directory /srv/aimer/recovered up
uv run --locked python -m tools.install_hospital --directory /srv/aimer/recovered check
```

Restic controleert de herstelde bestanden. Het herstel maakt afzonderlijke volumes en laat het oorspronkelijke systeem intact. Meld u aan, open een bekend testdossier en voer met de instelling `check --medical` uit voordat u weer medische gegevens verwerkt. Laat beide systemen bij problemen uitgeschakeld tijdens het onderzoek. De Ubuntu-proef controleert na het herstel een databaserij en twee versies van een fictief object.

## Een update zoeken en klaarzetten

**Voor releasebeheerders.** Beveilig de GitHub-omgeving `windows-signing` met goedkeuring en een implementatieregel die alleen `main` toestaat. Koppel de federatieve Azure-identiteit via [OIDC](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-azure) aan deze repository en omgeving. Beperk het ondertekeningsrecht tot het gekozen [Microsoft Artifact Signing-profiel](https://github.com/Azure/artifact-signing-action). Stel in deze GitHub-omgeving de variabelen `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AIMER_SIGNING_ENDPOINT`, `AIMER_SIGNING_ACCOUNT` en `AIMER_SIGNING_PROFILE` in. Stel `AIMER_SIGNING_SUBJECT` op repositoryniveau in op de exacte onderwerpnaam die PowerShell toont. De ondertekeningssleutel blijft buiten de repository. Zonder configuratie mislukt de handmatige gezamenlijke release voor Windows en Linux. Pull requests leveren niet-ondertekende testpakketten. Een afzonderlijke taak controleert het tijdstempel en de handtekening en maakt het ZIP-bestand en de controlesom opnieuw vóór de attestatie.

Deze optionele opdrachten gebruiken [GitHub CLI](https://cli.github.com/manual/gh_attestation_verify) met leestoegang. Alleen een handmatig gestarte uitvoering van **Native hospital installers** op `main` kan archieven van een attest voorzien. Start de macOS-build afzonderlijk. Proefversies van pull requests zijn uitgesloten. Beoordeel de voorgestelde revisie en zet de volledige goedgekeurde hash in `COMMIT`. Voer de eerste twee opdrachten uit op een verbonden computer. De laatste opdracht controleert offline een overgebracht archief met het pad in `ARCHIVE`. Zorg afzonderlijk voor [het attest en de vertrouwensbasis](https://docs.github.com/en/actions/security-for-github-actions/using-artifact-attestations/verifying-attestations-offline).

```sh
./aimer --directory /srv/aimer/north update check
./aimer --directory /srv/aimer/north update fetch "$COMMIT" /secure/delivery-01
./aimer --directory /srv/aimer/north update verify "$COMMIT" "$ARCHIVE" --bundle proof.jsonl --trusted-root trusted_root.jsonl
```

Het programma controleert of de voorgestelde revisie voortbouwt op de eigen revisie. Controleer dit zelf als u vanuit de broncode werkt. Het archief moet overeenkomen met de repository, workflow, branch en goedgekeurde commit. De archieven vervallen na zeven dagen. De opdracht zet het gecontroleerde pakket in een nieuwe map en laat de diensten ongemoeid. Bewaar het vorige pakket en test het herstel voordat u de update toepast.

## Automatisch naar updates zoeken

Gebruik op een verbonden locatie het geïnstalleerde systeemeigen pakket. Voer de eerste opdracht uit met het account van de geplande taak en leestoegang via GitHub CLI. De opdracht toont een JSON-rapport. De tweede opdracht downloadt ook de nieuwe versie naar een privémap buiten de software, de installatie en de datasets. De services blijven actief en de taak voert het gedownloade installatieprogramma nooit uit.

```sh
/opt/aimer/aimer --directory /srv/aimer/north update sync
/opt/aimer/aimer --directory /srv/aimer/north update sync --cache /secure/aimer-updates
```

De status `current` geeft aan dat de versie actueel is. Bij `available` is er een nieuwe versie. Met een cache bevestigt `staged` de [controle](https://cli.github.com/manual/gh_attestation_verify) van een nieuw archief en `cached` de hercontrole van een eerder gedownload bestand. Onder Windows moet ook de uitgever overeenkomen. Het pad `archive` is relatief aan de cachemap. Beoordeel `approved_commit` voordat u `update apply` uitvoert. Controleer bij afsluitcode 1 het taaklogboek en de vrije ruimte. De opdracht bewaart eerdere versies en weigert offline-installaties.

Pas de paden aan en kies één planner. Dit [Windows-voorbeeld](https://learn.microsoft.com/en-us/powershell/module/scheduledtasks/register-scheduledtask) registreert voor de huidige gebruiker een dagelijkse taak om 06.00 uur. Controleer de aanmeldingsvoorwaarden en de taakgeschiedenis. Verwijder de taak in Taakplanner wanneer u de installatie buiten gebruik stelt.

Beperk de toegang tot `C:\Private` tot de beheerder. Sla het eerste blok op als `C:\Private\aimer-sync.ps1` en volg het beleid voor het ondertekenen van scripts. Het script [stuurt de standaarduitvoer en foutmeldingen](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_redirection?view=powershell-5.1) naar `aimer-sync.log` en geeft de afsluitcode van het installatieprogramma door. Elke uitvoering van de opdracht vervangt het vorige rapport. Lees het JSON-rapport of de foutdetails in dit privébestand. Pas na de overstap de paden in het script aan en onderteken het zo nodig opnieuw.

```powershell
$ErrorActionPreference = 'Continue'
& 'C:\AIMER\aimer.exe' --directory 'C:\Sites\north' update sync --cache 'C:\Private\aimer-updates' 2>&1 | Out-File -LiteralPath 'C:\Private\aimer-sync.log' -Encoding utf8 -ErrorAction Stop
if ($null -eq $LASTEXITCODE) { exit 1 }
exit $LASTEXITCODE
```

Test het script en registreer de taak vervolgens in PowerShell.

```powershell
$action = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -Argument '-NoProfile -NonInteractive -File "C:\Private\aimer-sync.ps1"'
$trigger = New-ScheduledTaskTrigger -Daily -At 6am
Register-ScheduledTask -TaskName 'AIMER-North-Updates' -Action $action -Trigger $trigger
```

Sla onder Linux beide bestanden op voor een [systemd-timer voor de gebruiker](https://man7.org/linux/man-pages/man5/systemd.timer.5.html). Voer `systemctl --user daemon-reload` uit en daarna `systemctl --user enable --now aimer-sync.timer`. Bekijk `journalctl --user -u aimer-sync.service`. De gebruikersinstantie van systemd moet actief zijn. Stop de planning met `systemctl --user disable --now aimer-sync.timer`. Verwijs de taak na een geslaagde overstap naar het nieuwe programma en de nieuwe installatiemap. Voer na wijziging van de service opnieuw `systemctl --user daemon-reload` uit en controleer de volgende uitvoering.

```ini
# ~/.config/systemd/user/aimer-sync.service
[Service]
Type=oneshot
ExecStart=/opt/aimer/aimer --directory /srv/aimer/north update sync --cache /secure/aimer-updates
```

```ini
# ~/.config/systemd/user/aimer-sync.timer
[Timer]
OnCalendar=*-*-* 06:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

## Overschakelen tijdens onderhoud

Gebruik het huidige programma op een verbonden machine. Wacht tot taken en federatieve rondes klaar zijn, blokkeer toegang voor gebruikers en externe rekenknooppunten en voer `stop` uit. Met `--maintenance` bevestigt u deze handelingen. Deze optie sluit het netwerk niet af. Houd de installatie geïsoleerd tot de acceptatie. Kies een nieuwe privémap en zorg voor ruimte voor het archief, de back-up en een tweede set volumes. Voeg `--medical` toe voor een portaal met geregistreerde sleutels.

```sh
./aimer --directory /srv/aimer/north update apply "$COMMIT" "$ARCHIVE" /secure/upgrade-01 --maintenance
```

De assistent controleert de goedgekeurde revisie en handtekening opnieuw, maakt een back-up van de gestopte installatie, herstelt een apart project en voert met het nieuwe programma `validate`, `up` en `check` uit. Mislukt de start of controle, dan start de oude installatie pas opnieuw nadat is bevestigd dat de nieuwe is gestopt. Bij een fout in de voorbereiding blijft de oude installatie uitgeschakeld. Controleer na een onderbreking beide projecten voordat u er een start.

Gebruik na succes `/secure/upgrade-01/aimer/aimer` met `--directory /secure/upgrade-01/site`. Laat de oude installatie uitgeschakeld. Test de aanmelding en een bekend dossier voordat u weer toegang geeft. Terugschakelen naar de oude volumes na nieuwe schrijfacties zou latere wijzigingen verloren laten gaan.

## Een onderbroken overstap onderzoeken

Houd het verkeer geblokkeerd. Geef de oorspronkelijke installatiemap op en de doelmap van `update apply`. Vanaf de back-up legt het installatieprogramma elke stap vast in `handover.json` in de privémap van de update. De controle vergelijkt de laatste vastgelegde stap met de Docker-activiteit van beide projecten. De opdracht maakt geen verbinding met GitHub en start geen services. Onder Linux [synchroniseert het installatieprogramma de bovenliggende map](https://man7.org/linux/man-pages/man2/fsync.2.html) na het vervangen van het bestand. Ondersteunt het bestandssysteem dit niet, controleer dan na een systeemcrash beide projecten handmatig.

```sh
./aimer --directory /srv/aimer/north update status /secure/upgrade-01
```

Bij `candidate_checked` heeft de nieuwe installatie de controles doorstaan. Bij `original_checked` is de update mislukt en is de oorspronkelijke installatie na de herstart met succes gecontroleerd. Code 0 betekent dat de waargenomen activiteit overeenkomt met een van deze uitkomsten. Eén draaiende container volstaat voor `active`. Test de aanmelding en een voorbeeldrecord voordat u de toegang herstelt.

Code 2 duidt op een onvoltooide overstap, een onbekende toestand of een afwijking van het logboek. Code 1 wijst op een onleesbaar of ongeldig logboek of een ongeldige installatie. Houd beide projecten geïsoleerd, controleer containers en volumegebruik en bepaal welke kopie de laatste wijzigingen bevat. Start nooit een tweede kopie op basis van alleen het logboek. De Ubuntu-proef gebruikt voor deze stappen dezelfde softwareversie. De controle van de ondertekening gebeurt apart.

## Starten zonder ter plaatse Docker-images te downloaden

Gebruik op beide computers hetzelfde gecontroleerde pakket, dezelfde modus en dezelfde Linux-architectuur. Start op een verbonden testcomputer een fictief ziekenhuis met de standaardinstellingen en voer de eerste opdracht uit. Breng de map en het installatieprogramma over naar de geïsoleerde computer. Stuur de getoonde SHA-256 via een afzonderlijk vertrouwd kanaal. Kies op de doelcomputer **Alleen voorbereiden** voor een nieuwe installatie, stel `SHA256` in op die waarde en voer de laatste twee opdrachten uit.

```sh
./aimer --directory /srv/aimer/demo offline export /secure/transfer
./aimer --directory /srv/aimer/north offline import /media/transfer --sha256 "$SHA256"
./aimer --directory /srv/aimer/north up
```

Het pakket bevat [Docker-images](https://docs.docker.com/reference/cli/docker/image/save/) en een manifest. Inloggegevens en volumes blijven op de eerste computer. Vóór het [laden](https://docs.docker.com/reference/cli/docker/image/load/) controleert de assistent het manifest, het archief, de revisie, de architectuur en de diensten. Compose gebruikt de lokale images zonder te bouwen of te downloaden. Zorg apart voor Docker, Compose, Restic voor back-ups en eventuele modellen. Bewaar het pakket en de bijbehorende images voor herstel. Voer na een verhuizing of het opruimen van images opnieuw `offline import` uit met hetzelfde pakket en de afzonderlijk ontvangen hash terwijl de installatie stilstaat. De opdracht herstelt ontbrekende imagetags en behoudt de registratie. Online updates zijn in deze modus uitgeschakeld. Het lokale portaal kan geïsoleerd werken. Een externe rekennode moet zijn portaal kunnen bereiken.

## Een installatie onderhouden of verwijderen

Open een terminal in het uitgepakte pakket. Het menu bundelt de status van de diensten, configuratiecontrole, herstart, back-up, herstel en het zoeken naar updates. Het sessielogboek houdt de laatste 20 handelingen met UTC-tijd en resultaat in het geheugen. Docker en de assistent kunnen aanvullende informatie in de terminal tonen.

```sh
./aimer --directory /srv/aimer/north maintenance --language nl
```

Laat de taken afronden en stop de diensten. Kies **Gestopte diensten verwijderen** en bevestig de exacte project-ID uit het menu. Standaard [verwijdert Compose containers en netwerken](https://docs.docker.com/reference/cli/docker/compose/down/) en blijven de volumes behouden. Start opnieuw met `up` en de oorspronkelijke map. De tweede keuze verwijdert de projectvolumes na een nieuwe gecontroleerde back-up. Bij een mislukte back-up vervalt de verwijdering. Privébestanden, externe gegevens, sleutels en images blijven in beide gevallen behouden. Zijn de volumes verwijderd, herstel dan eerst in een nieuwe map.

<a id="local-inference"></a>

## Lokale tekstgeneratie en semantisch zoeken in privébronnen

De twee functies zijn onafhankelijk in te schakelen op een Ollama-server van de instelling. Stel `OLLAMA_URL` in op Knowledge voor MedGemma en `WORKSPACE_EMBEDDING_URL` op het portaal voor BGE-M3. Op hetzelfde Compose-netwerk kunnen beide adressen `http://ollama:11434` zijn. Reserveer geheugen en schijfruimte voor de gekozen modellen.

Beheer je de workshop vanuit de hoofdmap van de repository, gebruik dan steeds hetzelfde Compose-project en omgevingsbestand. Start Ollama, installeer de gewenste modellen in het permanente volume en maak de betrokken services opnieuw aan om de instellingen toe te passen. Download alleen de modellen voor de ingeschakelde functies.

```sh
docker compose --profile local-generation up -d ollama
docker compose exec ollama ollama pull medgemma2:26b
docker compose exec ollama ollama pull bge-m3:567m
docker compose up -d --force-recreate knowledge portal
```

Gebruikt een zelfstandig ziekenhuis een eigen Ollama, stel dan de gewenste URL’s in zijn `settings.env` in op `http://ollama:11434`. Voer de volgende opdrachten vanuit de repository uit met de installatiemap van het ziekenhuis. Het installatieprogramma start de Ollama-service uit het profiel en haalt de opgegeven modellen op in het eigen volume van het ziekenhuis. Geef één model op om één functie in te schakelen.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north inference install medgemma2:26b bge-m3:567m
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north up
```

Bewaar bij een zelfstandig ziekenhuis de instellingen in de installatiemap en pas wijzigingen aan het portaal en Knowledge toe met de actie **up** van het installatieprogramma. Levert een ander institutioneel project Ollama, koppel dan in het lokale `compose.local.yaml` van het ziekenhuis alleen de afnemende services aan het private inferentienetwerk. Houd de catalogusdatabase, Qdrant en Neo4j op het eigen ziekenhuisnetwerk. Installeer de modellen in het project dat Ollama beheert. Met de hostconfiguratie voor Knowledge en de projectnaam `aimer` heet dit netwerk `aimer_inference`.

### Opstarten controleren en een koude zoekopdracht herhalen

Zodra de HTTP-API bereikbaar is, kan de catalogus al publicaties tonen terwijl het model wordt geladen. Controleer de generatiestatus vanuit de Knowledge-container. Indexeer bestaande privébronnen in het portaal na de migraties en het inschakelen van embeddings.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north inference status
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north inference sync-embeddings
```

Meld je voor een koude test op een testinstantie of tijdens onderhoud aan, open de **Wetenschappelijke catalogus**, herstart de institutionele Ollama-service en controleer of `ollama ps` aanvankelijk geen geladen model toont. Zoek op *ulcera bij coloscopie*, kies segmentatie, 2D en maskers en laat de openbare zoektermen leeg. Meet de tijd tot de literatuurlijst en die tot de uiteindelijke synthese afzonderlijk. Een studie uitsluitend over poliepen onderbouwt geen modelkeuze voor ulcera.

Blijft `warming` zichtbaar, bekijk dan de logs van Knowledge en Ollama in hun eigen Compose-projecten. Controleer de geïnstalleerde modellen op de Ollama-server en de verbinding met de services die de server gebruiken. Bij beperkt geheugen op CPU kan `OLLAMA_CPU_REPACK=0` de opstartkosten verminderen. Maak de Ollama-service opnieuw aan om deze instelling toe te passen. Met `OLLAMA_PRELOAD=0` wordt het model op aanvraag geladen. Voor elke HTTP-aanvraag van het portaal geldt een time-out van 45 seconden. Met een geladen model kan de rangschikking tot 90 seconden op de achtergrond doorgaan, terwijl het portaal de status kort opvraagt. Synchrone clients hebben 40 seconden voor de rangschikking. De tijd sinds de klik omvat ook het laden van het model. [Routering en antwoordvelden](knowledge.md)
