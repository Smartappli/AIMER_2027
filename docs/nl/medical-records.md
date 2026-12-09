<a id="encrypted-medical-records"></a>

# Versleutelde medische dossiers

[English](../medical-records.md) · [Français](../fr/medical-records.md) · **Nederlands** · [Deutsch](../de/medical-records.md)

Het portaal versleutelt elke geüploade afbeelding, masker, resultaat JSON en modelcontrolepunt voordat het binnenkomt RustFS. Nieuwe wachtwoorden gebruiken Argon2id. Bestaande ondersteund Django hashes upgrade op een succesvolle wachtwoord login. De praktijk workshop maakt gebruik van synthetische data. Het verstrekken van institutionele sleutels voordat onderzoeksdossiers worden opgenomen. [Hoe medische dossiers worden versleuteld en ondertekend](architecture.md#how-medical-records-are-encrypted-and-signed)

<a id="trust-and-access"></a>

## Vertrouwen en toegang

Elk schrijven genereert een onafhankelijke 256-bit documentsleutel en een 96-bit nonce voor AES-GCM. ML-KEM-768 stelt een gedeeld geheim vast met behulp van een openbare sleutel in het ziekenhuis. HKDF-SHA-384 met een vers zout en een documentgebonden infoveld is de 256-bit-verpakkingssleutel. AES-GCM de documentsleutel omwikkelt. De envelop bindt de instelling, taak, doel van het object, identificatie en sleutelversie. Een aparte ML-DSA-65 sleutel tekent een domein-gescheiden SHA-384 samenvatting van de envelop header, ciphertext en GCM tag. De dienst controleert de GCM tag en handtekening voordat een platte tekst wordt gebruikt. De handtekening identificeert de institutionele dienst die het dossier verzegelde. De erkenning van een arts vereist zijn eigen identiteits- en vergunningsdossier. [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) · [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) · [HKDF](https://www.rfc-editor.org/rfc/rfc5869)

Het portaal en de interne ASGI objectgateway gebruiken niet-exporteerbare AWS KMS sleutels voor ontkapseling en ondertekening. Gebruik van openbare operaties liboqs-python met een gepinde inheemse bouw. Elke publieke sleutel wordt opgehaald boven de gewaarmerkte KMS API en is afgestemd op een onveranderlijke sleutel ARN, gecontroleerd op het verwachte algoritme en geverifieerd aan de hand van een afzonderlijk opgenomen SHA-256 vingerafdruk. Een ontbrekend register, gewijzigd document of niet-beschikbaar sleutel voorkomt toegang. [AWS KMS belangrijkste specificaties](https://docs.aws.amazon.com/kms/latest/developerguide/symm-asymm-choose-key-spec.html) · [liboqs-python](https://github.com/open-quantum-safe/liboqs-python)

1. In een ondersteunde regio EU een door de klant beheerde ML_KEM_768 sleutel voor ENCAPSULATE_DECAPSULATE en een ML_DSA_65 sleutel voor SIGN_VERIFY aanmaken voor elke instelling of elk team dat gegevens bewaart. De operaties die door de toepassing worden gebruikt zijn GetPublicKey, Decapsulate en Sign. Toepassingsgebied van de toepassingsrol op de goedgekeurde sleutel ARNs. Houd verwijdering en beheer van sleutel-beleid onder onafhankelijke controle. RustFS De referenties worden apart geconfigureerd.
2. Onafhankelijk valideren van de ARN en SHA-256 van elk DER OnderwerpPublicKeyInfo teruggegeven door GetPublicKey met de institutionele sleutelbewaarder. Installeer het publieke register buiten de opslagplaats. De map alleen-lezen aankoppelen met MEDICAL_KEY_REGISTRY_DIR. Gebruik de werkelijke numerieke huurder database ID. Maak aparte sleutelvermeldingen aan voor afzonderlijke autorisatiegrenzen. Dit voorbeeld gebruikt illustratieve identificatiemiddelen.
3. Stel een aparte willekeurige MEDICAL_GATEWAY_SECRET van ten minste 32 tekens in op het portaal en de gateway. Beperk de gateway-ingang tot geautoriseerde diensten. Geauthentificeerd gebruik TLS voor netwerkverkeer tussen instellingen en beëindiging TLS op interne productieroutes. Bescherm plaintext werkende mappen en Django's upload spool met privé geheugen-backed of gecodeerde opslag. Het aangeboden Compose-netwerk is een lokale onderzoeksopstelling.
4. Houd een toegangsjournaal voor de database beperkt. De RecordAccess rijen houden de actor, instelling, werking, status, tijdstempel en ondoorzichtig object vertakking. De gateway-mogelijkheid reist in een autorisatiekop. Schakel header/body logging uit. Doorsturen van gebeurtenissen naar toegang gecontroleerde, alleen toevoegen institutionele audit opslag en monitoren hiaten. Aparte toediening en retentie van klinische gebruikersrollen.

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

## Rotatie, back-ups en herstel

1. Bucket versiering inschakelen. Beperk de toegang tot alle oude versies en neem een onafhankelijke gecodeerde back-up. Houd het publieke register, huurder-tot-key mapping en afgetekende vingerafdrukken met beschermde back-ups. Houd privésleutels onder KMS bewaring. Verifiëren KMS beschikbaarheid, rekeningherstel en toegang tot elke vereiste historische sleutel in de goedgekeurde regio.
2. Voorzien en authenticeren van een nieuw sleutelpaar. Publiceer een nieuwe registry versie atomisch, zet het actief en markeer de vorige versie met pensioen. Nieuwe schrijfsels maken onmiddellijk gebruik van de actieve versie. Een gepensioneerde versie kan bestaande records decoderen.
3. Herversleutel een record met `python manage.py seal_medical_record <object-key>`. Het commando controleert de oude en nieuwe enveloppen en schrijft met het origineel ETag als voorwaarde. Een gelijktijdige wijziging of ontbrekende emmer versiering stopt de operatie. Voor legacy cleartext, levering `--legacy-sha256 <approved-inventory-digest>` na verificatie van een back-up. Normale lezingen weigeren legacy plaintext. Herversleuteling van bestaande gegevens vereist een besluit van de exploitant. Het commando ondersteunt een enkele voorwaardelijke S3 schrijf tot 5 GiB.
4. Testherstel in een geïsoleerde emmer. Herstellen van een gecodeerd object en de goedgekeurde register. Controleer de ondertekende inhoud en vergelijk het met een vertrouwde inventaris. Test ontkenning voor de ingetrokken versie en succesvol herstel van de gedraaide versie. Houd de auditinzendingen, testdatum, herstel duur, verantwoordelijk mensen en uitzonderingen. Bekijk de retentie van versies met duidelijke tekst vóór migratie afzonderlijk.
5. Bij sleutelcompromis, schakel de betreffende KMS sleutel uit en markeer de registry versie ingetrokken. Evaluatie van eerdere toegang en herevaluatie van de betrokken model herkomst. Een verwijderde private onthoofdingssleutel kan alle overgebleven kopieën onder het niet-herstelbaar maken. Plan geen vernietiging totdat bewaarders alle bewaarde kopieën en back-ups in het kader van het herstelbeleid hebben gecontroleerd.

<a id="hospital-local-datasets"></a>

## Ziekenhuis-lokale datasets

Gebruik dezelfde envelop lokaal voor een directory van DICOM plakken, image/mask paar of detectielabels. In de inventaris van de instelling een stabiel actief UUID toe te wijzen. Run `python manage.py site_dataset seal TENANT_ID ASSET_UUID /private/dataset /archive/study.aimer` op het ziekenhuis eigen gastheer. Om te trainen of te valideren, gebruiken `python manage.py site_dataset open TENANT_ID ASSET_UUID /archive/study.aimer /private-memory/study`. De uitvoermap moet nieuw zijn. Stel TMPDIR in op een privé-geheugen ondersteund of gecodeerd volume voordat u een van beide commando's uitvoert. Monteer de herstelde gegevens alleen-lezen op de bestaande site werknemer of beoordelaar pad voor het onderzoek, vervolgens ontkoppelen van de verwerking volume onder het lokale bewaarbeleid. Oefen de terugvordering uit hoofde van die instelling KMS rol alvorens brongegevens te verwijderen.

De PostgreSQL account- en controledatabase, host bestandssystemen, back-ups, logs, netwerktransport en bestanden die door onderzoekers worden geëxporteerd, vereisen implementatiespecifieke bescherming. Toepassingscodering omvat RustFS onderzoeksrecords en datasets die zijn verzegeld met het lokale archiefcommando. Volume, back-up en transportbescherming instellen bij elke installatie. [Governanceregister](governance.md)

[Versleutelde aggregatie en sleutelbeheer door drie ziekenhuizen](secure-aggregation.md).
