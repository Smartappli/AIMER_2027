<a id="encrypted-medical-records"></a>

# Medizinische Dateien verschlüsseln und wiederherstellen

[English](../medical-records.md) · [Français](../fr/medical-records.md) · [Nederlands](../nl/medical-records.md) · **Deutsch**

Vor der Ablage in RustFS verschlüsselt das Portal jedes hochgeladene Bild, jede Maske, jede JSON-Ergebnisdatei und jeden Modell-Checkpoint. Neue Passwörter werden mit Argon2id gehasht. Unterstützte ältere Django-Hashes werden nach erfolgreicher Anmeldung aktualisiert. Der Workshop verwendet synthetische Daten. Richten Sie vor dem Import von Forschungsdaten die Schlüssel Ihrer Einrichtung ein. [Verschlüsselung und Signatur medizinischer Dateien](architecture.md#how-medical-records-are-encrypted-and-signed)

<a id="trust-and-access"></a>

## Schlüssel und Zugriffsrechte einrichten

Für jeden Schreibvorgang erzeugt der Dienst einen eigenen 256-Bit-Dokumentschlüssel und eine 96-Bit-Nonce für AES-GCM. ML-KEM-768 nutzt den registrierten öffentlichen Schlüssel der Klinik zur Erzeugung eines gemeinsamen Geheimnisses. HKDF-SHA-384 leitet mit einem neuen Salt und dokumentgebundener Kontextinformation einen 256-Bit-Schlüssel ab, mit dem AES-GCM den Dokumentschlüssel verschlüsselt. Der Header bindet Einrichtung, Auftrag, Verwendungszweck, Objektkennung und Schlüsselversion. Ein separater ML-DSA-65-Schlüssel signiert den domänenspezifischen SHA-384-Digest über Header, verschlüsselten Inhalt und GCM-Tag. Vor der Freigabe des Klartexts prüft der Dienst Tag und Signatur. Die Signatur weist den institutionellen Dienst aus, der die Datei geschützt hat. Eine klinische Freigabe durch eine Person erfordert einen eigenen Identitäts- und Berechtigungsnachweis. [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) · [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) · [HKDF](https://www.rfc-editor.org/rfc/rfc5869)

Portal und internes ASGI-Objekt-Gateway verwenden für Entkapselung und Signatur nicht exportierbare AWS-KMS-Schlüssel. Das Portal verwendet die festgelegte Version von `cryptography` für die Kapselung und Signaturprüfung mit öffentlichen Schlüsseln. Beim Abruf über die authentifizierte KMS-API prüft der Dienst Algorithmus und unveränderliche ARN jedes öffentlichen Schlüssels und vergleicht den SHA-256-Fingerabdruck mit dem separat registrierten Wert. Fehlt das Register, wurde das Dokument verändert oder ist ein Schlüssel nicht verfügbar, wird der Zugriff verweigert. [AWS-KMS-Schlüsselspezifikationen](https://docs.aws.amazon.com/kms/latest/developerguide/symm-asymm-choose-key-spec.html) · [ML-KEM](https://cryptography.io/en/51.0.1/hazmat/primitives/asymmetric/mlkem/) · [ML-DSA](https://cryptography.io/en/51.0.1/hazmat/primitives/asymmetric/mldsa/)

Vor der Verwendung eines öffentlichen Schlüssels prüft das Portal den von KMS angegebenen Verwendungszweck und die erlaubten Algorithmen. Jede neue Signatur wird mit dem registrierten öffentlichen Signaturschlüssel geprüft, bevor das Portal den verschlüsselten Datensatz speichert. [Schlüsselprüfung](../../website/record_keys.py)

Die Tests auf den nativen Plattformen vergleichen ML-KEM-768 und ML-DSA-65 mit einer separat kompilierten liboqs-Bibliothek. Sie prüfen die Interoperabilität der getesteten Implementierungen. Eine FIPS-140-3-Validierung durch das CMVP gilt für ein konkretes kryptografisches Modul und eine bestimmte Konfiguration. [NIST CMVP](https://csrc.nist.gov/projects/cryptographic-module-validation-program)

1. Erstellen Sie in einer unterstützten EU-Region für jede Einrichtung oder jedes Team mit gespeichertem Datenbestand zwei kundenseitig verwaltete Schlüssel. Verwenden Sie `ML_KEM_768` mit `ENCAPSULATE_DECAPSULATE` und `ML_DSA_65` mit `SIGN_VERIFY`. Die Anwendung benötigt `GetPublicKey`, `Decapsulate` und `Sign`. Beschränken Sie die Anwendungsrolle auf die genehmigten Schlüssel-ARNs. Die Löschung und Verwaltung der Schlüsselrichtlinien unterliegen einer unabhängigen Kontrolle. Richten Sie die RustFS-Zugangsdaten separat ein.
2. Prüfen Sie mit der Schlüsselverwaltung der Einrichtung für jeden von `GetPublicKey` gelieferten DER-kodierten `SubjectPublicKeyInfo` die ARN und den SHA-256-Fingerabdruck über einen unabhängigen Weg. Installieren Sie das öffentliche Register außerhalb des Repositorys. Binden Sie das Verzeichnis unter `MEDICAL_KEY_REGISTRY_DIR` schreibgeschützt ein. Tragen Sie die tatsächliche numerische Mandanten-ID der Datenbank ein und führen Sie getrennte Schlüsseleinträge für getrennte Zuständigkeitsbereiche. Die Kennungen im folgenden Beispiel dienen der Veranschaulichung.
3. Setzen Sie auf Portal und Gateway dasselbe separate, zufällig erzeugte `MEDICAL_GATEWAY_SECRET` mit mindestens 32 Zeichen. Erlauben Sie den Zugriff auf das Gateway nur berechtigten Diensten. Verwenden Sie zwischen Einrichtungen authentifiziertes TLS und sichern Sie auch die internen Transportwege der Produktivinstallation mit TLS. Legen Sie Arbeitsverzeichnisse für Klartext und Djangos temporäre Upload-Dateien auf privaten, speichergestützten oder verschlüsselten Volumes ab. Das mitgelieferte Compose-Netz ist für lokale Forschungsaufbauten vorgesehen.
4. Beschränken Sie den Zugriff auf das Datenbankprotokoll. Ein `RecordAccess`-Eintrag enthält Akteur, Einrichtung, Vorgang, Status, Zeitstempel und einen undurchsichtigen Objekt-Hash. Die Zugriffsberechtigung für das Gateway wird im Authorization-Header übertragen. Deaktivieren Sie die Protokollierung von Headern und Nachrichteninhalten. Leiten Sie Ereignisse an das zugriffsgeschützte Auditarchiv Ihrer Einrichtung weiter und überwachen Sie Lücken. Verwaltung und Aufbewahrung des Protokolls müssen von den klinischen Benutzerrollen getrennt sein.

~~~json
{
  "42": {
    "active": "2027-01",
    "versions": {
      "2027-01": {
        "state": "active",
        "region": "eu-central-1",
        "kem": "arn:aws:kms:eu-central-1:111122223333:key/EXAMPLE-KEM-ID",
        "kem_sha256": "<64 lowercase hex characters>",
        "sign": "arn:aws:kms:eu-central-1:111122223333:key/EXAMPLE-SIGN-ID",
        "sign_sha256": "<64 lowercase hex characters>"
      }
    }
  }
}
~~~

<a id="rotation-backups-and-recovery"></a>

## Schlüssel rotieren und Sicherungen wiederherstellen

1. Aktivieren Sie die Versionierung des Buckets. Beschränken Sie den Zugriff auf ältere Versionen und erstellen Sie eine unabhängige verschlüsselte Sicherung. Sichern Sie öffentliches Schlüsselregister, Mandanten-Schlüssel-Zuordnung und signierte Fingerabdrücke geschützt. Private Schlüssel bleiben in KMS. Prüfen Sie in der genehmigten Region die KMS-Verfügbarkeit, die Kontowiederherstellung und den Zugriff auf alle benötigten älteren Schlüssel.
2. Stellen Sie ein neues Schlüsselpaar bereit und prüfen Sie dessen Identität. Veröffentlichen Sie die neue Registerversion atomar, kennzeichnen Sie sie als aktiv und setzen Sie die vorherige Version außer Dienst. Neue Schreibvorgänge verwenden sofort die aktive Version. Eine außer Dienst gestellte Version kann vorhandene Dateien noch öffnen.
3. Verschlüsseln Sie ein Objekt mit `python manage.py seal_medical_record <object-key>` neu. Der Befehl prüft die alte und die neue verschlüsselte Fassung und schreibt nur, wenn der ursprüngliche ETag noch übereinstimmt. Eine zwischenzeitliche Änderung oder fehlende Bucket-Versionierung stoppt den Vorgang. Prüfen Sie bei alten Klartextdateien zuerst die Sicherung und geben Sie `--legacy-sha256 <approved-inventory-digest>` an. Reguläre Lesezugriffe weisen solche Klartextdateien ab. Der Betreiber entscheidet über die Neuverschlüsselung bestehender Daten. Der Befehl unterstützt einen einzelnen bedingten S3-Schreibvorgang bis 5 GiB.
4. Testen Sie die Wiederherstellung in einem isolierten Bucket. Stellen Sie ein verschlüsseltes Objekt mit dem zugehörigen genehmigten Register wieder her und vergleichen Sie den geprüften signierten Inhalt mit einer vertrauenswürdigen Inventarprüfsumme. Testen Sie sowohl die Zugriffsverweigerung mit widerrufener Schlüsselversion als auch die erfolgreiche Wiederherstellung nach Rotation. Dokumentieren Sie Audit-Einträge, Testdatum, Dauer, Verantwortliche und Ausnahmen. Prüfen Sie die Aufbewahrung etwaiger Klartextversionen aus der Zeit vor der Migration gesondert.
5. Deaktivieren Sie bei einem kompromittierten Schlüssel den betroffenen KMS-Schlüssel und kennzeichnen Sie die Registerversion als widerrufen. Prüfen Sie frühere Zugriffe und bewerten Sie die Herkunft betroffener Modelle erneut. Wird der private Entkapselungsschlüssel gelöscht, können sämtliche damit geschützten Kopien unwiederbringlich verloren gehen. Planen Sie die Löschung erst, wenn die Schlüsselverwaltung jede aufbewahrte Kopie und Sicherung nach der Wiederherstellungsrichtlinie geprüft hat.

<a id="hospital-local-datasets"></a>

## Lokale Krankenhausdatensätze

Mit demselben Verfahren können Sie vor Ort auch ein Verzeichnis mit DICOM-Schichten, Bild-Masken-Paaren oder Detektionsannotationen schützen. Vergeben Sie im Inventar der Einrichtung eine dauerhafte UUID für den Bestand. Führen Sie auf dem klinikeigenen Host `python manage.py site_dataset seal TENANT_ID ASSET_UUID /private/dataset /archive/study.aimer` aus. Zum Trainieren oder Validieren öffnen Sie das Archiv mit `python manage.py site_dataset open TENANT_ID ASSET_UUID /archive/study.aimer /private-memory/study`. Das Zielverzeichnis muss neu sein. Setzen Sie vor beiden Befehlen `TMPDIR` auf ein privates speichergestütztes oder verschlüsseltes Volume. Binden Sie die wiederhergestellten Daten für die Studie schreibgeschützt am vorgesehenen Pfad des Workers oder der Prüfstelle ein. Hängen Sie das Arbeitsvolume nach den örtlichen Aufbewahrungsregeln wieder aus. Erproben Sie die Wiederherstellung mit der KMS-Rolle des Standorts, bevor Sie Quelldaten entfernen.

Kontodaten und Steuerungsdaten in PostgreSQL, Hostdateisysteme, Sicherungen, Protokolle, Netzwerkverkehr und exportierte Dateien brauchen installationsspezifischen Schutz. Die Anwendungsverschlüsselung erfasst Forschungsobjekte in RustFS und Datensätze, die mit dem lokalen Archivbefehl geschützt wurden. Richten Sie an jedem Standort den Schutz von Volumes, Sicherungen und Transportwegen ein. [Governance-Register](governance.md)

[Verschlüsselte Aggregation und Schlüsselverwaltung durch drei Kliniken](secure-aggregation.md).
