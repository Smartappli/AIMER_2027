import io
import unittest
from unittest.mock import patch

import psutil

from workshop_ml.resources import ProcessResources


class ResourceTests(unittest.TestCase):
    def test_measurements_are_local_to_each_attempt(self):
        body = b"r" * (1024 * 1024 + 19)
        with ProcessResources(track_transfers=True) as first, ProcessResources() as benchmark:
            first.receive(31)
            self.assertEqual(b"".join(first.sending(io.BytesIO(body))), body)
            sample = first.snapshot()
            self.assertEqual(
                (sample["network_received_bytes"], sample["network_sent_bytes"]), (31, len(body))
            )
            self.assertGreaterEqual(sample["peak_rss_mib"], sample["rss_mib"])
            self.assertGreaterEqual(sample["disk_total_gib"], sample["disk_used_gib"])
            self.assertGreater(sample["disk_free_gib"], 0)
            self.assertGreaterEqual(first.snapshot()["wall_seconds"], sample["wall_seconds"])
            self.assertNotIn("network_sent_bytes", benchmark.snapshot())
        self.assertFalse(first.thread.is_alive())
        with ProcessResources(track_transfers=True) as next_attempt:
            self.assertEqual(next_attempt.snapshot()["network_received_bytes"], 0)

    def test_unavailable_os_counters_leave_timing_available(self):
        resources = ProcessResources()
        with (
            patch.object(
                resources.process, "io_counters", side_effect=psutil.AccessDenied(), create=True
            ),
            patch.object(resources.process, "memory_info", side_effect=psutil.AccessDenied()),
            patch("workshop_ml.resources.shutil.disk_usage", side_effect=OSError),
            resources,
        ):
            self.assertEqual(
                set(resources.snapshot()), {"wall_seconds", "cpu_seconds", "cpu_percent"}
            )
        with (
            patch.object(resources.stop, "wait", side_effect=[False, True]),
            patch.object(resources, "snapshot") as sample,
        ):
            resources.sample()
            sample.assert_called_once_with()
