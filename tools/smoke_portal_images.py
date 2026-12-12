"""Exercise two locally built production images without mounting the source tree."""

import argparse
import subprocess
from contextlib import ExitStack
from pathlib import Path

from tools.fixtures.pdf import two_page_pdf


def start_container(stack, image, *flags):
    container = subprocess.check_output(
        ["docker", "create", "--pull=never", "--network", "none", *flags, image],
        text=True,
        timeout=30,
    ).strip()
    stack.callback(subprocess.run, ["docker", "rm", "-f", container], check=True, timeout=30)
    subprocess.run(["docker", "start", container], check=True, timeout=30)
    return container


def check_images(portal_image, parser_image):
    with ExitStack() as stack:
        volume = subprocess.check_output(
            ["docker", "volume", "create"], text=True, timeout=30
        ).strip()
        stack.callback(subprocess.run, ["docker", "volume", "rm", volume], check=True, timeout=30)
        socket_mount = f"type=volume,source={volume},target=/run/aimer-pdf"
        parser = start_container(
            stack,
            parser_image,
            "--mount",
            socket_mount,
            "--read-only",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,nodev,size=16m,mode=1777",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            # Use the same resource limits as the parser in compose.storage.yaml.
            "--memory=512m",
            "--pids-limit=24",
            "--cpus=1",
        )
        portal = start_container(
            stack,
            portal_image,
            "--mount",
            socket_mount + ",readonly",
            "--env",
            "WORKSPACE_PDF_SOCKET=/run/aimer-pdf/parser.sock",
        )
        try:
            subprocess.run(
                [
                    "docker",
                    "exec",
                    parser,
                    "python",
                    "-c",
                    "import os; from importlib.util import find_spec; "
                    "assert os.geteuid() == os.getegid() == 65532; "
                    "assert not any(find_spec(p) for p in ('django', 'celery', 'boto3', 'psycopg'))",
                ],
                check=True,
                timeout=15,
            )
            script = Path(__file__).with_name("fixtures") / "portal_image_probe.py"
            sample = two_page_pdf("Synthetic second page.")
            subprocess.run(
                ["docker", "exec", "-i", portal, "python", "-", sample.hex()],
                input=script.read_bytes(),
                check=True,
                timeout=120,
            )
        except subprocess.SubprocessError:
            for container in (parser, portal):
                subprocess.run(["docker", "logs", "--tail", "30", container], timeout=15)
            raise


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("portal_image")
    cli.add_argument("parser_image")
    args = cli.parse_args()
    check_images(args.portal_image, args.parser_image)
