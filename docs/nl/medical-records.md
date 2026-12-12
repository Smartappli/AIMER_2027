<a id="encrypted-medical-records"></a>

# Versleutelde medische dossiers

[English](../medical-records.md) · [Français](../fr/medical-records.md) · **Nederlands** · [Deutsch](../de/medical-records.md)

Het portaal versleutelt elk geüpload beeld, masker, JSON-resultaat en modelcheckpoint voordat het in RustFS wordt opgeslagen. Nieuwe wachtwoorden gebruiken Argon2id. Bij een geslaagde aanmelding werkt Django oudere, ondersteunde wachtwoordhashes bij. De oefenomgeving gebruikt synthetische gegevens. Richt eerst de sleutels van uw instelling in voordat u onderzoeksgegevens importeert. [Versleuteling en ondertekening van medische dossiers](architecture.md#how-medical-records-are-encrypted-and-signed)

<a id="trust-and-access"></a>

## Vertrouwen en toegang

Bij elke schrijfactie maakt de dienst een onafhankelijke documentsleutel van 256 bits en een nonce van 96 bits voor AES-GCM. ML-KEM-768 brengt met de publieke sleutel van het ziekenhuis een gedeeld geheim tot stand. HKDF-SHA-384 leidt daaruit met een nieuw salt en een documentgebonden infoveld een verpakkingssleutel van 256 bits af. AES-GCM versleutelt hiermee de documentsleutel. De envelop verbindt het object aan de instelling, taak, bestemming, identificatiecode en sleutelversie. Een aparte ML-DSA-65-sleutel ondertekent een domeingescheiden SHA-384-hash van de envelopheader, versleutelde inhoud en GCM-tag. De dienst controleert de tag en de handtekening voordat hij de ontsleutelde inhoud gebruikt. De handtekening identificeert de instellingsdienst die het dossier verzegelde. Voor een bevestiging door een arts is een afzonderlijk bewijs van identiteit en bevoegdheid nodig. [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) · [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) · [HKDF](https://www.rfc-editor.org/rfc/rfc5869)

Het portaal en de interne ASGI-objectgateway gebruiken niet-exporteerbare AWS KMS-sleutels voor decapsulatie en ondertekening. Het portaal gebruikt de vastgelegde versie van `cryptography` voor encapsulatie en handtekeningcontrole met publieke sleutels. De dienst haalt elke publieke sleutel op via de geauthenticeerde KMS-API, vergelijkt de onveranderlijke sleutel-ARN en het verwachte algoritme en controleert de afzonderlijk geregistreerde SHA-256-vingerafdruk. Bij een ontbrekend register, gewijzigd document of onbeschikbare sleutel wordt de toegang geweigerd. [AWS KMS-sleutelspecificaties](https://docs.aws.amazon.com/kms/latest/developerguide/symm-asymm-choose-key-spec.html) · [ML-KEM](https://cryptography.io/en/51.0.1/hazmat/primitives/asymmetric/mlkem/) · [ML-DSA](https://cryptography.io/en/51.0.1/hazmat/primitives/asymmetric/mldsa/)

Voordat het portaal een publieke sleutel gebruikt, controleert het het toegestane gebruik en de algoritmen in het antwoord van KMS. Het verifieert elke nieuwe handtekening met de geregistreerde publieke ondertekeningssleutel voordat het het versleutelde dossier opslaat. [Sleutelcontroles](../../website/record_keys.py)

De tests op de native platforms vergelijken ML-KEM-768 en ML-DSA-65 met een onafhankelijk gebouwde liboqs-bibliotheek. Ze toetsen de interoperabiliteit van de geteste implementaties. FIPS 140-3-validatie via het CMVP betreft een specifieke cryptografische module en configuratie. [NIST CMVP](https://csrc.nist.gov/projects/cryptographic-module-validation-program)

1. Maak voor elke instelling of elk team dat dossiers opslaat in een ondersteunde EU-regio twee klantbeheerde sleutels aan. Gebruik `ML_KEM_768` voor `ENCAPSULATE_DECAPSULATE` en `ML_DSA_65` voor `SIGN_VERIFY`. De toepassing gebruikt `GetPublicKey`, `Decapsulate` en `Sign`. Beperk de toepassingsrol tot de goedgekeurde sleutel-ARN’s. Wijs het verwijderen van sleutels en het beheren van het sleutelbeleid toe aan een onafhankelijke beheerder. Stel de toegangsgegevens voor RustFS afzonderlijk in.
2. Controleer samen met de sleutelbeheerder van de instelling onafhankelijk de ARN en de SHA-256-vingerafdruk van elke DER-gecodeerde `SubjectPublicKeyInfo` die `GetPublicKey` teruggeeft. Installeer het publieke register buiten de repository en koppel de map alleen-lezen aan via `MEDICAL_KEY_REGISTRY_DIR`. Gebruik de numerieke tenant-ID uit de database en maak afzonderlijke sleutelvermeldingen aan voor omgevingen met verschillende toegangsrechten. De identificatiecodes hieronder zijn voorbeelden.
3. Stel op het portaal en de gateway hetzelfde afzonderlijke, willekeurige `MEDICAL_GATEWAY_SECRET` van minimaal 32 tekens in. Beperk toegang tot de gateway tot geautoriseerde diensten. Gebruik geauthenticeerde TLS tussen instellingen en regel TLS-terminatie op interne productieroutes. Bescherm tijdelijke werkmappen met ontsleutelde gegevens en de uploadbuffer van Django met afgeschermde opslag in het geheugen of versleutelde opslag. Het meegeleverde Compose-netwerk is bedoeld voor lokaal onderzoek.
4. Beperk de toegang tot het databasejournaal. De tabel `RecordAccess` registreert per gebeurtenis de actor, instelling, bewerking, status, tijd en een ondoorzichtige hash van het object. Het toegangsbewijs voor de gateway staat in de autorisatieheader. Schakel het loggen van headers en berichtinhoud uit. Stuur gebeurtenissen naar een afgeschermd auditlogboek waarin alleen nieuwe items kunnen worden toegevoegd en controleer op hiaten. Houd beheer en bewaartermijnen van dit logboek gescheiden van klinische gebruikersrollen.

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

1. Schakel versiebeheer voor de bucket in. Beperk de toegang tot oude versies en maak een onafhankelijke, versleutelde back-up. Bewaar ook het publieke register, de koppeling tussen tenants en sleutels en de goedgekeurde vingerafdrukken in beschermde back-ups. Laat privésleutels onder beheer van KMS. Controleer in de goedgekeurde regio of KMS beschikbaar is, het account kan worden hersteld en elke benodigde historische sleutel toegankelijk is.
2. Maak een nieuw sleutelpaar aan en verifieer het. Publiceer de nieuwe registerversie in één atomaire bewerking, maak haar actief en markeer de vorige versie als buiten gebruik. Nieuwe dossiers gebruiken onmiddellijk de actieve versie. Met de vorige versie kunnen bestaande dossiers nog worden ontsleuteld.
3. Versleutel een dossier opnieuw met `python manage.py seal_medical_record <object-key>`. Het commando controleert beide enveloppen en schrijft alleen als de oorspronkelijke ETag nog overeenkomt. Het stopt bij een gelijktijdige wijziging of als versiebeheer voor de bucket ontbreekt. Controleer voor oude, onversleutelde dossiers de back-up en geef `--legacy-sha256 <approved-inventory-digest>` mee. Een gewone leesopdracht weigert zulke dossiers. De beheerder beslist over herversleuteling. Per voorwaardelijke S3-schrijfopdracht kan maximaal 5 GiB worden verwerkt.
4. Test het herstel in een geïsoleerde bucket. Herstel een versleuteld object en het bijbehorende goedgekeurde register. Controleer de handtekening en vergelijk de inhoud met de hash uit een vertrouwde inventaris. Test of een ingetrokken versie wordt geweigerd en of gegevens na sleutelrotatie nog kunnen worden hersteld. Noteer de auditregistraties, testdatum, herstelduur, verantwoordelijken en uitzonderingen. Beoordeel afzonderlijk hoelang onversleutelde versies van vóór de migratie moeten worden bewaard.
5. Schakel bij een mogelijk gecompromitteerde sleutel de betrokken KMS-sleutel uit en markeer de registerversie als ingetrokken. Onderzoek eerdere toegang en controleer opnieuw de herkomst van de betrokken modellen. Als de private decapsulatiesleutel wordt verwijderd, kunnen alle resterende kopieën onder die sleutel onherstelbaar worden. Plan de vernietiging pas nadat de beheerders alle bewaarde kopieën en back-ups hebben getoetst aan het herstelbeleid.

<a id="hospital-local-datasets"></a>

## Datasets die in het ziekenhuis blijven

Gebruik dezelfde envelop voor een lokale map met DICOM-coupes, een beeld met een bijbehorend masker of detectielabels. Ken het materiaal in de instellingsinventaris een vaste UUID toe. Voer op de host van het ziekenhuis `python manage.py site_dataset seal TENANT_ID ASSET_UUID /private/dataset /archive/study.aimer` uit om het archief te maken. Open het voor training of validatie met `python manage.py site_dataset open TENANT_ID ASSET_UUID /archive/study.aimer /private-memory/study`. De uitvoermap moet nieuw zijn. Laat `TMPDIR` voor beide opdrachten naar afgeschermde opslag in het geheugen of een versleuteld volume verwijzen. Koppel de herstelde gegevens alleen-lezen aan op het studiepad van de lokale worker of beoordelaar. Ontkoppel het werkvolume vervolgens volgens het lokale bewaarbeleid. Oefen herstel met de KMS-rol van de instelling voordat u brongegevens verwijdert.

Beveilig de PostgreSQL-database met accounts en auditgegevens, de bestandssystemen, back-ups, logboeken, netwerkverbindingen en door onderzoekers geëxporteerde bestanden bij elke installatie. De toepassing versleutelt de onderzoeksdossiers in RustFS en de datasets die met de lokale archiefopdracht zijn verzegeld. Configureer ook de beveiliging van volumes, back-ups en transport. [Governanceregister](governance.md)

[Versleutelde aggregatie en sleutelbeheer door drie ziekenhuizen](secure-aggregation.md).
