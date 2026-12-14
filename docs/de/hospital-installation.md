# Die Werkstatt in einer Klinik installieren

[English](../hospital-installation.md) · [Français](../fr/hospital-installation.md) · [Nederlands](../nl/hospital-installation.md) · **Deutsch**

Die Krankenhaus-IT führt die Installation durch. Wenn Sie eine Einladung für ein bestehendes Portal haben, öffnen Sie die dort angegebene Adresse. Öffnen Sie unter Windows `install-hospital.cmd`. Starten Sie unter macOS oder Linux `./install-hospital.command` im Projektordner. Der Assistent öffnet sich im lokalen Browser. Lassen Sie das Terminal offen und wählen Sie Ihre Sprache.

Der Assistent kann standardmäßig auf den persönlichen Ordner des Betreibers zugreifen. Setzen Sie vor dem Start `AIMER_INSTALLER_ROOTS`, um eigene Datenträger zu verwenden. Geben Sie vorhandene absolute Ordnerpfade an, getrennt durch `;` unter Windows oder `:` unter Linux und macOS. Die Liste gilt auch für manuell eingegebene Pfade.

## Mit einem nativen Paket beginnen

Prüfen Sie zuerst den GitHub-Herkunftsnachweis der Windows-ZIP-Datei. Öffnen Sie [PowerShell](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/get-authenticodesignature) in einem neuen, leeren Ordner und geben Sie auf Aufforderung den vollständigen Pfad zu derselben ZIP-Datei ein. Entpacken Sie das Archiv und prüfen Sie vor dem Start die Signatur. Achten Sie auf den Status `Valid`, ein Zeitstempelzertifikat und den vollständigen Herausgebernamen, den die Administration separat mitgeteilt hat.

```powershell
$archive = Read-Host 'Vollständiger Pfad zur geprüften ZIP-Datei'
Expand-Archive -LiteralPath $archive -DestinationPath . -ErrorAction Stop
$sig = Get-AuthenticodeSignature -LiteralPath .\aimer\aimer.exe
$sig.Status
$sig.SignerCertificate.Subject
$sig.TimeStamperCertificate.Subject
```

Das neue Windows-Installationsprogramm prüft nach dem GitHub-Nachweis die eingebettete Authenticode-Signatur. Beim Wechsel muss der Herausgebername mit dem des laufenden Programms übereinstimmen. Ältere unsignierte Versionen erlauben diesen Vergleich nicht. Prüfen Sie das erste signierte Paket vor der Migration unabhängig. Der GitHub-Offline-Nachweis enthält keine Windows-Vertrauenskette. Übernehmen Sie eine Test-CA niemals in den Windows-Vertrauensspeicher.

