# Encrypted medical records

**English** · [Français](fr/medical-records.md) · [Nederlands](nl/medical-records.md) · [Deutsch](de/medical-records.md)

Provision the institution’s keys before uploading research records. The portal encrypts each image, mask, result JSON and model checkpoint before it enters RustFS. New passwords use Argon2id. Django upgrades supported older password hashes the next time the user signs in successfully with a password. The practice workshop uses synthetic data. [How medical records are encrypted and signed](architecture.md#how-medical-records-are-encrypted-and-signed)

## Trust and access

Each write generates a fresh 256-bit document key and a 96-bit nonce for AES-GCM. ML-KEM-768 establishes a shared secret with the hospital’s pinned public key. From that secret, HKDF-SHA-384 derives a 256-bit wrapping key using a fresh salt and a document-bound info field. AES-GCM then wraps the document key. The envelope binds the institution, job, object purpose, identifier and key version.

A separate ML-DSA-65 key signs a domain-separated SHA-384 digest of the envelope header, ciphertext and GCM tag. Before serving any plaintext, the service verifies both the tag and the signature. The signature identifies the institutional service that sealed the file. To record a clinician’s approval, the hospital needs a separate identity and authorization record. [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) · [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) · [HKDF](https://www.rfc-editor.org/rfc/rfc5869)

The portal and its internal ASGI object gateway use non-exportable AWS KMS keys for decapsulation and signing. The portal uses its locked `cryptography` dependency for public encapsulation and signature verification. Each public key is retrieved over the authenticated KMS API, matched to an immutable key ARN, checked for the expected algorithm and verified against a separately enrolled SHA-256 fingerprint. A missing registry, altered document or unavailable key prevents access. [AWS KMS key specifications](https://docs.aws.amazon.com/kms/latest/developerguide/symm-asymm-choose-key-spec.html) · [ML-KEM](https://cryptography.io/en/51.0.1/hazmat/primitives/asymmetric/mlkem/) · [ML-DSA](https://cryptography.io/en/51.0.1/hazmat/primitives/asymmetric/mldsa/)

Before using a public key, the portal checks its permitted use and algorithms against the KMS response. It verifies each new signature with the enrolled signing key before uploading the encrypted record. [Key checks](../website/record_keys.py)

The native platform tests compare ML-KEM-768 and ML-DSA-65 operations with an independent liboqs build. They establish interoperability for the tested implementations. FIPS 140-3 validation applies to a specific cryptographic module and configuration under the CMVP. [NIST CMVP](https://csrc.nist.gov/projects/cryptographic-module-validation-program)

1. In a supported EU region, create a customer-managed ML_KEM_768 key for ENCAPSULATE_DECAPSULATE and an ML_DSA_65 key for SIGN_VERIFY for each institution or team that stores records. The operations used by the application are GetPublicKey, Decapsulate and Sign. Scope the application role to its approved key ARNs. Keep deletion and key-policy administration under independent control. RustFS credentials are configured separately.
2. Independently validate the ARN and SHA-256 of each DER SubjectPublicKeyInfo returned by GetPublicKey with the institutional key custodian. Install the public registry outside the repository. Mount its directory read-only using MEDICAL_KEY_REGISTRY_DIR. Use the actual numeric tenant database ID. Create separate key entries for separate authorization boundaries. This example uses illustrative identifiers.
3. Set a separate random MEDICAL_GATEWAY_SECRET of at least 32 characters on the portal and gateway. Restrict gateway ingress to authorized services. Use authenticated TLS for network traffic between institutions and terminate TLS on internal production routes. Protect plaintext working directories and Django's upload spool with private memory-backed or encrypted storage. The provided Compose network is a local research setup.
4. Keep a permissions-restricted database access journal. Its RecordAccess rows hold the actor, institution, operation, status, timestamp and opaque object digest. The gateway capability travels in an authorization header. Disable header/body logging. Forward events to access-controlled, append-only institutional audit storage and monitor gaps. Separate journal administration and retention from clinical user roles.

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

## Rotation, backups and recovery

1. Enable bucket versioning. Restrict access to all old versions and take an independent encrypted backup. Keep the public registry, tenant-to-key mapping and signed-off fingerprints with protected backups. Keep private keys under KMS custody. Verify KMS availability, account recovery and access to each required historical key in the approved region.
2. Provision and authenticate a new key pair. Publish a new registry version atomically, set it active and mark the previous version retired. New writes immediately use the active version. A retired version can decrypt existing records.
3. Re-encrypt a record with `python manage.py seal_medical_record <object-key>`. The command verifies the old and new envelopes and writes with the original ETag as a precondition. A concurrent modification or missing bucket versioning stops the operation. For legacy cleartext, supply `--legacy-sha256 <approved-inventory-digest>` after verifying a backup. Normal reads reject legacy plaintext. Re-encryption of existing data requires an operator decision. The command supports a single conditional S3 write up to 5 GiB.
4. Test recovery in an isolated bucket. Restore one encrypted object and its approved registry. Verify the signed content and compare it with a trusted inventory digest. Test denial for the revoked version and successful recovery of the rotated version. Keep the audit entries, test date, restore duration, accountable people and exceptions. Review retention of pre-migration cleartext versions separately.
5. On key compromise, disable the affected KMS key and mark the registry version revoked. Review past access and re-evaluate affected model provenance. A deleted private decapsulation key can make all remaining copies under it unrecoverable. Do not schedule destruction until custodians have verified every retained copy and backup under the recovery policy.

## Hospital-local datasets

Use the same envelope locally for a directory of DICOM slices, image/mask pairs or detection labels. Assign a stable asset UUID in the institution’s inventory. Run `python manage.py site_dataset seal TENANT_ID ASSET_UUID /private/dataset /archive/study.aimer` on the hospital’s own host. To train or validate, use `python manage.py site_dataset open TENANT_ID ASSET_UUID /archive/study.aimer /private-memory/study`. The output directory must be new. Set TMPDIR to a private memory-backed or encrypted volume before running either command. Mount the restored data read-only at the existing site worker or evaluator path for the study, then unmount the processing volume under the local retention policy. Exercise recovery under that institution’s KMS role before removing source data.

The PostgreSQL account and control database, host filesystems, backups, logs, network transport and files exported by researchers require deployment-specific protection. Application encryption covers RustFS research records and datasets sealed with the local archive command. Configure volume, backup and transport protection at each installation. [Governance register](governance.md)

[Three-hospital encrypted aggregation and key custody](secure-aggregation.md).
