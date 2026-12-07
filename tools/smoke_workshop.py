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
    cid = subprocess.check_output(
        ["docker", "run", "--rm", "--detach", "--publish", f"127.0.0.1::{port}", *flags, image],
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


def wait_http(url, host=None):
    for _ in range(120):
        try:
            if (
                httpx.get(
                    url, headers={"Host": host} if host else {}, timeout=1, trust_env=False
                ).status_code
                < 400
            ):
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
        "NO_ALBUMENTATIONS_UPDATE": "1",
        "YOLO_OFFLINE": "true",
        "OMP_NUM_THREADS": "1",
        "AWS_EC2_METADATA_DISABLED": "true",
    }
    with ExitStack() as stack, TemporaryDirectory() as tmp:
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
        wait_http(env["OBJECT_ENDPOINT"] + "/health")
        for _ in range(60):
            if not subprocess.run(
                ["docker", "exec", db, "pg_isready", "-q", "-h", "127.0.0.1"]
            ).returncode:
                break
            time.sleep(0.5)

        def run(args, cwd=ROOT):
            subprocess.run(args, cwd=cwd, env=env, check=True, timeout=140)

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
                "AIMER2027.asgi:application",
            ],
            env=env,
            cwd=ROOT,
        )

        def stop():
            if os.name == "nt" and app.poll() is None:
                subprocess.run(
                    ["taskkill", "/PID", str(app.pid), "/T", "/F"],
                    check=True,
                    stdout=subprocess.DEVNULL,
                )
            else:
                app.terminate()
            app.wait(timeout=15)

        stack.callback(stop)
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
        mlpython = ML / ".venv" / BIN / PY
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
        jobrun = """import os, httpx
from atelier_ml.worker import poll
with httpx.Client(base_url=os.environ['PORTAL_URL'],headers={'Host':os.environ['HOSPITAL_HOST'],
        'Authorization':'Bearer '+os.environ['HOSPITAL_TOKEN']}) as portal, httpx.Client() as files:
    assert poll(portal,files) is True
"""

        def post(browser, path, **values):
            return browser.post(
                path, data={**values, "csrfmiddlewaretoken": browser.cookies["csrftoken"]}
            )

        def run_site(name):
            env.update(
                HOSPITAL_TOKEN=tokens[name],
                HOSPITAL_HOST=f"{name}.localhost",
                SITE_DATASETS_DIR=str(Path(tmp) / name),
                COUNT_TRAIN_SIZE="64",
            )
            run([str(mlpython), "-c", jobrun], ML)

        for name in hospitals:
            team = teams[f"radiologie.{name}.localhost"]
            response = team.post(
                "/atelier/",
                data={"task": "count", "csrfmiddlewaretoken": team.cookies["csrftoken"]},
                files={"images": ("case.png", Path(env["SMOKE_IMAGE"]).read_bytes(), "image/png")},
            )
            assert response.status_code == 302, response.text[:300]
            assigned = team.get("/atelier/progress/").json()["jobs"][0]
            assert assigned["state"] == "queued"
            run_site(name)
            completed = team.get("/atelier/progress/").json()["jobs"][0]
            assert completed["id"] == assigned["id"] and completed["state"] == "done"
            assert completed["completed"] == completed["total"]
            report = team.get(completed["download"]).json()
            assert report["unit"] == "instances-per-plane" and len(report["cases"]) == 1
            for other in (*browsers.values(), *teams.values()):
                if other is not team:
                    visible = other.get("/atelier/progress/").json()["jobs"]
                    assert all(job["id"] != completed["id"] for job in visible)
                    assert other.get(completed["download"]).status_code == 404

        first = browsers["alpha"]
        assert (
            post(first, "/atelier/", task="train_counter", dataset="fields", epochs=1).status_code
            == 302
        )
        run_site("alpha")
        seed = first.get("/atelier/progress/").json()["jobs"][0]
        assert seed["state"] == "done"
        for mode in ("individual", "successive", "average"):
            created = post(
                first,
                "/atelier/etudes/",
                title=mode,
                seed=seed["id"],
                mode=mode,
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
                    own = owner.get("/atelier/progress/").json()["jobs"][0]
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
        print(
            "Three hospitals and four teams verified with Granian, PostgreSQL 19, RustFS and Ultralytics. "
            "Counting, private adaptations, successive training and Flower averaging passed."
        )


if __name__ == "__main__":
    main()
