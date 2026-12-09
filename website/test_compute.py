from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch

from django.db import connections
from django.test import Client as Browser
from django.test import SimpleTestCase, TransactionTestCase, override_settings
from django.utils import timezone
from django.utils.translation import override
from tenant_users.tenants.tasks import provision_tenant
from tenant_users.tenants.utils import create_public_tenant

from . import compute, jobs, storage
from .models import Client, ComputeNode, ImagingJob
from .tests import HospitalFixtures

CPU = {"id": "cpu", "name": "CPU"}
GPU = {"id": "cuda:0", "name": "Site GPU", "free_mib": 2200, "total_mib": 4000}
NPU = {"id": "npu:0", "name": "Site NPU"}
OPENVINO = {"id": "openvino:0", "name": "Intel NPU"}


def report(*devices):
    return {"node": "radiology", "devices": [CPU, *devices]}


class InventoryTests(SimpleTestCase):
    def test_inventory_contract(self):
        compute.validate_report(report(GPU, NPU, OPENVINO))
        invalid: object
        for invalid in (
            None,
            [],
            {},
            {"node": "bad.host", "devices": [CPU]},
            {"node": "n", "devices": []},
            report(CPU),
            {"node": "n", "devices": [GPU]},
            report({"id": "cuda:0"}),
            report({**GPU, "id": "auto"}),
            report({**GPU, "name": "line\nbreak"}),
            report({**GPU, "ready": 1}),
            report({**GPU, "total_mib": True}),
            report({**GPU, "free_mib": 5000}),
            report({**GPU, "patient": "unexpected"}),
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                compute.validate_report(invalid)

    def test_available_memory_and_strict_preferences(self):
        larger = {**GPU, "id": "xpu:1", "free_mib": 3000}
        self.assertEqual(
            compute.slots([CPU, GPU, larger, NPU, OPENVINO], set()),
            {
                "auto": "xpu:1",
                "gpu": "xpu:1",
                "cpu": "cpu",
                "npu": "npu:0",
            },
        )
        self.assertEqual(
            compute.slots([CPU, {**GPU, "ready": False}, NPU], {"npu:0"}), {"cpu": "cpu"}
        )
        self.assertEqual(compute.slots([CPU, OPENVINO], set()), {"auto": "cpu", "cpu": "cpu"})
        self.assertEqual(compute.slots([CPU], {"cpu"}), {})


@override_settings(WORKER_TOKENS={"alpha": "first", "beta": "second", "gamma": "third"})
class TenantComputeTests(HospitalFixtures):
    def test_expired_leases_return_to_the_visible_queue_and_can_be_reclaimed(self):
        now = timezone.now()
        for tenant, owner, token, expiry in (
            (self.alpha, self.alice, "first", now - timedelta(seconds=1)),
            (self.beta, self.bob, "second", None),
            (self.gamma, self.carol, "third", now + timedelta(minutes=5)),
        ):
            with self.subTest(tenant=tenant.schema_name):
                job = ImagingJob.objects.create(
                    hospital=tenant,
                    state="running",
                    task="segment",
                    attempt=1,
                    completed=4,
                    total=9,
                    expires=expiry,
                    device="cpu",
                    resources={"wall_seconds": 3, "cpu_percent": 20, "cpu_seconds": 1},
                )
                owner_ui = self.login(owner, tenant.get_primary_domain().domain)
                active = tenant.pk == self.gamma.pk
                self.assertEqual(owner_ui.get("/").context["running_jobs"], int(active))
                snapshot = owner_ui.get("/workshop/progress/?capacity=1").json()
                self.assertEqual(snapshot["capacity"]["running"], int(active))
                self.assertEqual(snapshot["capacity"]["queued"], int(not active))
                self.assertEqual(len(snapshot["jobs"]), 1)
                row = snapshot["jobs"][0]
                self.assertEqual(row["id"], str(job.pk))
                self.assertEqual(row["state"], "running" if active else "queued")
                self.assertEqual((row["completed"], row["total"]), (4, 9) if active else (0, 0))
                self.assertEqual(row["resources"], job.resources if active else {})
                self.assertContains(owner_ui.get("/workshop/"), "<progress", count=int(active))
                with patch.object(storage, "client"):
                    claimed = self.claim(tenant.schema_name, token, report()).json()["job"]
                if active:
                    self.assertIsNone(claimed)
                else:
                    self.assertEqual((claimed["id"], claimed["attempt"]), (str(job.pk), 2))
                    self.assertEqual(owner_ui.get("/").context["running_jobs"], 1)

    def test_status_checks_the_authenticated_site_without_claiming_work(self):
        api = "/api/v1/worker/status/?node=radiology"
        queued = ImagingJob.objects.create(hospital=self.alpha, task="segment", state="queued")
        beta = Browser(HTTP_HOST="beta.localhost")
        self.assertEqual(beta.get(api, HTTP_AUTHORIZATION="Bearer first").status_code, 403)
        self.assertIsNone(self.claim("beta", "second", report(GPU)).json()["job"])
        alpha = Browser(HTTP_HOST="alpha.localhost")
        self.assertEqual(
            alpha.get(api, HTTP_AUTHORIZATION="Bearer first").json(),
            {"node": "radiology", "schema": "alpha", "online": False},
        )
        self.assertTrue(beta.get(api, HTTP_AUTHORIZATION="Bearer second").json()["online"])
        self.assertEqual(
            alpha.get("/api/v1/worker/status/", HTTP_AUTHORIZATION="Bearer first").status_code, 400
        )
        ComputeNode.objects.filter(tenant=self.beta).update(
            last_seen=timezone.now() - timedelta(minutes=3)
        )
        self.assertFalse(beta.get(api, HTTP_AUTHORIZATION="Bearer second").json()["online"])
        queued.refresh_from_db()
        self.assertEqual(queued.state, "queued")

    def claim(self, host, token, body):
        return Browser(HTTP_HOST=f"{host}.localhost").post(
            "/api/v1/jobs/claim/",
            body,
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {token}",
        )

    def test_three_sites_only_claim_compatible_work_and_show_their_own_inventory(self):
        alpha = self.login(self.alice, "alpha.localhost")
        for preference in ("npu", "gpu", "gpu", "cpu"):
            self.assertEqual(
                alpha.post(
                    "/workshop/", {"task": "federated", "compute_preference": preference}
                ).status_code,
                302,
            )
        beta_job = ImagingJob.objects.create(hospital=self.beta, task="segment", state="queued")
        gamma_job = ImagingJob.objects.create(
            hospital=self.gamma, task="train_counter", state="queued", compute_preference="npu"
        )
        self.assertEqual(self.claim("beta", "first", report(GPU)).status_code, 403)
        self.assertEqual(self.claim("alpha", "first", {"tenant": "gamma"}).status_code, 400)
        with patch.object(storage, "client"):
            first = self.claim("alpha", "first", report(GPU)).json()["job"]
            cpu = self.claim("alpha", "first", report(GPU)).json()["job"]
            self.assertEqual((first["device"], cpu["device"]), ("cuda:0", "cpu"))
            self.assertIsNone(self.claim("alpha", "first", report(GPU)).json()["job"])
            beta = self.claim("beta", "second", report(OPENVINO)).json()["job"]
            gamma = self.claim("gamma", "third", report(NPU)).json()["job"]
            self.assertEqual((beta["id"], beta["device"]), (str(beta_job.pk), "cpu"))
            self.assertEqual((gamma["id"], gamma["device"]), (str(gamma_job.pk), "npu:0"))
            running = ImagingJob.objects.get(pk=first["id"])
            sample = {
                "wall_seconds": 2,
                "cpu_seconds": 1,
                "cpu_percent": 50,
                "accelerator_allocated_mib": 50,
                "accelerator_peak_mib": 100,
                "accelerator_device_percent": 75,
            }
            update = {"action": "heartbeat", "lease": first["lease"], "resources": sample}
            self.assertEqual(
                jobs.update(self.alpha, running.pk, {**update, "inventory": report(GPU)})[0], 200
            )
            invalid_updates: list[dict[str, object]] = [
                {"inventory": {}},
                {"inventory": {**report(), "node": "other"}},
                {"resources": {**sample, "accelerator_device_percent": 101}},
                {"resources": {**sample, "accelerator_peak_mib": 1}},
            ]
            for bad in invalid_updates:
                self.assertEqual(jobs.update(self.alpha, running.pk, {**update, **bad})[0], 400)
            view = alpha.get("/workshop/progress/?capacity=1").json()
            self.assertEqual((view["capacity"]["queued"], view["capacity"]["running"]), (2, 2))
            self.assertIn("Site GPU", str(view["capacity"]["devices"]))
            self.assertNotIn("Site NPU", str(view))
            self.assertIn("75%", str(view["jobs"]))
            self.assertEqual(self.claim("gamma", "third", report(NPU)).json()["job"], None)
            self.assertEqual(jobs.update(self.beta, running.pk, update)[0], 409)
            ImagingJob.objects.filter(pk=running.pk).update(
                expires=timezone.now() - timedelta(seconds=1)
            )
            retry = self.claim("alpha", "first", report(GPU)).json()["job"]
            self.assertEqual((retry["id"], retry["attempt"]), (first["id"], 2))
            self.assertEqual(jobs.update(self.alpha, running.pk, update)[0], 409)
        ComputeNode.objects.filter(tenant=self.alpha).update(
            last_seen=timezone.now() - timedelta(minutes=3)
        )
        with override("en"):
            self.assertIn("Offline", str(compute.capacity(self.alpha)["devices"]))
        self.assertEqual(
            alpha.post("/workshop/", {"task": "count", "compute_preference": "gpu"}).status_code,
            400,
        )

    def test_inventory_visible_to_a_team_includes_only_its_shared_parent_pool(self):
        with patch.object(storage, "client"):
            self.claim(
                "alpha",
                "first",
                report(
                    {**GPU, "ready": False},
                    {"id": "detected-npu:0", "name": "NPU driver"},
                    OPENVINO,
                ),
            )
            self.claim("beta", "second", report(NPU))
        # A department can share its parent's uploaded-image workers.
        Client.deactivate()
        team, _ = provision_tenant("Imaging", "imaging", self.alice, schema_name="compute_team")
        team.parent_hospital = self.alpha
        team.institution_type = ""
        team.save(update_fields=["parent_hospital", "institution_type"])
        with override("en"):
            view = compute.capacity(team)
        self.assertIn("Shared institution worker", str(view))
        self.assertIn("training runtime unavailable", str(view))
        self.assertIn("Insufficient free memory", str(view))
        self.assertIn("Inference only", str(view))
        self.assertNotIn("Site NPU", str(view))

    def test_idle_accelerated_node_gets_automatic_training_before_a_cpu_only_peer(self):
        with patch.object(storage, "client"):
            self.assertIsNone(self.claim("alpha", "first", report(GPU)).json()["job"])
            job = ImagingJob.objects.create(hospital=self.alpha, state="queued", task="segment")
            cpu_node = {**report(), "node": "lab"}
            self.assertIsNone(self.claim("alpha", "first", cpu_node).json()["job"])
            self.assertEqual(
                self.claim("alpha", "first", report(GPU)).json()["job"]["id"], str(job.pk)
            )
            second = ImagingJob.objects.create(hospital=self.alpha, state="queued", task="segment")
            self.assertEqual(
                self.claim("alpha", "first", cpu_node).json()["job"]["id"], str(second.pk)
            )


class ConcurrentClaimsTests(TransactionTestCase):
    def test_two_simultaneous_workers_reserve_one_gpu_once(self):
        tenant, _, _ = create_public_tenant("localhost", "compute@example.test")
        for _ in range(2):
            ImagingJob.objects.create(
                hospital=tenant, state="queued", task="segment", compute_preference="gpu"
            )
        barrier = Barrier(2)

        def claim():
            try:
                barrier.wait(timeout=15)
                return jobs.claim(tenant, report(GPU))
            finally:
                connections.close_all()

        with patch.object(storage, "client"), ThreadPoolExecutor(2) as pool:
            results = list(pool.map(lambda _: claim(), range(2)))
        self.assertEqual(sum(r is not None for r in results), 1)
        self.assertEqual(ImagingJob.objects.filter(state="queued").count(), 1)
