"""Time one genuine lease expiration using the workshop's PostgreSQL integration fixtures."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from time import perf_counter, sleep
from unittest.mock import patch

from django.db import connection, connections
from django.test import TransactionTestCase
from django.utils import timezone
from tenant_users.tenants.utils import create_public_tenant

from website import jobs, storage, test_imaging
from website.models import ImagingJob


class LeaseRecovery(test_imaging.WorkshopTests):
    def test_expired_worker(self):
        destination = Path(os.environ["LEASE_REPORT"])
        self.assertEqual(self.upload().status_code, 302)
        messages = []

        def worker(action=None, job=None, expected=200, **values):
            response = self.call(action, job, **values)
            self.assertEqual(response.status_code, expected)
            messages.append(
                {
                    "action": action or "claim",
                    "worker_to_portal_body_bytes": len(response.wsgi_request.body),
                    "portal_to_worker_body_bytes": len(response.content),
                    "status": expected,
                }
            )
            return response.json()

        start = perf_counter()
        first = worker()["job"]
        self.assertIsNone(worker()["job"])
        expires = ImagingJob.objects.get(pk=first["id"]).expires
        sleep(max(0, (expires - timezone.now()).total_seconds()))
        expired = perf_counter()
        second = worker()["job"]
        resumed = perf_counter()
        self.assertEqual(first["id"], second["id"])
        self.assertNotEqual(first["lease"], second["lease"])
        worker("done", first, expected=409)
        worker("progress", second, completed=1, total=1)
        worker("output", second)
        worker("done", second)
        job = ImagingJob.objects.get(pk=first["id"])
        self.assertEqual((job.state, job.attempt), ("done", 2))
        with connection.cursor() as cursor:
            cursor.execute("SELECT version(), ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()")
            database, database_tls = cursor.fetchone()
        report = {
            "database": database,
            "database_session_tls": database_tls,
            "jobs_completed": 1,
            "attempts": job.attempt,
            "refused_late_updates": 1,
            "seconds_from_first_claim_to_reassignment": resumed - start,
            "seconds_for_claim_after_wait": resumed - expired,
            "messages": messages,
        }
        destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


class ConcurrentQueue(TransactionTestCase):
    def test_fixed_work(self):
        destination = Path(os.environ["QUEUE_REPORT"])
        tenant, _, _ = create_public_tenant("localhost", "queue@example.test")
        batches = []
        for workers in (1, 4, 8):
            batch = {
                str(ImagingJob.objects.create(hospital=tenant, state="queued", task="count").pk)
                for _ in range(8)
            }
            barrier = Barrier(workers)

            def execute(worker_index):
                completed = []
                report = {
                    "node": f"worker-{worker_index}",
                    "devices": [{"id": "cpu", "name": "CPU"}],
                }
                try:
                    barrier.wait(timeout=30)
                    while job := jobs.claim(tenant, report):
                        pk, lease = job["id"], job["lease"]
                        progress, _ = jobs.update(
                            tenant,
                            pk,
                            {"action": "progress", "lease": lease, "completed": 1, "total": 1},
                        )
                        done, _ = jobs.update(tenant, pk, {"action": "done", "lease": lease})
                        self.assertEqual((progress, done), (200, 200))
                        completed.append(pk)
                    return completed
                finally:
                    connections.close_all()

            start = perf_counter()
            with patch.object(jobs, "client"), patch.object(storage, "client"):
                with ThreadPoolExecutor(workers) as pool:
                    allocations = list(pool.map(execute, range(workers)))
            elapsed = perf_counter() - start
            completed = [pk for worker in allocations for pk in worker]
            self.assertCountEqual(completed, batch)
            self.assertEqual(
                ImagingJob.objects.filter(pk__in=batch, state="done", attempt=1).count(), 8
            )
            batches.append(
                {
                    "workers": workers,
                    "jobs_completed": len(completed),
                    "seconds": elapsed,
                    "jobs_per_worker": [len(worker) for worker in allocations],
                }
            )
        destination.write_text(json.dumps(batches, indent=2) + "\n", encoding="utf-8")
