# Contributing to AIMER2027

The Django portal uses Python 3.15 and PostgreSQL 19. The imaging service pins CPython 3.15.2 and has its own uv lock. Install uv and follow the [operations guide](docs/exploitation.md) to configure the services. Open `docs/index.html` or `docs/en/index.html` to edit the public tour. The screenshots use fictional organizations and `.example` addresses.

## Local checks

Each service declares its dependencies and Python version in its own `pyproject.toml`. Its `uv.lock` pins the resolved versions used by Docker, CI and local installs. Use `uv sync --locked` for development or add `--no-dev` for production. A downstream pip user can generate a snapshot on demand with `uv export --locked --no-dev --no-emit-project --format requirements-txt`.

Run the following commands at the repository root. PostgreSQL must be reachable and the test user needs permission to create a database.

Use `uv run --locked prek autoupdate --check` to check Git-based hook revisions. Apply available revisions with `uv run --locked prek autoupdate`. The current configuration uses built-in and local hooks. Their tool versions are tracked in the uv lockfiles.

```sh
uv sync --locked
uv run --locked prek install
uv run --locked prek run --stage pre-commit --all-files
uv run --locked prek run --stage pre-push --all-files --verbose
```

Pre-commit checks both locks, Django compatibility, Ruff lint and formatting, mypy and Django templates. The Ruff lint hook applies safe fixes. Review and stage any fixes before retrying the commit. The separate formatting hook runs in check mode. The pre-push hook runs the three-hospital Django suite and checks coverage. This focused test checks the same account as an owner at Alpha, a member at Beta and an outsider at Gamma.

```sh
uv run --locked python manage.py test website.tests.TenantInterfaceTests.test_shared_user_can_manage_members_only_where_they_are_owner
```

