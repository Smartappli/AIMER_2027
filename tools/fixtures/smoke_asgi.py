"""Synthetic keys for the disposable end-to-end test process only."""

import os
from pathlib import Path

from tools.fixtures.medical_kms import FixtureKMS
from website import record_keys

if os.environ.get("DJANGO_SETTINGS_MODULE") == "AIMER2027.gateway_settings":
    from AIMER2027.gateway import application as application
else:
    from AIMER2027.asgi import application as application

record_keys.kms_client = lambda region: FixtureKMS(Path(os.environ["MEDICAL_KEYRING"]).parent)
