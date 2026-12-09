import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import grpc
import torch

from workshop_ml import federation


class FederationTests(unittest.TestCase):
    def test_encrypted_study_keeps_training_loss_at_the_hospital(self):
        tracking = MagicMock()
        model = torch.nn.Conv2d(3, 1, 1)
        data = [(torch.ones(3, 8, 8), torch.zeros(1, 8, 8))]
        with patch.dict(os.environ, {"FHE_ROSTER": ""}):
            client = federation.Site(model, data, "study", 1, MagicMock(), tracking)
        client.secure = MagicMock()
        result = client.evaluate([], {"round": 1, "rounds": 1})
        self.assertEqual(result, (0.0, 0, {}))
        name, loss, step = tracking.metric.call_args.args
        self.assertEqual((name, step), ("federated_local_bce", 1))
        self.assertGreater(loss, 0)
        strategy = federation.StudyAverage(MagicMock(), encrypted=True)
        self.assertEqual(strategy.aggregate_evaluate(1, [], []), (None, {}))

    def test_grpc_tls_and_incomplete_studies(self):
        site = MagicMock()
        flower_home = self.enterContext(tempfile.TemporaryDirectory())
        with patch.dict(os.environ, {"FLWR_HOME": flower_home}, clear=True):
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
                    patch.object(grpc, "ssl_channel_credentials") as credentials,
                    patch.object(grpc, "secure_channel") as channel,
                    patch.object(grpc, "channel_ready_future") as ready,
                    patch.object(federation.fl.client, "start_client") as start,
                    patch.object(federation.fl.server, "start_server") as server,
                    patch.object(federation, "network", return_value=torch.nn.Conv2d(3, 1, 1)),
                    patch("workshop_ml.secure_round.SecureCoordinator") as review,
                ):
                    with self.assertRaisesRegex(ValueError, "FHE_ROSTER"):
                        federation.launch_site(site)
                    with self.assertRaisesRegex(ValueError, "FHE_ROSTER"):
                        federation.coordinate()
                    os.environ["FHE_ROSTER"] = "enrolled"
                    os.environ["FLOWER_DEMO_INSECURE"] = "1"
                    federation.launch_site(site)
                    credentials.assert_called_once_with(b"fixture")
                    channel.assert_called_once_with("localhost:8100", credentials.return_value)
                    ready.return_value.result.assert_called_once_with(timeout=120)
                    self.assertEqual(start.call_args.kwargs["root_certificates"], b"fixture")
                    self.assertFalse(start.call_args.kwargs["insecure"])
                    federation.coordinate()
                    params = server.call_args.kwargs
                    self.assertEqual(params["certificates"], (b"fixture",) * 3)
                    self.assertEqual(params["strategy"].min_available_clients, 3)
                    self.assertEqual(params["strategy"].on_fit_config_fn(1)["study"], "test")
                    with self.assertRaises(RuntimeError):
                        params["strategy"].aggregate_fit(1, [1, 2], [])
                    review.return_value.combine.return_value = "ok"
                    self.assertEqual(params["strategy"].aggregate_fit(1, [1, 2, 3], []), "ok")
                    site.finished = False
                    with self.assertRaises(RuntimeError):
                        federation.launch_site(site)
                    start.reset_mock()
                    ready.return_value.result.side_effect = grpc.FutureTimeoutError()
                    with self.assertRaisesRegex(TimeoutError, "coordinator"):
                        federation.launch_site(site)
                    start.assert_not_called()
