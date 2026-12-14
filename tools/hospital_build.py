"""Pass explicitly chosen public CA certificates to dependency builds only."""

import hashlib
import json
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives.serialization import Encoding

CA_FILE = "AIMER_BUILD_CA_FILE"
SECRET = "aimer_build_ca"
# Consume the separator once. Only the body can span additional whitespace.
CERTIFICATE = re.compile(
    rb"-----BEGIN CERTIFICATE-----\s[A-Za-z0-9+/=\s]+-----END CERTIFICATE-----"
)


def public_roots(path):
    try:
        if not path.is_absolute() or not path.is_file() or path.stat().st_size > 1024 * 1024:
            raise ValueError
        data = path.read_bytes()
        if not data or CERTIFICATE.sub(b"", data).strip():
            raise ValueError
        certificates = x509.load_pem_x509_certificates(data)
        if not all(
            cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
            for cert in certificates
        ):
            raise ValueError
        return b"".join(cert.public_bytes(Encoding.PEM) for cert in certificates)
    except (OSError, ValueError, x509.ExtensionNotFound, x509.DuplicateExtension) as exc:
        raise ValueError(
            f"{CA_FILE} requires an absolute path to public PEM CA certificates"
        ) from exc


@contextmanager
def build_options(services):
    """Keep the original path and the PEM out of settings, build arguments and images."""
    location = os.environ.get(CA_FILE)
    if location is None:
        yield []
        return
    data = public_roots(Path(location))
    with tempfile.TemporaryDirectory(prefix="aimer-build-ca-") as directory:
        ca = Path(directory) / "roots.pem"
        ca.write_bytes(data)
        # BuildKit does not invalidate a cached step when the secret contents change.
        build = {
            "secrets": [SECRET],
            "args": {"AIMER_BUILD_CA_SHA256": hashlib.sha256(data).hexdigest()},
        }
        model = {
            "services": {name: {"build": build} for name in services},
            "secrets": {SECRET: {"file": ca.as_posix().replace("$", "$$")}},
        }
        override = Path(directory) / "build.json"
        override.write_text(json.dumps(model), encoding="utf-8")
        yield ["-f", str(override)]
