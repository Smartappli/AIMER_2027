# How three hospitals open one shared model

**English** · [Français](fr/secure-aggregation.md) · [Nederlands](nl/secure-aggregation.md) · [Deutsch](de/secure-aggregation.md)

Alpha, Beta and Gamma each train a local copy of the same model. The coordinator can multiply the encrypted weights by each hospital’s public sample count and add the contributions. All three authorized evaluators must agree before the sum can be decrypted. Take a single weight as an example. If the hospitals produce values of 2, 4 and 6 from equal numbers of samples, the shared model gets a weight of 4.

```mermaid
sequenceDiagram
    participant H as Hospital trainers
    participant E as Three independent evaluators
    participant C as Coordinator
    H->>E: Private candidate from each site
    E->>E: Verify origin, influence and local performance
    E->>C: Signed commitments and encrypted contributions
    E->>E: All three sign the same sum and open it privately
    E->>E: Compare every weight and test the new model
    E->>C: Release only after three matching signatures
```

## Choosing a study mode

Use **Federated training** for native Flower segmentation with a timm ResNet-18 encoder and an SMP U-Net decoder. The two other study goals, keeping a private adapted copy or passing a checkpoint to the next site, explicitly share an approved starting model. The portal’s traditional checkpoint averaging gives the organizing worker individual checkpoints. External portals default to requiring encrypted averaging. Set `FEDERATION_REQUIRE_FHE=1` on a local portal to enforce the same restriction.

**Who can see the contributions?** Training images and validation cases stay at each hospital. The authorized independent evaluators can inspect all three candidate models in the clear to detect poisoning. The coordinator receives encrypted contributions, sample counts, commitments, aggregate assessment metrics and the released global model. Anyone with two inputs and their exact sum can derive the third. The study therefore needs rules on participation, collusion, access to the released model and retention.

## Operator setup

Before enrollment, run `python -m workshop_ml.secure_round plan` in the imaging environment. It counts federated U-Net ResNet-18 parameters from their shapes and queries the installed helper. Standard output reports tensor, coordinate and block counts and the bytes per encrypted contribution, weighted sum and decryption share. A single contribution and the sum have the same size. For a known coordinate count, run `aimer-fhe profile 16385` directly. This offline estimate covers protocol files. Budget separately for temporary copies, keys and transport.

1. Deploy the workshop imaging image, which includes `aimer-fhe`. For a native build, use Go 1.27.5 in `imaging/secureagg` and run the commands below. Set `AIMER_FHE_BIN` to the absolute binary path if it is outside the service PATH. Each hospital creates its own signing identity once on its reviewer machine. Protect the private directory and authenticate the public keys and policy digests outside the exchange.

```sh
go test -mod=readonly ./...
go build -mod=readonly -o /opt/aimer/bin/aimer-fhe .
```

2. From the imaging Python environment, generate the site identity. On the enrollment workstation, collect the three **public** keys and approved policy files. Generate one roster, then provision an identical trusted read-only copy at all sites, at the coordinator and at the portal release service. The examples below use mounted paths. Replace them with the authorized paths for your study.

```sh
python -m workshop_ml.secure_round identity /private/authority
python -m workshop_ml.secure_round enroll /trusted/roster.json --study segmentation-pilot \
  --baseline /trusted/seed.safetensors --policy v1 --rounds 2 \
  --hospital alpha /trusted/alpha.pub /trusted/alpha-policy.json \
  --hospital beta /trusted/beta.pub /trusted/beta-policy.json \
  --hospital gamma /trusted/gamma.pub /trusted/gamma-policy.json
```

| Setting | Who needs it and why |
| --- | --- |
| `FHE_ROSTER`, `FHE_PUBLIC_EXCHANGE` | All four roles. The exchange is restricted to study participants and contains signed records, ciphertexts and approved aggregates. |
| `FLOWER_BASELINE` | Coordinator, trainers and reviewers. Pin the same original safetensors checkpoint. |
| `FHE_SITE_INBOX` | One hospital’s trainer and its reviewer only. Holds the local candidate awaiting review. |
| `FHE_REVIEW_EXCHANGE` | The three authorized reviewers only. Contains clear candidate copies, decryption shares and the proposed aggregate. |
| `FHE_SITE_STATE`, `REVIEW_SITE`, `REVIEW_ROOT`, `QUALITY_AUDIT_DB` | Each reviewer. Its own protected signing key and round claims, enrolled site name, read-only validation references and durable alert journal. Configure `MLFLOW_TRACKING_URI` for alert delivery. |

3. Isolate these directories using separate mounts, access identities, encrypted storage and authenticated transport. All writers need atomic hard-link publication within their destination filesystem. A coordinator must have no access to the reviewer exchange, hospital inboxes or signing directories. Configure `FLOWER_STUDY`, `FLOWER_ROUNDS`, worker `HOSPITAL_HOST`, TLS and the dataset as described in the federation guide. Start one reviewer at each hospital, start the coordinator and have each owner submit the same study.

