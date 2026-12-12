"""Content-addressed downloads of the version-controlled public study cards."""

import hashlib
import json
from functools import lru_cache

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse
from django.utils.http import content_disposition_header
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from imaging.workshop_ml.study_cards import approved_cards


def export_bytes(card):
    document = {"schema_version": 1, "language": "en", "card": card}
    return (json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


@lru_cache(maxsize=1)
def downloads():
    files = {}
    for (library, model, publication, study), card in approved_cards().items():
        payload = export_bytes(card)
        name = f"{library}-{model}-{study}-{publication}{card['version']}.json"
        files[hashlib.sha256(payload).hexdigest()] = (name, payload)
    return files


def reviewed_digest(card):
    """Offer the local edition only when the displayed reviewed content matches it."""
    if not isinstance(card, dict) or not card.get("reviewed"):
        return ""
    fields = card.get("fields")
    if not isinstance(fields, dict) or not isinstance(metrics := fields.get("metrics"), dict):
        return ""
    if "cells" in metrics:
        cells = metrics["cells"]
        if not isinstance(cells, list) or not all(isinstance(cell, dict) for cell in cells):
            return ""
        # Docling checks are attached after review and vary across installations.
        original = [
            {k: v for k, v in cell.items() if k not in {"extraction_status", "extractor"}}
            for cell in cells
        ]
        card = card | {"fields": fields | {"metrics": metrics | {"cells": original}}}
    digest = hashlib.sha256(export_bytes(card)).hexdigest()
    return digest if digest in downloads() else ""


@login_required
@never_cache
@require_GET
def download(request, digest):
    if not request.tenant.user_set.filter(pk=request.user.pk).exists():
        raise PermissionDenied
    entry = downloads().get(digest)
    if entry is None:
        raise Http404
    filename, payload = entry
    response = HttpResponse(payload, content_type="application/json")
    response["Content-Disposition"] = content_disposition_header(True, filename)
    return response
