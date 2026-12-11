"""Exercise Granian, PostgreSQL 19, RustFS and a real worker using disposable loopback services."""

import json
import os
import re
import secrets
import socket
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx

ROOT = Path(__file__).resolve().parents[1]
ML = ROOT / "imaging"
BIN = "Scripts" if os.name == "nt" else "bin"
PY = "python.exe" if os.name == "nt" else "python"


def docker_service(stack, image, port, flags, env):
    cached = subprocess.run(
        ["docker", "image", "inspect", image],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
    )
    if cached.returncode:
        # A registry may return a temporary gateway error while serving a layer.
        for delay in (0, 2, 4, 8):
            if delay:
                time.sleep(delay)
            pull = subprocess.run(["docker", "pull", image], env=env)
            if pull.returncode == 0:
                break
        else:
            pull.check_returncode()

    cid = subprocess.check_output(
        [
            "docker",
            "run",
            "--pull=never",
            "--rm",
            "--detach",
            "--publish",
            f"127.0.0.1::{port}",
            *flags,
            image,
        ],
        text=True,
        env=env,
    ).strip()
    stack.callback(
        subprocess.run,
        ["docker", "stop", "--time", "2", cid],
        stdout=subprocess.DEVNULL,
        check=True,
    )
    address = subprocess.check_output(["docker", "port", cid, f"{port}/tcp"], text=True).strip()
    return cid, address.rsplit(":", 1)[1]


def wait_http(url, host=None, expected=None):
    for _ in range(120):
        try:
            status = httpx.get(
                url, headers={"Host": host} if host else {}, timeout=1, trust_env=False
            ).status_code
            if status in ({expected} if expected is not None else range(200, 400)):
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"Service startup timed out: {url}")


