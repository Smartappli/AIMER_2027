"""Run inside the packaged portal against its running server and the shared parser socket."""

import hashlib
import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

import django
from django.conf import settings
from django.core.management import call_command
from django.template.loader import render_to_string
from django.test import override_settings
from django.utils.translation import override


def fetch_profile():
    url = "http://127.0.0.1:8000/static/website/input-profile-example.json"
    deadline = time.monotonic() + 30
    while True:
        try:
            with urlopen(url, timeout=3) as reply:
                return reply.read()
        except HTTPError:
            raise
        except URLError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.25)


def main(pdf):
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "AIMER2027.settings")
    django.setup()
    from imaging.workshop_ml.profile_summary import decode
    from website.study_exports import downloads
    from website.workspace_search import SourceUnavailable, pdf_passages

    call_command("check")
    assert os.geteuid() == os.getegid() == 65532
    assert decode(fetch_profile())["version"] == 2
    expected = {
        (model, study)
        for model in ("unet", "unetplusplus")
        for study in ("colondb", "asu-mayo-polyps")
    }
    found = set()
    with override("fr"):
        for digest, (_, payload) in downloads().items():
            card = json.loads(payload)["card"]
            pair = (card["model"], card["id"])
            if pair in expected:
                assert hashlib.sha256(payload).hexdigest() == digest
                html = render_to_string(
                    "website/study_evidence.html", {"card": card, "allow_export": True}
                )
                assert digest in html and "Population étudiée" in html
                found.add(pair)
    assert found == expected, expected - found

    assert settings.WORKSPACE_PDF_SOCKET == "/run/aimer-pdf/parser.sock"
    expected_pages = [(1, "Reference introduction."), (2, "Synthetic second page.")]
    deadline = time.monotonic() + 15
    while True:
        try:
            pages = pdf_passages(pdf)
            break
        except SourceUnavailable as failure:
            if not isinstance(failure.__cause__, (FileNotFoundError, ConnectionRefusedError)):
                raise
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.25)
    assert pages == expected_pages
    with override_settings(WORKSPACE_PDF_SOCKET=""):
        assert pdf_passages(pdf) == expected_pages
    print(
        "Portal HTTP static profile, four French study cards and two-page socket and native extraction passed."
    )


if __name__ == "__main__":
    main(bytes.fromhex(sys.argv[1]))
