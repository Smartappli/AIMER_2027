import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from workshop_ml import hardware, worker
from workshop_ml.resources import ProcessResources


def backend(name, free):
    runtime = MagicMock()
    runtime.is_available.return_value = True
    runtime.device_count.return_value = 1
    runtime.get_device_name.return_value = name
    runtime.mem_get_info.return_value = (free * 2**20, 8192 * 2**20)
    return runtime


class HardwareTests(unittest.TestCase):
    def test_driver_visibility_training_backends_and_process_limit(self):
        torch = MagicMock()
        torch.cuda = backend("NVIDIA GPU", 1024)
        torch.xpu = backend("Intel Arc", 128)
        torch.backends.mps.is_available.return_value = True
        torch.backends.mps.get_name.return_value = "Apple GPU"
        npu = backend("Ascend NPU", 2048)
        observed = [
            ("openvino", "Intel AI Boost"),
            ("detected-npu", "Intel AI Boost"),
            ("detected-gpu", "Intel Arc"),
            ("detected-gpu", "Intel Arc"),
            ("detected-gpu", "Qualcomm Adreno"),
            ("detected-npu", ""),
            ("detected-npu", None),
        ]
        with (
            patch.object(hardware, "torch", torch),
            patch.object(hardware, "npu_backend", return_value=npu),
            patch.object(hardware, "other_devices", return_value=observed),
            patch.dict(
                os.environ,
                {"WORKER_MIN_FREE_MIB": "512", "WORKER_NODE_ID": "scanner", "WORKER_MAX_JOBS": "3"},
            ),
            patch.object(os, "process_cpu_count", return_value=10),
        ):
            report = hardware.inventory()
            devices = {d["id"]: d for d in report["devices"]}
            self.assertEqual(report["node"], "scanner")
            self.assertEqual(
                set(devices),
                {
                    "cpu",
                    "cuda:0",
                    "xpu:0",
                    "npu:0",
                    "mps",
                    "openvino:0",
                    "detected-gpu:1",
                    "detected-gpu:2",
                },
            )
            self.assertTrue(devices["cuda:0"]["ready"])
            self.assertFalse(devices["xpu:0"]["ready"])
            self.assertEqual(hardware.slot_count(report), 3)
            self.assertEqual(
                hardware.slot_count({"devices": [devices["cpu"], devices["openvino:0"]]}), 1
            )

    def test_discovery_works_without_vendor_extensions_and_with_windows_drivers(self):
        hardware.other_devices.cache_clear()
        self.addCleanup(hardware.other_devices.cache_clear)
        api = MagicMock()
        api.available_devices = ["CPU", "NPU.0"]
        api.get_property.return_value = "Intel NPU"
        openvino = types.SimpleNamespace(Core=lambda: api)
        with (
            patch.dict(sys.modules, {"openvino": openvino}),
            patch.object(sys, "platform", "win32"),
            patch.object(hardware.subprocess, "run") as query,
        ):
            query.return_value.stdout = b'{"PNPClass":"Display","Name":"Local graphics"}'
            self.assertEqual(
                hardware.other_devices(),
                [("openvino", "Intel NPU"), ("detected-gpu", "Local graphics")],
            )
            hardware.other_devices.cache_clear()
            query.side_effect = OSError
            self.assertEqual(hardware.other_devices(), [("openvino", "Intel NPU")])
        hardware.npu_backend.cache_clear()
        self.addCleanup(hardware.npu_backend.cache_clear)
        with (
            patch.object(hardware, "torch", types.SimpleNamespace()),
            patch.object(hardware.importlib, "import_module", side_effect=ImportError),
        ):
            self.assertIsNone(hardware.npu_backend())

    def test_linux_reports_only_accessible_device_nodes(self):
        hardware.other_devices.cache_clear()
        self.addCleanup(hardware.other_devices.cache_clear)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            accel = root / "accel0"
            (accel / "device").mkdir(parents=True)
            (accel / "device/vendor").write_text("0x8086")
            with (
                patch.dict(sys.modules, {"openvino": None}),
                patch.object(sys, "platform", "linux"),
                patch.object(Path, "glob", side_effect=[[accel], [root / "renderD128"]]),
                patch.object(os, "access", side_effect=[True, False]),
            ):
                self.assertEqual(hardware.other_devices(), [("detected-npu", "Intel NPU accel0")])

    def test_missing_telemetry_and_attempt_peak(self):
        npu = backend("Ascend", 500)
        npu.memory_allocated.return_value = 3 * 2**20
        npu.max_memory_allocated.return_value = 8 * 2**20
        npu.utilization.return_value = 35
        with patch.object(hardware, "npu_backend", return_value=npu):
            with ProcessResources(device="npu:0") as resources:
                first = resources.snapshot()
                npu.memory_allocated.return_value = 2 * 2**20
                npu.max_memory_allocated.side_effect = RuntimeError
                npu.utilization.side_effect = ImportError
                last = resources.snapshot()
            self.assertEqual(first["accelerator_device_percent"], 35)
            self.assertEqual(last["accelerator_allocated_mib"], 2)
            self.assertEqual(last["accelerator_peak_mib"], 8)
            self.assertNotIn("accelerator_device_percent", last)
            npu.reset_peak_memory_stats.assert_called_once_with(0)
        with patch.object(hardware, "torch") as torch:
            torch.mps.current_allocated_memory.return_value = 2**20
            hardware.reset_peak("mps")
            self.assertEqual(hardware.accelerator_sample("mps"), {"accelerator_allocated_mib": 1})
            torch.cuda.utilization.return_value = 101
            torch.cuda.memory_allocated.side_effect = RuntimeError
            self.assertEqual(hardware.accelerator_sample("cuda:1"), {})
        self.assertEqual(hardware.accelerator_sample("cpu"), {})

    def test_supervisor_creates_isolated_processes_and_propagates_child_failure(self):
        with (
            patch.object(hardware, "inventory", return_value={}),
            patch.object(hardware, "slot_count", return_value=2),
            patch.object(worker, "ProcessPoolExecutor") as executor,
            patch.object(worker, "wait") as wait,
        ):
            future = MagicMock()
            future.result.side_effect = RuntimeError("child exited")
            wait.return_value = ({future}, set())
            with self.assertRaisesRegex(RuntimeError, "child exited"):
                worker.main()
            self.assertEqual(executor.return_value.submit.call_count, 2)
            executor.return_value.terminate_workers.assert_called_once()
