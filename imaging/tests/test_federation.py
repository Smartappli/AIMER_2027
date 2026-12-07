import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import torch

from atelier_ml import federation, syft


class FederationTests(unittest.TestCase):
    def test_grpc_and_syft_dispatch_and_tls(self):
        site = MagicMock()
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                federation.launch_site(site)
            with (
                patch.dict(os.environ, {"FEDERATION_TRANSPORT": "syft"}),
                patch.object(syft, "run_site") as start,
                patch.object(syft, "run_server") as server,
            ):
                federation.launch_site(site)
                start.assert_called_once_with(site)
                federation.coordinate()
                server.assert_called_once()
            with (
                patch.dict(os.environ, {"FLOWER_STUDY": "study", "FLOWER_SITES": "1"}),
                self.assertRaises(ValueError),
            ):
                federation.coordinate()
            with tempfile.TemporaryDirectory() as tmp:
                cert = Path(tmp) / "certificate"
                cert.write_bytes(b"fixture")
                with (
                    patch.dict(
                        os.environ,
                        {
                            "FLOWER_ADDRESS": "localhost:8100",
                            "FLOWER_CA": str(cert),
                            "FLOWER_CERT": str(cert),
                            "FLOWER_KEY": str(cert),
                            "FLOWER_STUDY": "test",
                        },
                    ),
                    patch.object(federation.fl.client, "start_client") as start,
                    patch.object(federation.fl.server, "start_server") as server,
                    patch.object(federation, "network", return_value=torch.nn.Conv2d(3, 1, 1)),
                ):
                    federation.launch_site(site)
                    self.assertFalse(start.call_args.kwargs["insecure"])
                    federation.coordinate()
                    params = server.call_args.kwargs
                    self.assertEqual(params["certificates"], (b"fixture",) * 3)
                    self.assertEqual(params["strategy"].on_fit_config_fn(1)["study"], "test")
                    with self.assertRaises(RuntimeError):
                        params["strategy"].aggregate_fit(1, [], [])
                    with patch("flwr.server.strategy.FedAvg.aggregate_fit", return_value="ok"):
                        self.assertEqual(params["strategy"].aggregate_fit(1, [1, 2], []), "ok")
                    site.finished = False
                    with self.assertRaises(RuntimeError):
                        federation.launch_site(site)

    def test_syft_configuration_and_incomplete_studies(self):
        valid = {
            "FLOWER_STUDY": "demo",
            "SYFT_DATASITES": "a@example.org,b@example.org",
            "SYFT_AGGREGATOR": "c@example.org",
        }
        with patch.dict(os.environ, valid):
            self.assertEqual(syft.configuration()[0], "demo")
            for key, val in (
                ("FLOWER_STUDY", "../x"),
                ("SYFT_DATASITES", "a@example.org"),
                ("SYFT_AGGREGATOR", "a@example.org"),
                ("SYFT_FLWR_ENCRYPTION_ENABLED", "false"),
            ):
                with patch.dict(os.environ, {key: val}), self.assertRaises(ValueError):
                    syft.configuration()
            grid = MagicMock()
            with self.assertRaises(ValueError):
                syft.run_rounds(grid, "demo", 2, 1, None)
            grid.send_and_receive.return_value = []
            with self.assertRaises(RuntimeError):
                syft.exchange(grid, [1, 2], "train", syft.ArrayRecord(), {"round": 1})
            with (
                patch("syft_flwr.client.create_client") as client,
                patch("syft_flwr.fl_orchestrator.syftbox_flwr_client"),
                patch("syft_flwr.fl_orchestrator.syftbox_flwr_server"),
            ):
                site = MagicMock(study="demo", finished=False)
                client.return_value.email = "foreign@example.org"
                with self.assertRaises(ValueError):
                    syft.run_site(site)
                with self.assertRaises(ValueError):
                    syft.run_server()
                client.return_value.email = "a@example.org"
                with self.assertRaises(RuntimeError):
                    syft.run_site(site)
                client.return_value.email = "c@example.org"
                with self.assertRaises(RuntimeError):
                    syft.run_server()
