import io
import json
import os
import sys
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import torch

from workshop_ml import secure_protocol, secure_round


class SecureRoundPlanTests(unittest.TestCase):
    def test_operator_command_profiles_the_supported_federated_model(self):
        output = io.StringIO()
        with patch.object(sys, "argv", ["secure_round", "plan"]), redirect_stdout(output):
            secure_round.main()
        plan = json.loads(output.getvalue())
        self.assertEqual(plan["model_profile"], "unet-resnet18")
        self.assertEqual(plan["tensor_count"], 92)
        self.assertEqual(plan["profile"]["packing"]["coordinates"], 14_328_209)

    def test_plan_uses_configured_helper_and_only_parameter_shapes(self):
        def network():
            net = torch.nn.Linear(2, 1)
            self.assertTrue(net.weight.is_meta)
            net.register_buffer("local_stats", torch.empty(7))
            return net

        with (
            patch.object(secure_round, "network", side_effect=network),
            patch.dict(os.environ, {"AIMER_FHE_BIN": "study-helper", "FHE_ROSTER": "unused"}),
            patch.object(secure_protocol.subprocess, "check_output") as run,
        ):
            run.return_value = b'{"packing":{"coordinates":3},"other_public_field":7}'
            plan = secure_round.model_plan()
            run.assert_called_once_with(["study-helper", "profile", "3"])
            self.assertEqual(plan["tensor_count"], 2)
            self.assertEqual(plan["profile"]["other_public_field"], 7)
            run.return_value = b'{"packing":{"coordinates":4}}'
            with self.assertRaisesRegex(ValueError, "coordinate count"):
                secure_round.model_plan()