In a pull request, identify the affected role, subdomain, expected behavior and observed result. When changing authorization, verify isolation across the three hospital subdomains. [Report an issue](https://github.com/Smartappli/AIMER_2027/issues/new/choose)

Dependabot can automatically merge a signed minor or patch update into `main` once prek, the three-hospital Django suite and the imaging suite with its counting benchmark pass. Every dependency in a grouped update must qualify. Major updates, unclassified versions and PRs with additional commits require manual review.

## Imaging checks

From `imaging/`, run the same suite as GitHub Actions. The tests exercise hospital-local training, a Flower gRPC round and literature retrieval. Native installs require a C/C++ toolchain for packages built from source. The imaging Dockerfile includes a compiler in its dependency build stage.

```sh
uv sync --locked --python 3.15.2 --extra rag
uv run --locked --extra rag coverage erase
uv run --locked --extra rag coverage run -m unittest discover -s tests
uv run --locked --extra rag coverage combine
uv run --locked --extra rag python ../.github/scripts/coverage_quality.py
uv run --locked --extra rag python -m benchmarks.count --baseline benchmarks/reference.json
```

From the repository root, `uv run --locked python tools/smoke_workshop.py` starts disposable PostgreSQL 19 and RustFS containers and launches Granian. A radiology team at each of the three hospitals submits a count and downloads its own report. The test also checks cross-hospital access and trains a shared model in all three study modes. Install both uv environments first. [Counting benchmark](docs/benchmark.md)

## Platform tests

The CI job that runs prek also builds the production portal and private PDF parser. Run its image checks from the repository root with Docker and Python.

```sh
docker build --target pdf-parser --tag aimer-pdf-parser:ci .
docker build --target portal --tag aimer-portal:ci .
python -m tools.smoke_portal_images aimer-portal:ci aimer-pdf-parser:ci
```

The check starts both image entry points with an isolated socket volume. It reads the example JSON profile over HTTP, renders four French catalogue cards from packaged resources, verifies their export digests, and extracts two pages from a synthetic PDF through both the socket and the portal's native parser. [Service boundaries and acceptance criteria (French)](docs/plans/frontieres-services.fr.md)

GitHub Actions runs the Django suite and native CPU imaging tests on Ubuntu and Windows. A separate advisory workflow runs these tests on Apple Silicon and checks Django and worker resources on Intel Macs. The imaging checks exercise segmentation, classification, counting, augmentation, site training and worker scheduling. The Linux imaging workflow also runs the service integrations and historical benchmarks. [Native platform runs](https://github.com/Smartappli/AIMER_2027/actions/workflows/platforms.yml) · [Optional macOS runs](https://github.com/Smartappli/AIMER_2027/actions/workflows/native-macos.yml)

To reproduce the partition checks locally, run the following command from `imaging/`. The suite creates synthetic PNG, DICOM and NIfTI files in temporary directories. It checks the exit code, the profile accepted by the catalogue and the separate local pixel report. When adding a case, specify the expected counts for all three partition pairs independently of the implementation.

```sh
uv run --locked python -m unittest discover -s tests -p "test_input_profile*.py"
```

With PostgreSQL 19 and Google Chrome installed, run `uv run --locked --group browser python manage.py test tools.browser_queue` from the repository root. Django creates a test database. Chrome signs in as each hospital owner, checks the reported device inventory and queued jobs, then waits for Granian to serve the next progress update. The test verifies that the translated empty state replaces the job rows without a page reload.

### Archived medical record

With the project's PostgreSQL test database configured, run the storage reader against a fixed synthetic record.

```sh
uv run --locked python manage.py test website.test_medical_storage.MedicalRecordsTests.test_reads_archived_v1_record
```

The 5,132-byte fixture has SHA-256 `c96ffa78007dcd6b8e10a9c84a2210e3f54f6d62c70282c7b069abc103cae5ee`. The unmodified `envelope.seal` at commit `1e3aca3` wrote it using liboqs 0.16.0 for ML-KEM encapsulation and the disposable KMS for ML-DSA signing. The fixture helper defines the public test seeds, synthetic object name and expected plaintext. The test reads the archived bytes through `MedicalStorage.get_object` and compares its result with that plaintext. Repeating the original sealing operation generates a different valid ciphertext because the writer uses fresh randomness. [Historical writer](https://github.com/Smartappli/AIMER_2027/blob/1e3aca3e07d3e455aa513328e3d84ad28bd88024/website/envelope.py) · [Test keys and content](tools/fixtures/legacy_record.py) · [Archived v1 envelope](tools/fixtures/medical-record-v1.aimer)

CI also opens the archive and seals and opens a fresh record with the code installed in the portal image. Only the synthetic fixtures are mounted. Run this from the checkout after building `aimer-portal:ci`.

```sh
docker run --rm --pull=never --network none --read-only --tmpfs /tmp \
  --mount "type=bind,source=$PWD/tools/fixtures,target=/app/tools/fixtures,readonly" \
  -e DJANGO_SETTINGS_MODULE=AIMER2027.settings aimer-portal:ci python -m tools.fixtures.legacy_record
```

The paired archive study compares four migration policies on the same historical ciphertexts. It includes a verified inventory, a byte-budget planner, raw observations and a Linux reproduction script. [Protocol, results and commands](docs/experiments/archive-recovery.fr.md)

## Coverage

Both the portal and imaging suites require at least **85% of executable lines and 85% of branches**, measured separately before rounding. For the portal, the threshold covers application code, migrations and Django entry points. Tests and the virtual environment are excluded. The badge in the README shows the required threshold. CI artifacts contain the measured values for each commit.

```sh
uv run --locked coverage report --show-missing
uv run --locked coverage html
```

Open `reports/coverage/html/index.html` to inspect missed lines and branches. GitHub Actions displays static checks and changes in coverage against the base commit when a reference report exists. The `couverture` artifact contains HTML, Cobertura XML and JSON reports for 90 days. The imaging workflow publishes its own coverage, counting history and scientific retrieval benchmark. Imaging tests require reachable PostgreSQL, Qdrant and Neo4j services. The test account creates and removes a disposable PostgreSQL database. [Knowledge service configuration](docs/knowledge.md) [CI runs](https://github.com/Smartappli/AIMER_2027/actions/workflows/ci.yml)
