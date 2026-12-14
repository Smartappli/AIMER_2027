"""Verify the embedded Windows publisher signature independently of archive provenance."""

import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

CHECK_SIGNATURE = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$signature = Get-AuthenticodeSignature -LiteralPath $env:AIMER_IMAGE_TO_VERIFY
if ($signature.Status -ne 'Valid' -or $signature.SignatureType -ne 'Authenticode' -or
    !$signature.SignerCertificate -or !$signature.TimeStamperCertificate) { exit 20 }
[Console]::Write($signature.SignerCertificate.Subject)
"""


def publisher(executable):
    """Use Windows trust policy, without accepting a trust root from the package."""
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    try:
        result = subprocess.run(
            [shell, "-NoProfile", "-NonInteractive", "-Command", CHECK_SIGNATURE],
            # A PowerShell 7 parent can point Windows PowerShell 5.1 at incompatible modules.
            env=dict(
                os.environ,
                PSMODULEPATH=str(shell.parent / "Modules"),
                AIMER_IMAGE_TO_VERIFY=str(executable.resolve(strict=True)),
            ),
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=90,
            check=True,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        if isinstance(exc, subprocess.CalledProcessError) and exc.returncode == 20:
            raise ValueError("A trusted, timestamped Authenticode signature is required") from exc
        raise ValueError("Windows PowerShell could not verify the Authenticode signature") from exc
    subject = result.stdout.decode("utf-8").strip()
    if not subject:
        raise ValueError("Missing Authenticode publisher")
    return subject


def verify_archive(archive):
    """Read the exact launcher only after the archive's GitHub verification."""
    try:
        with zipfile.ZipFile(archive) as package, tempfile.TemporaryDirectory() as temp:
            files = [
                f
                for f in package.infolist()
                if f.filename.replace("\\", "/").casefold() == "aimer/aimer.exe"
            ]
            if len(files) != 1 or files[0].filename != "aimer/aimer.exe":
                raise ValueError("Expected one Windows installer executable")
            executable = Path(temp) / "aimer.exe"
            with package.open(files[0]) as source, executable.open("xb") as target:
                shutil.copyfileobj(source, target)
            return publisher(executable)
    except zipfile.BadZipFile as exc:
        raise ValueError("Invalid Windows installer archive") from exc