Öffnen Sie unter Windows nach erfolgreicher Prüfung `aimer.exe`. Entpacken Sie unter Linux oder macOS das gesamte geprüfte Archiv und starten Sie `./aimer` im entpackten Verzeichnis `aimer`. Belassen Sie `app` und `_internal` neben der ausführbaren Datei. [PyInstaller](https://pyinstaller.org/en/stable/runtime-information.html) liefert Python und die Bibliotheken des Assistenten mit. Für den Bau der Images benötigen Sie weiterhin Docker, Compose und Netzwerkzugriff. Ersetzen Sie in den folgenden Befehlen `uv run --locked python -m tools.install_hospital` durch dieses Programm. Bei einem vorbereiteten Verzeichnis prüft `validate` die Compose-Konfiguration, ohne Dienste zu starten.

Erstellen Sie das Paket auf der Zielplattform mit `uv run --managed-python --locked --only-group installer python tools/build_hospital_package.py --output packages --compose`. Auch der Workflow **Native hospital installers** erzeugt Testpakete. Der Git-Baum in `version.json` kennzeichnet den Quellstand. Die beiliegende SHA-256-Datei hilft bei der Erkennung von Übertragungsfehlern. Prüfen Sie die Herkunft vor dem Einsatz gesondert.

## Einen neuen Rechner prüfen

Wählen Sie im Assistenten **Diesen Rechner prüfen**, bevor Sie eine E-Mail-Adresse oder ein Token eingeben. Die Prüfung verwendet nur Zielordner, Betriebsart und bei einem Portal beide Ports. Sie prüft den Datenträgerzugriff, Docker im Linux-Container-Modus und Compose. Ist ein Port belegt, gelangen Sie mit **Port ändern** direkt zum betroffenen Feld. Tragen Sie einen freien Port ein und prüfen Sie erneut. **Installieren** wiederholt die Prüfung, bevor Dateien für einen neuen Standort geschrieben werden. **Nur vorbereiten** funktioniert auch ohne Docker. Mit `doctor` können Sie zusätzlich Mindestwerte festlegen und das Netzwerk prüfen.

Unterbricht ein Proxy mit TLS-Inspektion die Downloads von Go oder Python, bitten Sie die IT um das öffentliche CA-Zertifikat im PEM-Format. Prüfen Sie den Fingerabdruck über einen unabhängigen Kanal. Bewahren Sie die Datei außerhalb des Quellbaums auf. Setzen Sie im Terminal des Installationsprogramms vor `up` oder `update apply` die Variable `AIMER_BUILD_CA_FILE` auf den absoluten Pfad.

```powershell
$env:AIMER_BUILD_CA_FILE = "C:\AIMER-IT\proxy-ca.pem"
```

```sh
export AIMER_BUILD_CA_FILE=/etc/aimer/proxy-ca.pem
```

[BuildKit](https://docs.docker.com/build/building/secrets/) bindet das Zertifikat nur für Abhängigkeiten ein. Go und [uv](https://docs.astral.sh/uv/concepts/authentication/certificates/) nutzen ein temporäres Zertifikatspaket mit den Systemzertifikaten des Images und der zusätzlichen CA. Der [Fingerabdruck macht bei einem Wechsel den Cache ungültig](https://docs.docker.com/build/cache/invalidation/). Geben Sie keinen privaten Schlüssel an. `--ca-file` konfiguriert den laufenden Rechenknoten separat. Docker verwendet beim Abruf von Images weiterhin seinen eigenen Vertrauensspeicher.

Sie brauchen den Quellcode, uv, Docker und das Compose-Plug-in für Linux-Container. Das Startprogramm kann auch Python 3.15 mit cryptography verwenden. Führen Sie den Befehl im Projektverzeichnis aus. Wählen Sie ein noch nicht vorhandenes Verzeichnis. Verwenden Sie unter Windows einen privaten Pfad auf Ihrem Laufwerk.

```sh
uv run --locked --no-dev python -m tools.install_hospital --directory /srv/aimer/north doctor
```

Die Prüfung legt weder Dateien im Zielverzeichnis noch Zugangsdaten an. Passen Sie die lokalen Ports mit `--port` und `--gateway-port` an oder überspringen Sie die Portprüfung mit `--node`. Eigene Grenzwerte in MiB setzen Sie mit `--min-disk-mib` und `--min-memory-mib`. Beide stehen zunächst auf null. Der freie Platz bezieht sich auf das Ziellaufwerk. Docker kann ein anderes Laufwerk nutzen. Den Arbeitsspeicher meldet die [Docker Engine](https://docs.docker.com/reference/cli/docker/system/info/). Ein erkanntes Gerät oder ein Treiber garantiert noch keine Hardwarebeschleunigung.

Mit `--online` prüfen Sie direkte Verbindungen über [TLS 1.2 oder höher](https://www.rfc-editor.org/rfc/rfc8996.html) zu registry-1.docker.io, ghcr.io und pypi.org. Der Proxy oder die Engine kann einen anderen Weg verwenden. Ohne diese Option entfallen die Verbindungen. Verwenden Sie `--json` zur Automatisierung. Beenden mit Code 1 bedeutet, dass eine Prüfung fehlgeschlagen ist. Beheben Sie das gemeldete Problem, bevor Sie den Assistenten öffnen.

Behalten Sie die Zugriffsrechte der Installation bei, wenn Sie Images aus einem privaten Ordner erstellen. [Docker übernimmt die Dateirechte](https://docs.docker.com/reference/dockerfile/#copying-from-the-build-context) aus dem lokalen Build-Kontext. Bei `umask 077` kann `manage.py` im Image root gehören und den Modus `0600` haben. Die Images machen ihre Kopien der öffentlichen Anwendungsdateien für unprivilegierte Dienste lesbar. Die Rechte der Dateien auf dem Host, des Betreiberschlüssels und der Zugangsdaten bleiben unverändert. Meldet ein älteres Image `Permission denied` für `/app/manage.py`, erstellen Sie es mit einem Paket neu, das diese Korrektur enthält. Behalten Sie das unprivilegierte Dienstkonto bei.

## Den ersten Start erproben

Führen Sie diesen Befehl im Projektverzeichnis auf einem vorübergehend eingerichteten Ubuntu-Rechner mit uv, Docker und Compose aus. Halten Sie die Ports 8000 und 8002 frei und planen Sie Zeit für den ersten Bau der Images ein.

```sh
uv run --locked --no-dev python -m tools.smoke_hospital
```

Der Workflow **Hospital installation** führt denselben Test auf einem [von GitHub bereitgestellten Rechner](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners) aus. Das Skript erzeugt einen temporären Schlüssel und ein fiktives Krankenhaus, prüft den Rechenknoten und den versionierten Speicher, meldet sich als Eigentümer an und öffnet die Werkstatt. Es stoppt die Dienste, startet sie erneut und wiederholt die Prüfungen mit den ursprünglichen Zugangsdaten. Anschließend entfernt es sein Projekt und dessen Volumes. Die Images können auf dem Rechner verbleiben. Der Test deckt die lokale CPU-Konfiguration ab. Prüfen Sie das TLS-Zertifikat und die medizinischen Schlüssel Ihrer Einrichtung gesondert.

```mermaid
flowchart TD
    Q{"Hat diese Klinik bereits ein AIMER-Portal?"}
    Q -->|Nein| P["Eigenständiges Portal: Konten, Speicher und Berechnung"]
    Q -->|Ja| N["Rechenknoten: bestehendem Portal beitreten"]
    P --> R["Ziel und Zugriff prüfen"]
    N --> R
    R --> F["Nur vorbereiten: private Konfiguration schreiben"]
    R --> D["Installieren: Dienste bauen und starten"]
```

## Was die Auswahl bewirkt

| Auswahl | Wann geeignet | Auswirkung auf diesem Rechner |
| --- | --- | --- |
| Eigenständiges Portal | Die Einrichtung benötigt ein eigenes Portal. | Betreibt Konten, Datenbank, Katalog, Speicher und Worker. Die Einrichtung verwaltet Sicherungen, Zugriffe, TLS und Schlüssel. |
| Rechenknoten | Ein vorhandenes Portal benötigt einen weiteren Rechner für Aufträge. | Liest den gewählten lokalen Datenordner, verbindet sich ausgehend per HTTPS und sendet Ergebnisse zurück. Ein Token der Klinik ist erforderlich. |
| Nur vorbereiten | DNS, Zertifikate oder Docker sind noch in Arbeit. | Schreibt Konfiguration und Zugangsdaten außerhalb des Projektordners. Sie können diese prüfen und später starten. |
| Installieren | Docker Compose und eine Linux-Containerlaufzeit stehen bereit. | Lädt oder baut zusätzlich Images und startet Dienste. Der erste Build benötigt Speicherplatz und Netzwerkzugriff. |

## Eigenständiges Portal Schritt für Schritt

1. Tragen Sie den Namen der Einrichtung, eine kurze Subdomain wie `north-hospital`, die Verwaltungsdomain und zwei verschiedene E-Mail-Adressen ein. Die Administration verwaltet Einrichtungen. Der Eigentümer verwaltet Team, Studien und Aufträge dieses Arbeitsbereichs.
2. Wählen Sie einen neuen privaten Installationsordner außerhalb von Projekt und bestehenden Dateneinbindungen. Beschränken Sie die Rechte auf das Betriebsteam, einschließlich der Windows-Zugriffslisten. Der Ordner enthält die verschlüsselten Zugangsdaten in `credentials.enc`. Der Worker bindet seinen Datenordner schreibgeschützt ein.
3. Verwenden Sie für einen Probelauf `localhost` und zwei verschiedene freie Ports. Im Kliniknetz richten Sie die DNS-Namen von Verwaltung und Klinik auf den Proxy und passen `ingress.nginx.conf.example` an das TLS-Zertifikat an. Portal und Gateway lauschen auf Loopback. Wählen Sie gegebenenfalls das private CA-Bündel für den Worker.
4. Lesen Sie die Übersicht und wählen Sie die Aktion. Die Installation migriert PostgreSQL 19, legt die Einrichtung an, aktiviert RustFS-Versionierung, startet den Katalog und prüft den Worker. Im Probelauf mit Port 8000 öffnet der Eigentümer `http://north-hospital.localhost:8000/workshop/` und die Administration `http://localhost:8000/admin/`. Registrieren Sie vor dem Speichern medizinischer Daten die Klinikschlüssel unter der numerischen Mandanten-ID in `keys/registry.json`, richten Sie die KMS-Dienstidentität ein und wählen Sie **Medizinischen Speicher prüfen** für einen synthetischen Test.

Laden Sie die Nginx-Vorlage im Kontext `http`. Für Portal und Gateway erfasst `/var/log/nginx/aimer-access.log` die Zeit, den konfigurierten Standort, eine von Nginx erzeugte Anfrage-ID, Methode, Status, Größe des Antwortinhalts und Dauer. Das Format schließt IP-Adressen, URLs, Referrer, Cookies und Autorisierungsheader aus. Prüfen Sie in bestehenden Installationen die wirksamen `access_log`-Direktiven, die Dateirechte und die Rotation. Führen Sie vor dem Neuladen `nginx -t` aus. Fehlerprotokolle, Protokollsammler und Archive haben eigene Einstellungen. [Nginx](https://nginx.org/en/docs/http/ngx_http_log_module.html) · [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html#data-to-exclude)

## Erste Zugangsdaten abrufen und den Schlüssel sichern

Der Installer verschlüsselt die Portalpasswörter und das Worker-Token mit AES-256-GCM. Der Schlüssel des Betreibers liegt standardmäßig unter `~/.aimer/installer.key`. Wenn Ihre Einrichtung den Schlüssel bereitstellt, setzen Sie `AIMER_INSTALLER_KEY_FILE` vor dem Start auf den Pfad zur externen Datei mit den 32 Rohbytes des Schlüssels. Der grafische Assistent und das Terminal müssen denselben Schlüssel verwenden. Bewahren Sie eine zugriffsgeschützte Sicherung des Schlüssels getrennt vom Installationsordner auf. Für die Wiederherstellung benötigen Sie beides.

Docker erhält die Zugangsdaten für jeden Dienst. Wer die Docker-Engine verwalten kann, kann die verwendeten Zugangsdaten lesen. Beschränken Sie auch den Zugriff auf Containerexporte und Sicherungen des Hosts.

Für ein optionales Dienstpasswort verwenden Sie `uv run --locked python -m tools.install_hospital --directory /srv/aimer/north credential-set SMTP_PASSWORD`. Die Eingabe im Terminal ist verdeckt. Gewöhnliche Einstellungen wie `FLOWER_ADDRESS` bleiben in `settings.env`.

Führen Sie im Projektordner den folgenden Befehl in einem privaten interaktiven Terminal aus. Ersetzen Sie den Beispielpfad durch Ihren Installationsordner. Verwenden Sie `owner-password` für den Eigentümer des Arbeitsbereichs oder `worker-token` für einen Rechenknoten.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north credential admin-password
```

Bei einer älteren Installation sichern Sie zuerst den privaten Installationsordner. Führen Sie vor dem Fortsetzen `uv run --locked python -m tools.install_hospital --directory /srv/aimer/north migrate-credentials` aus. Die vorhandenen Zugangsdaten bleiben gültig. Bei Verlust des Schlüssels stellen Sie ihn aus der getrennten Sicherung wieder her.

## Einen Rechenknoten anschließen

Geben Sie die genaue HTTPS-Adresse des Klinikportals an. Bestätigen Sie den Hostnamen mit der Administration, bevor Sie das Token eingeben. Wählen Sie eine eindeutige Knoten-ID und einen lokalen Datenordner für genehmigte Studien. Er erscheint im Worker unter `/site`. Trainingsdaten gehören in `datasets/`, föderierte Manifeste in `federation/`. Starten Sie den Knoten und prüfen Sie Verbindung, Geräte und Warteschlange auf dem Dashboard. Standardmäßig nutzt der Worker die CPU. Für GPU oder NPU sind passende Treiber, Laufzeit, Gerätefreigabe und Trainingsunterstützung nötig.

## Fortsetzen, prüfen, stoppen und sichern

Wählen Sie nach einem Neustart oder Fehler **Installation fortsetzen** und den Ordner mit `hospital.json`. Lesen Sie den fehlerhaften Schritt im Startfenster, beheben Sie die Ursache und setzen Sie im selben Ordner fort. Zugangsdaten und Volumes werden weiterverwendet. Es folgen Unix-Beispiele. Die Oberfläche lässt sich auch mit `uv run --locked python -m tools.install_hospital gui` öffnen.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north status
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north up
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north check
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north check --medical
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north stop
```

Beim Stoppen bleiben Volumes erhalten. Sichern Sie PostgreSQL, Objektversionen, private Konfiguration und Schlüsselregister. Üben Sie die Wiederherstellung mit den Schlüsselverantwortlichen der Klinik. Zusätzliche Compose-Einstellungen gehören in die private Datei `compose.local.yaml`. Der Assistent installiert Portal oder Knoten. Verschlüsselte klinikübergreifende Studien benötigen eine getrennte Registrierung und Prüfer. [Schlüsselverwaltung](medical-records.md) · [Föderation einrichten](secure-aggregation.md) · [Betrieb](exploitation.md)

## Das angehaltene System sichern und die Wiederherstellung erproben

Wählen Sie einen geschützten, dauerhaften Speicherort außerhalb temporärer Systemordner. Das Installationsprogramm legt in jedem selbst verwalteten lokalen Verzeichnis `keys`, `trust` und `data` eine kleine Datei `.aimer-mount` ab. Bewahren Sie diese Dateien schon vor der ersten Schlüsselregistrierung auf. Externe Datensätze bleiben unverändert.

Fehlt ein verwaltetes Verzeichnis, verwenden Sie `status` und `stop`. Die unvollständige Installation lässt sich weder starten noch neu sichern. Sie können das ursprüngliche Verzeichnis aus einer geprüften Kopie wiederherstellen, bei registrierten Schlüsseln einschließlich `keys/registry.json`. Alternativ können Sie mit `restore` wie unten gezeigt eine vollständige Sicherung in ein neues Verzeichnis einspielen. Dafür ist kein Zugriff auf die beschädigte Installation erforderlich. Lassen Sie diese ausgeschaltet. Ein leerer Ordner ersetzt das Schlüsselregister nicht. Führen Sie `validate` und nach dem Neustart `check --medical` aus, bevor Sie den klinischen Betrieb wieder aufnehmen.

Warten Sie, bis die Aufträge und föderierten Runden abgeschlossen sind. Stoppen Sie alle Dienste einschließlich der optionalen Dienste für die gesamte Dauer der Kopie. Eine [Dateisicherung von PostgreSQL](https://www.postgresql.org/docs/current/backup-file.html) erfordert einen konsistenten Datenbestand. Wählen Sie ein neues privates Verzeichnis außerhalb des Quellcodes, der Installation und der externen Daten. Docker verwendet [Restic 0.20.0](https://hub.docker.com/r/restic/restic/tags?name=0.20.0) mit festem Image-Digest. Laden Sie das Image bei Bedarf vor der Wartung herunter.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north stop
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north backup /secure/north-01
```

Die verschlüsselte Kopie enthält das private Verzeichnis, das Schlüsselregister und die lokalen dauerhaften Compose-Volumes. Sorgen Sie gesondert für externe Daten, den Betreiberschlüssel, externe Schlüsseldienste und Images. Ein einzelner Rechenknoten hat keine Portal-Volumes. Angepasste Compose-Konfigurationen werden abgelehnt. Das Passwort wird aus dem Betreiberschlüssel abgeleitet. Verwahren Sie diesen Schlüssel getrennt. Kopieren Sie die vollständige Sicherung erst nach Erscheinen der Datei `complete` auf einen anderen Rechner. Das Installationsprogramm führt [`restic check --read-data`](https://restic.readthedocs.io/en/stable/045_working_with_repos.html#checking-integrity-and-consistency) vor dem Anlegen dieser Datei und erneut vor dem Wiederherstellen aus. Planen Sie Zeit für das vollständige Lesen ein.

Verwenden Sie denselben Softwarestand, kompatible Images und den ursprünglichen Schlüssel. Wählen Sie ein neues Verzeichnis. Prüfen Sie externe Pfade und lassen Sie das ursprüngliche System angehalten, bevor Sie `up` ausführen. Beide Projekte verwenden dieselbe Krankenhausidentität, denselben Rechenknoten und dieselben Ports.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/recovered restore /secure/north-01
uv run --locked python -m tools.install_hospital --directory /srv/aimer/recovered up
uv run --locked python -m tools.install_hospital --directory /srv/aimer/recovered check
```

Restic prüft die wiederhergestellten Dateien. Die Wiederherstellung legt eigene Volumes an und erhält das ursprüngliche System. Melden Sie sich an, öffnen Sie eine bekannte Testakte und führen Sie mit der Einrichtung `check --medical` aus, bevor Sie wieder medizinische Daten verarbeiten. Lassen Sie bei Fehlern beide Systeme während der Untersuchung angehalten. Der Ubuntu-Test prüft nach der Wiederherstellung eine Datenbankzeile und zwei Versionen eines fiktiven Objekts.

## Eine Aktualisierung suchen und vorbereiten

**Für die Freigabe.** Schützen Sie die GitHub-Umgebung `windows-signing` durch eine Genehmigung und eine auf `main` beschränkte Bereitstellungsregel. Binden Sie die föderierte Azure-Identität über [OIDC](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-azure) an dieses Repository und diese Umgebung. Beschränken Sie das Signaturrecht auf das vorgesehene [Microsoft-Artifact-Signing-Profil](https://github.com/Azure/artifact-signing-action). Konfigurieren Sie in der GitHub-Umgebung die Variablen `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AIMER_SIGNING_ENDPOINT`, `AIMER_SIGNING_ACCOUNT` und `AIMER_SIGNING_PROFILE`. Setzen Sie `AIMER_SIGNING_SUBJECT` auf Repositoryebene auf den genauen von PowerShell ausgegebenen Zertifikatsinhaber. Der Signaturschlüssel bleibt außerhalb des Repositorys. Ohne Konfiguration scheitert die gemeinsame manuelle Freigabe für Windows und Linux. Pull Requests erzeugen unsignierte Testpakete. Ein separater Auftrag prüft die Signatur und den Zeitstempel und erstellt vor dem Herkunftsnachweis die ZIP-Datei und ihre Prüfsumme neu.

Diese optionalen Befehle verwenden die [GitHub CLI](https://cli.github.com/manual/gh_attestation_verify) mit Lesezugriff. Nur ein manuell auf `main` gestarteter Lauf von **Native hospital installers** kann Herkunftsnachweise ausstellen. Starten Sie den macOS-Build gesondert. Testpakete aus Pull Requests sind ausgeschlossen. Prüfen Sie die vorgeschlagene Revision und setzen Sie `COMMIT` auf den vollständigen freigegebenen Hash. Führen Sie die ersten beiden Befehle auf einem vernetzten Rechner aus. Der letzte Befehl prüft offline ein übertragenes Archiv mit dem Pfad in `ARCHIVE`. Stellen Sie [Nachweis und Vertrauensanker](https://docs.github.com/en/actions/security-for-github-actions/using-artifact-attestations/verifying-attestations-offline) getrennt bereit.

```sh
./aimer --directory /srv/aimer/north update check
./aimer --directory /srv/aimer/north update fetch "$COMMIT" /secure/delivery-01
./aimer --directory /srv/aimer/north update verify "$COMMIT" "$ARCHIVE" --bundle proof.jsonl --trusted-root trusted_root.jsonl
```

Das Programm prüft, ob die vorgeschlagene Revision auf der eigenen aufbaut. Beim Start aus dem Quellcode prüfen Sie dies selbst. Das Archiv muss zu Repository, Workflow, Branch und freigegebenem Commit passen. Die Archive verfallen nach sieben Tagen. Der Befehl legt das geprüfte Paket in einem neuen Verzeichnis ab und lässt die Dienste unverändert. Bewahren Sie das vorherige Paket auf und testen Sie die Wiederherstellung vor dem Update.

## Automatisch nach Aktualisierungen suchen

Verwenden Sie an einem Standort mit Internetzugang das installierte native Paket. Führen Sie den ersten Befehl mit dem Konto der geplanten Aufgabe und Lesezugriff über GitHub CLI aus. Er gibt einen JSON-Bericht aus. Der zweite Befehl lädt zusätzlich die neue Version in einen privaten Zwischenspeicher außerhalb der Software, der Installation und der Datensätze. Die Dienste laufen weiter. Die Aufgabe führt das heruntergeladene Programm zu keinem Zeitpunkt aus.

```sh
/opt/aimer/aimer --directory /srv/aimer/north update sync
/opt/aimer/aimer --directory /srv/aimer/north update sync --cache /secure/aimer-updates
```

Bei `current` ist die Version aktuell. Bei `available` steht ein Update bereit. Mit Zwischenspeicher bestätigt `staged` die [Prüfung](https://cli.github.com/manual/gh_attestation_verify) eines neuen Archivs und `cached` die erneute Prüfung eines vorhandenen Archivs. Unter Windows muss auch der Herausgeber übereinstimmen. Der Pfad `archive` ist relativ zum Zwischenspeicher. Prüfen Sie `approved_commit`, bevor Sie `update apply` ausführen. Bei Fehlercode 1 prüfen Sie das Aufgabenprotokoll und den freien Speicherplatz. Die Aufgabe behält ältere Versionen bei und lehnt Offline-Installationen ab.

Passen Sie die Pfade an und wählen Sie eine Variante. Dieses [Windows-Beispiel](https://learn.microsoft.com/en-us/powershell/module/scheduledtasks/register-scheduledtask) richtet für das aktuelle Konto eine tägliche Aufgabe um 06:00 Uhr ein. Prüfen Sie die Anmeldebedingungen und den Aufgabenverlauf. Entfernen Sie die Aufgabe bei der Stilllegung in der Aufgabenplanung.

Beschränken Sie den Zugriff auf `C:\Private` auf das Betriebskonto. Speichern Sie den ersten Block als `C:\Private\aimer-sync.ps1` und beachten Sie die Richtlinien zur Skriptsignatur. Das Skript [leitet Standardausgabe und Fehlermeldungen](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_redirection?view=powershell-5.1) nach `aimer-sync.log` um und gibt den Exitcode des Installationsprogramms zurück. Jeder Aufruf des Befehls ersetzt den vorherigen Bericht. In dieser privaten Datei finden Sie den JSON-Bericht oder die Fehlerdetails. Passen Sie nach dem Wechsel die Pfade im Skript an und signieren Sie es bei Bedarf erneut.

```powershell
$ErrorActionPreference = 'Continue'
& 'C:\AIMER\aimer.exe' --directory 'C:\Sites\north' update sync --cache 'C:\Private\aimer-updates' 2>&1 | Out-File -LiteralPath 'C:\Private\aimer-sync.log' -Encoding utf8 -ErrorAction Stop
if ($null -eq $LASTEXITCODE) { exit 1 }
exit $LASTEXITCODE
```

Testen Sie das Skript und registrieren Sie die Aufgabe anschließend in PowerShell.

```powershell
$action = New-ScheduledTaskAction -Execute "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -Argument '-NoProfile -NonInteractive -File "C:\Private\aimer-sync.ps1"'
$trigger = New-ScheduledTaskTrigger -Daily -At 6am
Register-ScheduledTask -TaskName 'AIMER-North-Updates' -Action $action -Trigger $trigger
```

Speichern Sie unter Linux beide Dateien für einen [systemd-Timer des Benutzers](https://man7.org/linux/man-pages/man5/systemd.timer.5.html). Führen Sie `systemctl --user daemon-reload` und dann `systemctl --user enable --now aimer-sync.timer` aus. Prüfen Sie `journalctl --user -u aimer-sync.service`. Die systemd-Benutzerinstanz muss laufen. Mit `systemctl --user disable --now aimer-sync.timer` beenden Sie die Planung. Stellen Sie nach einem erfolgreichen Wechsel die Aufgabe auf die neue Programmdatei und das neue Installationsverzeichnis um. Führen Sie nach der Änderung der Dienstdatei erneut `systemctl --user daemon-reload` aus und prüfen Sie den nächsten Lauf.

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

## Im Wartungsfenster umschalten

Verwenden Sie das aktuelle Programm auf einem vernetzten Rechner. Warten Sie auf den Abschluss der Aufträge und föderierten Runden, sperren Sie den Zugriff für Benutzer und externe Rechenknoten und führen Sie `stop` aus. Mit `--maintenance` bestätigen Sie diese Schritte. Die Option trennt die Netzwerkverbindung nicht. Halten Sie das System bis zur Abnahme isoliert. Wählen Sie ein neues privates Verzeichnis und planen Sie Platz für Archiv, Sicherung und einen zweiten Satz Volumes ein. Ergänzen Sie bei einem Portal mit registrierten Schlüsseln `--medical`.

```sh
./aimer --directory /srv/aimer/north update apply "$COMMIT" "$ARCHIVE" /secure/upgrade-01 --maintenance
```

Der Assistent prüft Revision und Signatur erneut, sichert das angehaltene System, stellt ein separates Projekt wieder her und führt mit dem neuen Programm `validate`, `up` und `check` aus. Bei einem Fehler beim Start oder bei der Prüfung startet das bisherige System erst wieder, wenn der Stillstand der neuen Instanz bestätigt ist. Bei einem Fehler in der Vorbereitung bleibt das bisherige System angehalten. Prüfen Sie nach einem Abbruch beide Projekte, bevor Sie eines starten.

Verwenden Sie nach erfolgreichem Wechsel `/secure/upgrade-01/aimer/aimer` mit `--directory /secure/upgrade-01/site`. Lassen Sie das bisherige System angehalten. Testen Sie die Anmeldung und eine bekannte Akte, bevor Sie den Zugang wieder freigeben. Sobald wieder Daten geschrieben werden, würde ein Wechsel zu den alten Volumes spätere Änderungen verwerfen.

## Einen unterbrochenen Wechsel prüfen

Halten Sie die Zugänge gesperrt. Geben Sie das ursprüngliche Installationsverzeichnis und das Ziel von `update apply` an. Ab der Sicherung erfasst der Assistent jeden Schritt in `handover.json` im privaten Update-Verzeichnis. Die Diagnose vergleicht den letzten Eintrag mit der Docker-Aktivität beider Projekte. Sie kontaktiert GitHub nicht und startet keine Dienste. Unter Linux [synchronisiert der Assistent den übergeordneten Ordner](https://man7.org/linux/man-pages/man2/fsync.2.html) nach dem Ersetzen der Datei. Unterstützt das Dateisystem dies nicht, prüfen Sie nach einem Systemabsturz beide Projekte manuell.

```sh
./aimer --directory /srv/aimer/north update status /secure/upgrade-01
```

Bei `candidate_checked` hat die neue Installation ihre Prüfungen bestanden. Bei `original_checked` ist das Update fehlgeschlagen und die ursprüngliche Installation hat die Prüfungen nach dem Neustart bestanden. Code 0 bedeutet, dass die beobachtete Aktivität zu einem dieser Ergebnisse passt. Bereits ein laufender Container genügt für `active`. Testen Sie die Anmeldung und einen Beispieldatensatz, bevor Sie die Zugänge wieder öffnen.

Code 2 zeigt einen unvollständigen Wechsel, einen unbekannten Zustand oder einen Widerspruch zum Protokoll an. Code 1 weist auf ein unlesbares oder ungültiges Protokoll oder eine fehlerhafte Installation hin. Halten Sie beide Projekte isoliert, prüfen Sie Container und Volumenbelegung und ermitteln Sie, welche Kopie die letzten Änderungen enthält. Starten Sie niemals eine zweite Kopie allein aufgrund des Protokolls. Der Ubuntu-Test verwendet für diesen Ablauf dieselbe Softwareversion. Die Signaturen veröffentlichter Pakete werden getrennt geprüft.

## Ohne Download der Docker-Images vor Ort starten

Verwenden Sie auf beiden Rechnern dasselbe geprüfte Paket, denselben Modus und dieselbe Linux-Architektur. Starten Sie auf einem vernetzten Testrechner ein fiktives Krankenhaus mit Standardeinstellungen und führen Sie den ersten Befehl aus. Übertragen Sie das Verzeichnis und das Installationsprogramm auf den isolierten Rechner. Senden Sie den angezeigten SHA-256-Wert über einen getrennten vertrauenswürdigen Kanal. Wählen Sie am Ziel **Nur vorbereiten** für eine neue Installation, setzen Sie `SHA256` auf diesen Wert und führen Sie die letzten beiden Befehle aus.

```sh
./aimer --directory /srv/aimer/demo offline export /secure/transfer
./aimer --directory /srv/aimer/north offline import /media/transfer --sha256 "$SHA256"
./aimer --directory /srv/aimer/north up
```

Das Paket enthält [Docker-Images](https://docs.docker.com/reference/cli/docker/image/save/) und ein Manifest. Zugangsdaten und Volumes bleiben auf dem ersten Rechner. Vor dem [Laden](https://docs.docker.com/reference/cli/docker/image/load/) prüft der Assistent Manifest, Archiv, Revision, Architektur und Dienste. Compose verwendet die lokalen Images ohne Neubau oder Download. Stellen Sie Docker, Compose, Restic für Sicherungen und optionale Modelle gesondert bereit. Bewahren Sie das Paket und die passenden Images für die Wiederherstellung auf. Führen Sie nach einem Rechnerwechsel oder einer Image-Bereinigung bei angehaltenem System erneut `offline import` mit demselben Paket und der separat erhaltenen Prüfsumme aus. Fehlende Image-Tags werden wiederhergestellt und die Registrierung bleibt erhalten. Online-Updates sind in diesem Modus deaktiviert. Das lokale Portal kann isoliert arbeiten. Ein externer Rechenknoten muss sein Portal erreichen können.

## Eine Installation warten oder entfernen

Öffnen Sie ein Terminal im entpackten Paket. Das Menü bündelt Dienststatus, Konfigurationsprüfung, Neustart, Sicherung, Wiederherstellung und Updatesuche. Das Sitzungsprotokoll hält die letzten 20 Aktionen mit UTC-Zeit und Ergebnis im Arbeitsspeicher. Docker und der Assistent können weitere Diagnosen im Terminal ausgeben.

```sh
./aimer --directory /srv/aimer/north maintenance --language de
```

Lassen Sie die Aufträge abschließen und stoppen Sie die Dienste. Wählen Sie **Angehaltene Dienste entfernen** und bestätigen Sie die genaue Projekt-ID aus dem Menü. Standardmäßig [entfernt Compose Container und Netzwerke](https://docs.docker.com/reference/cli/docker/compose/down/) und behält die Volumes. Verwenden Sie für den Neustart `up` mit dem ursprünglichen Verzeichnis. Die zweite Option löscht die Projekt-Volumes nach einer neuen geprüften Sicherung. Bei einem Sicherungsfehler entfällt die Löschung. Private Dateien, externe Daten, Schlüssel und Images bleiben in beiden Fällen erhalten. Stellen Sie nach dem Löschen der Volumes vor dem Neustart eine Kopie in einem neuen Verzeichnis wieder her.

<a id="local-inference"></a>

## Lokale Generierung und private semantische Suche

Lokale Textgenerierung und private semantische Suche lassen sich unabhängig voneinander auf einem institutionellen Ollama-Server aktivieren. Setzen Sie für die Textgenerierung `OLLAMA_URL` im Wissensdienst. Dieser verwendet standardmäßig `medgemma2:26b`. Für Embeddings mit BGE-M3 setzen Sie `WORKSPACE_EMBEDDING_URL` im Portal. Im selben Compose-Netzwerk können beide Adressen `http://ollama:11434` lauten. Planen Sie genügend Festplatten- und Arbeitsspeicher für die gewählten Modelle ein.

Für den **Workshop aus dem Repository** führen Sie die folgenden Compose-Befehle im Projektstamm aus. Verwenden Sie durchgängig dasselbe Compose-Projekt und dieselbe Umgebungsdatei. Starten Sie Ollama, laden Sie die für Ihre aktivierten Funktionen benötigten Modelle in dessen persistentes Volume und erstellen Sie die betroffenen Dienste mit den geänderten Einstellungen neu.

```sh
docker compose --profile local-generation up -d ollama
docker compose exec ollama ollama pull medgemma2:26b
docker compose exec ollama ollama pull bge-m3:567m
docker compose up -d --force-recreate knowledge portal
```

Für ein **mit dem Installationsassistenten eingerichtetes Krankenhaus** mit eigenem Ollama-Dienst setzen Sie die benötigten URLs in der `settings.env` des Krankenhauses auf `http://ollama:11434`. Führen Sie die folgenden Befehle im Repository aus und geben Sie das Installationsverzeichnis des Krankenhauses an. Der Assistent startet den Ollama-Dienst aus dem Profil und lädt die angegebenen Modelle in das Volume des Krankenhauses. Bei nur einer aktivierten Funktion genügt das zugehörige Modell.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north inference install medgemma2:26b bge-m3:567m
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north up
```

Bewahren Sie bei einem eigenständigen Krankenhaus die Einstellungen im Installationsverzeichnis auf. Wenden Sie Änderungen an Portal und Knowledge mit der Aktion **up** des Installationsprogramms an. Stellt ein anderes institutionelles Projekt Ollama bereit, verbinden Sie in der krankenhauseigenen `compose.local.yaml` nur die nutzenden Dienste mit dessen privatem Inferenznetzwerk. Belassen Sie Katalogdatenbank, Qdrant und Neo4j im eigenen Krankenhausnetzwerk. Installieren Sie die Modelle im Projekt, das Ollama betreibt. Bei der Host-Konfiguration für Knowledge und dem Projektnamen `aimer` heißt das Inferenznetzwerk `aimer_inference`.

### Modellstart prüfen und Suche nach einem Kaltstart wiederholen

Sobald die HTTP-API erreichbar ist, kann der Katalog bereits während des Modellstarts Publikationen liefern. Der erste Befehl für eine eigenständige Klinik liest den Generierungsstatus über `/generation/status` im Knowledge-Dienst. Er kann `disabled` melden, auch wenn Embeddings im Portal aktiviert sind. Indexieren Sie vorhandene private Quellen nach den Migrationen und der Aktivierung der Embeddings im Portal.

```sh
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north inference status
uv run --locked python -m tools.install_hospital --directory /srv/aimer/north inference sync-embeddings
```

Melden Sie sich für einen Kaltstarttest an einer Testinstanz oder in einem Wartungsfenster an. Öffnen Sie den **Wissenschaftlichen Katalog**, starten Sie den institutionellen Ollama-Dienst neu und prüfen Sie, dass `ollama ps` anfangs kein geladenes Modell anzeigt. Suchen Sie nach *Ulzera bei der Koloskopie* mit Segmentierung, 2D und Masken. Lassen Sie die öffentlichen Suchbegriffe leer. Messen Sie die Zeit bis zur Literaturliste und bis zur fertigen Synthese getrennt. Eine Studie ausschließlich zu Polypen begründet keine Modellwahl für Ulzera.

Bleibt `warming` bestehen, prüfen Sie die Protokolle von Knowledge und Ollama in den jeweiligen Compose-Projekten. Kontrollieren Sie die auf dem Ollama-Server installierten Modelle und die Verbindung zu den nutzenden Diensten. Auf CPU-Systemen mit wenig Arbeitsspeicher kann `OLLAMA_CPU_REPACK=0` den Start beschleunigen. Erstellen Sie den Ollama-Dienst für die Änderung neu. Bei `OLLAMA_PRELOAD=0` wird das Modell auf Anfrage geladen. Für jede HTTP-Anfrage des Portals gilt ein Zeitlimit von 45 Sekunden. Bei geladenem Modell kann die Rangfolge bis zu 90 Sekunden im Hintergrund berechnet werden, während das Portal den Status mit kurzen Anfragen abruft. Synchrone Clients haben 40 Sekunden für die Rangfolge. Die Zeit seit dem Klick umfasst auch das Laden des Modells. [Routing und Antwortfelder](knowledge.md)
