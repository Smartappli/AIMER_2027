import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import torch

from atelier_ml import federation


class FederationTests(unittest.TestCase):
    def test_grpc_tls_and_incomplete_studies(self):
        site = MagicMock()
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                federation.launch_site(site)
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