On Linux, give each exchange its own authorized group. Set the setgid bit and an inheritable ACL granting group access to new directories. Published records are group-readable there. Keep each signing directory private to its reviewer. On Windows, grant the corresponding service accounts inherited access on each shared directory.

```sh
python -m workshop_ml.secure_round peer
```

## Deploy each role on its own host

Use the [worker overlay](../deploy/hospital/secure-worker.yaml) as the installed node’s private `compose.local.yaml`. Add the coordinator’s TLS host and port as `FLOWER_ADDRESS` in the node’s `settings.env` and resume the installer. On the separate evaluator host use the [evaluator definition](../deploy/hospital/secure-evaluator.yaml). Use the [coordinator overlay](../deploy/hospital/secure-coordinator.yaml) with the repository’s central Compose file. The examples below run from the repository root on the corresponding host.

Set absolute host paths for each role in a private environment file. `FHE_ENROLLMENT_DIR` contains only the approved `roster.json`, `seed.safetensors` and `flower-ca.pem`. `FHE_PUBLIC_DIR` is shared by the study. `FHE_INBOX_DIR` connects one trainer and its evaluator. Only the three evaluators share `FHE_REVIEW_DIR`. Each evaluator also needs its own `FHE_AUTHORITY_DIR`, `FHE_VALIDATION_DIR`, enrolled `REVIEW_SITE` and authorized `MLFLOW_TRACKING_URI`. The coordinator needs its study-network IP as `FHE_BIND_ADDRESS` and its own `FHE_TLS_DIR` containing `server.pem` and `server.key`. Set `FLOWER_STUDY` and `FLOWER_ROUNDS` to match the roster. Provision the shared mounts over authenticated, encrypted storage before starting.

In the central environment file, set `MODEL_REVIEW_SITES` to the three enrolled subdomain names, separated by commas, for example `north-hospital,university-centre,research-clinic`. Set `HOSPITAL_WORKER_TOKENS` to a private JSON object mapping each PostgreSQL schema name (such as `north_hospital`) to its own worker token. For ordinary model reviews, `REVIEW_ENDPOINTS` maps each enrolled subdomain name to an evaluator object with `url` and `token` fields. On an external domain, set `INTERNAL_PORTAL_URL` to the HTTPS address of the portal reachable by the release verifier. The local demo uses Alpha, Beta and Gamma by default.

```sh
docker compose --project-directory . --env-file /private/evaluator.env -f deploy/hospital/secure-evaluator.yaml run --build --rm evaluator
docker compose --env-file /private/central.env -f compose.yaml -f deploy/hospital/secure-coordinator.yaml --profile federation up -d --build portal model-release flower
```

The evaluator starts `evaluator-alerts` on its own host. It shares the local `evaluator-audit` volume with the evaluator and keeps retrying every 30 seconds if MLflow is offline. Keep this volume when stopping services. Set `MLFLOW_TRACKING_TOKEN` if the tracking server requires a token. For installations that previously wrote `/authority/quality.sqlite3`, run the following command on that evaluator host after MLflow is available. It exits successfully when the old journal has no pending alerts.

```sh
docker compose --project-directory . --env-file /private/evaluator.env -f deploy/hospital/secure-evaluator.yaml run --build --rm --no-deps -e QUALITY_AUDIT_DB=/authority/quality.sqlite3 evaluator python -m workshop_ml.quality_audit --drain
```

## Failure, recovery and security limits

Any hospital can veto a candidate or the aggregate. A missing participant, changed policy, conflicting signature or unexpected aggregate prevents release. Look at the local quality journal and the MLflow experiment `aimer/model-quality`. After a failed round, retain the audit evidence, agree on the remediation and enroll a new study session with a fresh nonce. Never remove the round claim to force a second opening. Each round generates new decryption shares.

The BGV circuit in Lattigo uses bounded fixed-point inputs (absolute value at most 32, scale 2²⁰), encrypted addition and public integer multiplication. Each site supplies 1–1,000,000 approved examples and at most half the effective weight. Local gradient training runs in clear at the hospital. ML-DSA-65 signs the protocol. BGV relies on lattice assumptions. These tests establish functional behavior on synthetic data. Independent cryptographic assessment, deployment access checks and clinical validation remain necessary for hospital use.

TLS authenticates the coordinator. The encrypted integration test uses a conventional test certificate. A hospital seeking post-quantum protection for the channel must verify its negotiated transport and the storage used for the reviewer exchange separately.

[Federation](federation.md) · [Lattigo security model](https://github.com/tuneinsight/lattigo/blob/v6.3.0/SECURITY.md) · [ML-DSA / FIPS 204](https://csrc.nist.gov/pubs/fips/204/final)
