<a id="encrypted-medical-records"></a>

# Verschlüsselte Krankenakten

[English](../medical-records.md) · [Français](../fr/medical-records.md) · [Nederlands](../nl/medical-records.md) · **Deutsch**

Das Portal verschlüsselt jedes hochgeladene Bild, jede Maske, jedes Ergebnis JSON und jeden Modell-Checkpoint, bevor es eintritt RustFS. Neue Passwörter verwenden Argon2id. Bestehende unterstützte Django-Hashes Upgrade auf eine erfolgreiche Passwort Anmeldung. Der Praxisworkshop nutzt synthetische Daten. Stellen Sie institutionelle Schlüssel zur Verfügung, bevor Sie Forschungsaufzeichnungen aufnehmen. [Wie medizinische Aufzeichnungen verschlüsselt und signiert werden](architecture.md#how-medical-records-are-encrypted-and-signed)

<a id="trust-and-access"></a>

## Vertrauen und Zugang

Jeder Schreibvorgang erzeugt einen unabhängigen 256-Bit-Dokumentschlüssel und eine 96-Bit-Nonce für AES-GCM. ML-KEM-768 erstellt ein gemeinsames Geheimnis mit einem angehefteten öffentlichen Krankenhausschlüssel. HKDF-SHA-384 mit einem frischen Salz und einem dokumentengebundenen Infofeld leitet den 256-Bit-Wrapping-Schlüssel ab. AES-GCM wickelt den Dokumentschlüssel um. Der Umschlag bindet Institution, Job, Objektzweck, Identifikator und Schlüsselversion. Ein separater ML-DSA-65 Schlüssel kennzeichnet einen domänengetrennten SHA-384 Digest des Hülltext-, Ciphertext- und GCM Tags. Der Dienst überprüft das GCM Tag und die Signatur, bevor er einen Klartext serviert. Die Unterschrift identifiziert den institutionellen Dienst, der die Datei versiegelt hat. Die Zulassung eines Klinikers erfordert eine eigene Identitäts- und Autorisierungsaufzeichnung. [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) · [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) · [HKDF](https://www.rfc-editor.org/rfc/rfc5869)

Das Portal und sein internes ASGI Objekt-Gateway verwenden nicht exportierbare AWS KMS Schlüssel zum Entkapseln und Signieren. Öffentliche Operationen verwenden liboqs-python mit einem gepinnten nativen Build. Jeder öffentliche Schlüssel wird über den authentifizierten KMS API abgerufen, mit einem unveränderlichen Schlüssel ARN verglichen, auf den erwarteten Algorithmus überprüft und anhand eines separat registrierten SHA-256 Fingerabdrucks verifiziert. Ein fehlendes Register, ein geändertes Dokument oder ein nicht verfügbarer Schlüssel verhindern den Zugriff [AWS KMS Schlüsselspezifikationen](https://docs.aws.amazon.com/kms/latest/developerguide/symm-asymm-choose-key-spec.html) · [Liboqs-python](https://github.com/open-quantum-safe/liboqs-python)

1. Erstellen Sie in einer unterstützten EU Region einen vom Kunden verwalteten ML_KEM_768 Schlüssel für ENCAPSULATE_DECAPSULATE und einen ML_DSA_65 Schlüssel für SIGN_VERIFY für jede Institution oder jedes Team, das Datensätze speichert. Die von der Anwendung verwendeten Operationen sind GetPublicKey, Decapsulate und Sign. Umfang der Anwendungsrolle auf den genehmigten Schlüssel ARNs. Führen Sie die Löschung und die Verwaltung der Schlüsselpolitik unter unabhängiger Kontrolle. RustFS Anmeldeinformationen werden separat konfiguriert.
2. Unabhängig validieren Sie die ARN und SHA-256 von jedem DER SubjectPublicKeyInfo, das von GetPublicKey mit dem institutionellen Schlüsselverwahrer zurückgegeben wird. Installieren Sie das öffentliche Register außerhalb des Repository. Befestigen Sie sein Verzeichnis Read-Only mit MEDICAL_KEY_REGISTRY_DIR. Verwenden Sie die tatsächliche numerische Mandantendatenbank ID. Erstellen Sie separate Schlüsseleinträge für separate Autorisierungsgrenzen. In diesem Beispiel werden illustrative Identifikatoren verwendet.
3. Legen Sie ein separates Zufallsmodell MEDICAL_GATEWAY_SECRET mit mindestens 32 Zeichen auf dem Portal und Gateway fest. Beschränken Sie den Gateway-Eingriff auf autorisierte Dienste. Verwenden Sie authentifiziert TLS für den Netzwerkverkehr zwischen Instituten und enden TLS auf internen Produktionswegen. Schützen Sie Klartext-Arbeitsverzeichnisse und Djangos Upload-Spool mit privatem Speicher-gestütztem oder verschlüsseltem Speicher. Das bereitgestellte Compose-Netzwerk ist eine lokale Forschungseinrichtung.
4. Führen Sie ein Berechtigungs-eingeschränktes Datenbankzugriffsjournal. Die RecordAccess-Zeilen enthalten den Akteur, die Institution, den Betrieb, den Status, den Zeitstempel und den opaken Objektverdau. Die Gateway-Fähigkeit wandert in einem Autorisierungsheader. Deaktivieren header/body Protokollierung. Forward-Ereignisse für die zugriffskontrollierte Speicherung und Überwachung von Lücken bei institutionellen Audits. Separate Journal-Verwaltung und Retention von klinischen Benutzerrollen.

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

## Rotation, Backups und Recovery

1. Bucket Versionierung aktivieren. Beschränken Sie den Zugriff auf alle alten Versionen und nehmen Sie ein unabhängiges verschlüsseltes Backup. Führen Sie das öffentliche Register, die Mandanten-zu-Schlüssel-Zuordnung und signierte Fingerabdrücke mit geschützten Backups. Bewahren Sie private Schlüssel unter KMS Verwahrung auf. Überprüfung der Verfügbarkeit KMS, der Kontowiederherstellung und des Zugriffs auf jeden erforderlichen historischen Schlüssel in der genehmigten Region.
2. Bereitstellen und Authentifizieren eines neuen Schlüsselpaares. Veröffentlichen Sie eine neue Registry-Version atomar, setzen Sie sie aktiv und markieren Sie die vorherige Version im Ruhestand. Neue Schreiber verwenden sofort die aktive Version. Eine pensionierte Version kann vorhandene Datensätze entschlüsseln.
3. Verschlüsseln Sie einen Datensatz mit `python manage.py seal_medical_record <object-key>`. Der Befehl überprüft die alten und neuen Umschläge und schreibt mit dem Original ETag als Voraussetzung. Eine gleichzeitige Änderung oder fehlende Bucket-Versionierung stoppt den Vorgang. Für Legacy-Klartext, Lieferung `--legacy-sha256 <approved-inventory-digest>` nach Überprüfung eines Backups. Normale Lektüren lehnen Legacy-Klartext ab. Die Wiederverschlüsselung bestehender Daten erfordert eine Entscheidung des Betreibers. Der Befehl unterstützt ein einzelnes bedingtes S3-Schreiben bis 5 GiB.
4. Testwiederfindung in einem isolierten Eimer. Stellen Sie ein verschlüsseltes Objekt und seine genehmigte Registrierung wieder her. Überprüfen Sie den signierten Inhalt und vergleichen Sie ihn mit einem vertrauenswürdigen Inventarverdau. Test Denial für die widerrufene Version und erfolgreiche Wiederherstellung der gedrehten Version. Bewahren Sie die Auditeinträge, das Testdatum, die Wiederherstellungsdauer, verantwortliche Personen und Ausnahmen auf. Überprüfen Sie die Aufbewahrung von Klartextversionen vor der Migration separat.
5. Deaktivieren Sie bei Schlüsselkompromittierung den betroffenen KMS Schlüssel und markieren Sie die widerrufene Registrierungsversion. Überprüfen Sie den vergangenen Zugriff und bewerten Sie die betroffene Modellherkunft neu. Ein gelöschter privater Entkapselungsschlüssel kann alle verbleibenden Kopien darunter unwiederbringlich machen. Planen Sie keine Zerstörung, bis die Verwahrer jede gespeicherte Kopie und Sicherung im Rahmen der Wiederherstellungsrichtlinie verifiziert haben.

<a id="hospital-local-datasets"></a>

## Lokale Krankenhausdatensätze

Verwenden Sie den gleichen Umschlag lokal für ein Verzeichnis von DICOM Scheiben, image/mask Paaren oder Erkennungsetiketten. Zuweisung eines stabilen Vermögenswerts UUID im Bestand des Instituts. Laufen `python manage.py site_dataset seal TENANT_ID ASSET_UUID /private/dataset /archive/study.aimer` auf dem eigenen Gastgeber des Krankenhauses. Um zu trainieren oder zu validieren, verwenden Sie `python manage.py site_dataset open TENANT_ID ASSET_UUID /archive/study.aimer /private-memory/study`. Das Output-Verzeichnis muss neu sein. Setzen Sie TMPDIR auf ein privates Speicher-gestütztes oder verschlüsseltes Volume, bevor Sie einen der beiden Befehle ausführen. Montieren Sie die wiederhergestellten Daten schreibgeschützt am vorhandenen Standortarbeiter- oder Bewerterpfad für die Studie und demontieren Sie dann das Verarbeitungsvolumen unter der lokalen Aufbewahrungsrichtlinie. Üben Sie die Wiederherstellung unter der Rolle dieses Instituts KMS aus, bevor Sie Quelldaten entfernen.

Die PostgreSQL Konto- und Kontrolldatenbank, Hostdateisysteme, Backups, Protokolle, Netzwerktransporte und Dateien, die von Forschern exportiert werden, erfordern einen einsatzspezifischen Schutz. Anwendungsverschlüsselung umfasst RustFS Forschungsaufzeichnungen und Datensätze, die mit dem lokalen Archivbefehl versiegelt sind. Konfigurieren Sie Volumen, Backup und Transportschutz an jeder Anlage. [Governance-Register](governance.md)

[Verschlüsselte Aggregation und Schlüsselverwaltung durch drei Kliniken](secure-aggregation.md).