def main():
    password = secrets.token_urlsafe(24)
    hospitals = ("alpha", "beta", "gamma")
    tokens = {name: secrets.token_hex(24) for name in hospitals}
    env = {
        **os.environ,
        "DJANGO_SETTINGS_MODULE": "AIMER2027.settings",
        "PGHOST": "127.0.0.1",
        "PGUSER": "postgres",
        "PGDATABASE": "postgres",
        "POSTGRES_PASSWORD": password,
        "PGPASSWORD": password,
        "DJANGO_SECRET_KEY": secrets.token_hex(32),
        "RUSTFS_ACCESS_KEY": secrets.token_hex(12),
        "RUSTFS_SECRET_KEY": secrets.token_hex(30),
        "AIMER_ADMIN_PASSWORD": password,
        "HOSPITAL_WORKER_TOKENS": json.dumps(tokens),
        "MODEL_REVIEW_TOKEN": secrets.token_hex(24),
        "ORTHANC_TENANTS": "alpha",
        "MEDICAL_GATEWAY_SECRET": secrets.token_hex(32),
        "NO_ALBUMENTATIONS_UPDATE": "1",
        "YOLO_OFFLINE": "true",
        "OMP_NUM_THREADS": "1",
        "AWS_EC2_METADATA_DISABLED": "true",
    }
    with TemporaryDirectory() as tmp, ExitStack() as stack:
        db, env["PGPORT"] = docker_service(
            stack,
            "postgres:19",
            5432,
            ["--tmpfs", "/var/lib/postgresql", "-e", "POSTGRES_PASSWORD"],
            env,
        )
        _, port = docker_service(
            stack,
            "rustfs/rustfs:1.0.7",
            9000,
            ["--tmpfs", "/data:rw,mode=0777", "-e", "RUSTFS_ACCESS_KEY", "-e", "RUSTFS_SECRET_KEY"],
            env,
        )
        env.update(
            OBJECT_ENDPOINT=f"http://127.0.0.1:{port}",
            OBJECT_BUCKET="aimer-test",
            AWS_ACCESS_KEY_ID=env["RUSTFS_ACCESS_KEY"],
            AWS_SECRET_ACCESS_KEY=env["RUSTFS_SECRET_KEY"],
        )
        orthanc_secret = secrets.token_urlsafe(24)
        _, pacs_port = docker_service(
            stack,
            "orthancteam/orthanc:26.11.1@sha256:25738bcd515926ac8d33cacf09729a410a32c0a65d6cb8e61bd86fce81a4cd30",
            8042,
            [
                "-e",
                "ORTHANC__REGISTERED_USERS",
                "-e",
                "ORTHANC__AUTHENTICATION_ENABLED",
                "-e",
                "ORTHANC__REMOTE_ACCESS_ALLOWED",
            ],
            {
                **env,
                "ORTHANC__REGISTERED_USERS": json.dumps({"research-test": orthanc_secret}),
                "ORTHANC__AUTHENTICATION_ENABLED": "true",
                "ORTHANC__REMOTE_ACCESS_ALLOWED": "true",
            },
        )
        env.update(
            ORTHANC_URL=f"http://127.0.0.1:{pacs_port}",
            ORTHANC_USER="research-test",
            ORTHANC_PASSWORD_FILE="-",
            ORTHANC_TENANT="alpha",
        )
        wait_http(env["ORTHANC_URL"] + "/system", expected=401)
        wait_http(env["OBJECT_ENDPOINT"] + "/health")
        for _ in range(60):
            if not subprocess.run(
                ["docker", "exec", db, "pg_isready", "-q", "-h", "127.0.0.1"]
            ).returncode:
                break
            time.sleep(0.5)

        def run(args, cwd=ROOT, *, input_data=None):
            subprocess.run(args, cwd=cwd, env=env, input=input_data, check=True, timeout=140)

        run(
            [
                sys.executable,
                "manage.py",
                "migrate_schemas",
                "--shared",
                "--noinput",
                "--verbosity",
                "0",
            ]
        )
        run([sys.executable, "manage.py", "initialize_workshop", "--email", "central@example.org"])
        setup = """import json, os
from accounts.models import User
from tenant_users.tenants.tasks import provision_tenant
for name in json.loads(os.environ['HOSPITAL_WORKER_TOKENS']):
    owner=User.objects.create_user(name+'@example.org',os.environ['AIMER_ADMIN_PASSWORD'])
    provision_tenant(name,name,owner,schema_name=name)
"""
        run([sys.executable, "manage.py", "shell", "-c", setup])
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            webport = sock.getsockname()[1]
        url = f"http://127.0.0.1:{webport}"
        from fixtures.medical_kms import provision

        env["MEDICAL_KEYRING"] = str(provision(Path(tmp) / "synthetic-kms", range(1, 12)))
        with socket.socket() as gateway_socket:
            gateway_socket.bind(("127.0.0.1", 0))
            gateway_port = gateway_socket.getsockname()[1]
        env["MEDICAL_GATEWAY_URL"] = f"http://127.0.0.1:{gateway_port}"
        env["MLFLOW_ALLOW_FILE_STORE"] = "true"
        env["MLFLOW_TRACKING_URI"] = (Path(tmp) / "mlruns").as_uri()
        granian = Path(sys.executable).parent / ("granian.exe" if os.name == "nt" else "granian")
        app = subprocess.Popen(
            [
                str(granian),
                "--interface",
                "asgi",
                "--host",
                "127.0.0.1",
                "--port",
                str(webport),
                "tools.fixtures.smoke_asgi:application",
            ],
            env=env,
            cwd=ROOT,
        )

        def stop(app):
            if app.poll() is not None:
                return
            if os.name == "nt":
                result = subprocess.run(
                    ["taskkill", "/PID", str(app.pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL,
                )
                if result.returncode and app.poll() is None:
                    result.check_returncode()
            else:
                app.terminate()
            app.wait(timeout=15)

        stack.callback(stop, app)
        gateway = subprocess.Popen(
            [
                str(granian),
                "--interface",
                "asgi",
                "--host",
                "127.0.0.1",
                "--port",
                str(gateway_port),
                "tools.fixtures.smoke_asgi:application",
            ],
            env={**env, "DJANGO_SETTINGS_MODULE": "AIMER2027.gateway_settings"},
            cwd=ROOT,
        )
        stack.callback(stop, gateway)
        wait_http(env["MEDICAL_GATEWAY_URL"] + "/api/v1/medical-objects/", expected=403)
        wait_http(url + "/connexion/", "alpha.localhost")

        def login(host, owner):
            session = stack.enter_context(
                httpx.Client(base_url=url, headers={"Host": host}, trust_env=False)
            )
            session.get("/connexion/").raise_for_status()
            response = session.post(
                "/connexion/",
                data={
                    "username": owner + "@example.org",
                    "password": password,
                    "csrfmiddlewaretoken": session.cookies["csrftoken"],
                },
            )
            assert response.status_code == 302, response.status_code
            return session

        browsers = {name: login(f"{name}.localhost", name) for name in hospitals}
        teams = {}
        departments = [(name, "radiologie") for name in hospitals]
        departments.append(("alpha", "cardio"))
        for hospital, slug in departments:
            admin = browsers[hospital]
            form = admin.get("/equipes/ajouter/")
            form.raise_for_status()
            owner_id = re.search(r'<option value="(\d+)">', form.text)
            assert owner_id
            response = admin.post(
                "/equipes/ajouter/",
                data={
                    "name": slug,
                    "slug": slug,
                    "owner": owner_id[1],
                    "csrfmiddlewaretoken": admin.cookies["csrftoken"],
                },
            )
            assert response.status_code == 302, response.status_code
            host = f"{slug}.{hospital}.localhost"
            teams[host] = login(host, hospital)
        mlpython = Path(os.environ.get("IMAGING_PYTHON", ML / ".venv" / BIN / PY))
        env.update(
            PORTAL_URL=url,
            COUNT_WEIGHTS=str(Path(tmp) / "test.pt"),
            SMOKE_IMAGE=str(Path(tmp) / "phantom.png"),
        )
        build = """import json, os
from pathlib import Path
from safetensors.torch import load_file
from ultralytics import YOLO
from benchmarks.fixtures import HERE, render
model=YOLO(str(HERE/'tiny.yaml'))
model.model.load_state_dict(load_file(str(HERE/'phantoms.safetensors')))
model.model.names={0:'cell',1:'marker'}
model.save(os.environ['COUNT_WEIGHTS'])
from workshop_ml.quality_data import file_hash
Path(os.environ['COUNT_WEIGHTS']+'.sha256').write_text(file_hash(os.environ['COUNT_WEIGHTS']))
render(128,128,[[0,18,24,36,42],[1,84,48,100,64]],100001).save(os.environ['SMOKE_IMAGE'])
for index, who in enumerate(json.loads(os.environ['HOSPITAL_WORKER_TOKENS'])):
    offset = 8 * index
    ds = Path(os.environ['SMOKE_IMAGE']).parent / who / 'fields'
    (ds / 'images/train').mkdir(parents=True)
    (ds / 'labels/train').mkdir(parents=True)
    (ds / 'data.yaml').write_text('train: images/train\\nnames: [cell, marker]\\n')
    for i in range(2):
        x = 20 + offset
        render(64, 64, [[i,x,16,x+16,32]], 410+i+offset).save(ds / f'images/train/{i}.png')
        (ds / f'labels/train/{i}.txt').write_text(f'{i} {(x+8)/64} 0.375 0.25 0.25\\n')
"""
        run([str(mlpython), "-c", build], ML)
        dicom = Path(tmp) / "synthetic.dcm"
        env["SMOKE_DICOM"] = str(dicom)
        run(
            [
                str(mlpython),
                "-c",
                """import os
from pydicom.dataset import FileDataset,FileMetaDataset
from pydicom.uid import generate_uid,ExplicitVRLittleEndian,SecondaryCaptureImageStorage
m=FileMetaDataset()
m.TransferSyntaxUID=ExplicitVRLittleEndian
m.MediaStorageSOPClassUID=SecondaryCaptureImageStorage
m.MediaStorageSOPInstanceUID=generate_uid()
d=FileDataset(os.environ["SMOKE_DICOM"],{},file_meta=m,preamble=bytes(128))
d.PatientID="SYNTHETIC"
d.PatientName="Synthetic"
d.StudyInstanceUID=generate_uid()
d.SeriesInstanceUID=generate_uid()
d.SOPClassUID=m.MediaStorageSOPClassUID
d.SOPInstanceUID=m.MediaStorageSOPInstanceUID
d.Rows=d.Columns=64
d.SamplesPerPixel=1
d.PhotometricInterpretation="MONOCHROME2"
d.BitsStored=d.BitsAllocated=8
d.HighBit=7
d.PixelRepresentation=0
d.PixelData=bytes(64*64)
d.save_as(os.environ["SMOKE_DICOM"],enforce_file_format=True)
""",
            ],
            ML,
        )
        ingested = httpx.post(
            env["ORTHANC_URL"] + "/instances",
            auth=("research-test", orthanc_secret),
            content=dicom.read_bytes(),
        )
        ingested.raise_for_status()
        series_id = ingested.json()["ParentSeries"]
        env["QUALITY_AUDIT_DB"] = str(Path(tmp) / "quality.sqlite3")
        prepare = "import sys; sys.path.insert(0,'tests'); from review_fixtures import counting_policies; from pathlib import Path; import os; counting_policies(Path(os.environ['SMOKE_IMAGE']).parent)"
        run([str(mlpython), "-c", prepare], ML)
        endpoints = {}
        for name in hospitals:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            token = secrets.token_hex(24)
            endpoint = f"http://127.0.0.1:{port}"
            service = subprocess.Popen(
                [
                    str(mlpython.parent / granian.name),
                    "--interface",
                    "asgi",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                    "workshop_ml.quality_gate:app",
                ],
                cwd=ML,
                env={
                    **env,
                    "REVIEW_SITE": name,
                    "REVIEW_ACCESS_TOKEN": token,
                    "REVIEW_ROOT": str(Path(tmp) / "review" / name),
                },
            )
            stack.callback(stop, service)
            wait_http(endpoint + "/health")
            endpoints[name] = {"url": endpoint, "token": token}
        env["REVIEW_ENDPOINTS"] = json.dumps(endpoints)
        jobrun = """import os, httpx
from workshop_ml.worker import poll
with httpx.Client(base_url=os.environ['PORTAL_URL'],headers={'Host':os.environ['HOSPITAL_HOST'],
        'Authorization':'Bearer '+os.environ['HOSPITAL_TOKEN']}) as portal, httpx.Client() as files:
    assert poll(portal,files) is True
from workshop_ml.release import poll as review
with httpx.Client(base_url=os.environ['PORTAL_URL'],headers={'Host':'localhost',
        'Authorization':'Bearer '+os.environ['MODEL_REVIEW_TOKEN']}) as portal, httpx.Client() as files:
    review(portal,files)
from workshop_ml.quality_audit import flush
flush()
"""

        def post(browser, path, **values):
            return browser.post(
                path, data={**values, "csrfmiddlewaretoken": browser.cookies["csrftoken"]}
            )

        def run_site(name, *, pacs_password=b""):
            env.update(
                HOSPITAL_TOKEN=tokens[name],
                HOSPITAL_HOST=f"{name}.localhost",
                SITE_DATASETS_DIR=str(Path(tmp) / name),
                COUNT_TRAIN_SIZE="64",
            )
            run([str(mlpython), "-c", jobrun], ML, input_data=pacs_password)

        for name in hospitals:
            team = teams[f"radiologie.{name}.localhost"]
            response = team.post(
                "/workshop/",
                data={"task": "count", "csrfmiddlewaretoken": team.cookies["csrftoken"]},
                files={"images": ("case.png", Path(env["SMOKE_IMAGE"]).read_bytes(), "image/png")},
            )
            assert response.status_code == 302, response.text[:300]
            assigned = team.get("/workshop/progress/").json()["jobs"][0]
            assert assigned["state"] == "queued"
            run_site(name)
            completed = team.get("/workshop/progress/").json()["jobs"][0]
            assert completed["id"] == assigned["id"] and completed["state"] == "done"
            assert completed["completed"] == completed["total"]
            report = team.get(completed["download"]).json()
            assert report["unit"] == "instances-per-plane" and len(report["cases"]) == 1
            for other in (*browsers.values(), *teams.values()):
                if other is not team:
                    visible = other.get("/workshop/progress/").json()["jobs"]
                    assert all(job["id"] != completed["id"] for job in visible)
                    assert other.get(completed["download"]).status_code == 404

        first = browsers["alpha"]
        request = {"task": "count", "orthanc_resource": "series", "orthanc_id": series_id}
        assert post(browsers["beta"], "/workshop/", **request).status_code == 400
        assert post(first, "/workshop/", **request).status_code == 302
        run_site("alpha", pacs_password=orthanc_secret.encode("utf-8"))
        orthanc_job = first.get("/workshop/progress/").json()["jobs"][0]
        assert orthanc_job["state"] == "done"
        reported_cases = first.get(orthanc_job["download"]).json()["cases"]
        assert [case["orthanc_instance_id"] for case in reported_cases] == [ingested.json()["ID"]]
        assert (
            post(first, "/workshop/", task="train_counter", dataset="fields", epochs=1).status_code
            == 302
        )
        run_site("alpha")
        seed = first.get("/workshop/progress/").json()["jobs"][0]
        assert seed["state"] == "done"
        for mode in ("individual", "successive", "average"):
            created = post(
                first,
                "/workshop/etudes/",
                title=mode,
                seed=seed["id"],
                mode=mode,
                poisoning_profile="v2" if mode == "individual" else "v3",
                rounds=1,
                participants=",".join(f"{name}.localhost" for name in hospitals),
            )
            assert created.status_code == 302, created.text[:300]
            study = created.headers["location"]
            if mode == "successive":
                for name in hospitals[1:]:
                    assert (
                        post(browsers[name], study, dataset="fields", epochs=1).status_code == 400
                    )
            for name in hospitals:
                assert post(browsers[name], study, dataset="fields", epochs=1).status_code == 302
                run_site(name)
            if mode == "average":
                run_site("alpha")
            endpoint = study + "result/"
            if mode == "individual":
                for owner in browsers.values():
                    assert owner.get(endpoint).status_code == 404
                    own = owner.get("/workshop/progress/").json()["jobs"][0]
                    assert owner.get(own["download"]).is_success
                    for other in browsers.values():
                        if other is not owner:
                            assert other.get(own["download"]).status_code == 404
            else:
                result = first.get(endpoint)
                assert result.is_success and result.content
                for name in hospitals[1:]:
                    shared = browsers[name].get(endpoint)
                    assert shared.is_success and shared.content == result.content
                assert teams["radiologie.alpha.localhost"].get(endpoint).status_code == 404
        gamma_policy = Path(tmp) / "review/gamma/v1/count/policy.json"
        policy = json.loads(gamma_policy.read_text())
        policy["holdout"][0]["patient"] = "training"
        gamma_policy.write_text(json.dumps(policy))
        assert (
            post(first, "/workshop/", task="train_counter", dataset="fields", epochs=1).status_code
            == 302
        )
        run_site("alpha")
        held = first.get("/workshop/progress/").json()["jobs"][0]
        assert held["state"] == "quarantine" and not held["download"]
        assert first.get(f"/workshop/result/{held['id']}/").status_code == 404
        env["HELD_ID"] = held["id"]
        run(
            [
                str(mlpython),
                "-c",
                """import os
from mlflow import MlflowClient
c=MlflowClient(tracking_uri=os.environ["MLFLOW_TRACKING_URI"])
exp=c.get_experiment_by_name("aimer/model-quality")
runs=c.search_runs([exp.experiment_id])
assert any(r.data.tags.get("aimer.job_id")==os.environ["HELD_ID"] and r.data.tags.get("site.gamma.reasons")=="patient_overlap" for r in runs)
""",
            ],
            ML,
        )
        run(
            [
                sys.executable,
                "manage.py",
                "shell",
                "-c",
                """from website.storage import client
from website.models import RecordAccess
from django.conf import settings
from website.envelope import MAGIC
s3=client().raw
objects=s3.list_objects_v2(Bucket=settings.OBJECT_BUCKET)["Contents"]
for item in objects:
    assert s3.get_object(Bucket=settings.OBJECT_BUCKET,Key=item["Key"],Range="bytes=0-8")["Body"].read()==MAGIC
assert RecordAccess.objects.filter(operation="read",outcome="verified").exists()
""",
            ]
        )
        print(
            "Three hospitals and four teams verified with Granian, PostgreSQL 19, RustFS and Ultralytics. "
            "The Orthanc series import, encrypted objects, quarantine and MLflow alert, "
            "private adaptations, successive training and Flower averaging passed."
        )


if __name__ == "__main__":
    main()
