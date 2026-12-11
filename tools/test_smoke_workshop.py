import subprocess
import unittest
from unittest.mock import Mock, call, patch

from tools import smoke_workshop


class DockerServiceTests(unittest.TestCase):
    def test_only_image_pulls_are_retried(self):
        image = "test-registry/orthanc@sha256:" + "1" * 64
        inspect = ["docker", "image", "inspect", image]
        pull = ["docker", "pull", image]
        for inspect_status, pull_statuses, expected_delays in (
            (0, [], []),
            (1, [1, 1, 0], [2, 4]),
            (1, [1, 1, 1, 1], [2, 4, 8]),
        ):
            commands = [subprocess.CompletedProcess(inspect, inspect_status)]
            commands.extend(subprocess.CompletedProcess(pull, status) for status in pull_statuses)
            stack = Mock()
            with (
                self.subTest(inspect_status=inspect_status, pull_statuses=pull_statuses),
                patch.object(subprocess, "run", side_effect=commands) as run,
                patch.object(
                    subprocess, "check_output", side_effect=["cid\n", "127.0.0.1:123\n"]
                ) as output,
                patch.object(smoke_workshop.time, "sleep") as sleep,
            ):
                if pull_statuses and pull_statuses[-1]:
                    with self.assertRaises(subprocess.CalledProcessError) as error:
                        smoke_workshop.docker_service(stack, image, 8042, [], {})
                    self.assertEqual(error.exception.cmd, pull)
                    output.assert_not_called()
                    stack.callback.assert_not_called()
                else:
                    self.assertEqual(
                        smoke_workshop.docker_service(stack, image, 8042, [], {}), ("cid", "123")
                    )
                    self.assertEqual(
                        [c.args[0][:2] for c in output.call_args_list],
                        [["docker", "run"], ["docker", "port"]],
                    )
                    self.assertIn("--pull=never", output.call_args_list[0].args[0])
                    self.assertEqual(output.call_args_list[0].args[0][-1], image)
                    stack.callback.assert_called_once()
                self.assertEqual(
                    [c.args[0] for c in run.call_args_list], [inspect, *[pull] * len(pull_statuses)]
                )
                self.assertEqual(sleep.call_args_list, [call(delay) for delay in expected_delays])
