"""Subprocess entry point for the encrypted local two-hospital transport test."""

import hashlib
import json
import os
from pathlib import Path

import torch

from atelier_ml import syft
from atelier_ml.federation import Site, dataset_at_site


def model():
    torch.manual_seed(42)
    return torch.nn.Conv2d(3, 1, 1)


def main():
    torch.set_num_threads(1)
    if os.environ["SITE_ROLE"] == "central":
        syft.network = model
        syft.run_server()
    else:
        study = os.environ["FLOWER_STUDY"]
        data = dataset_at_site(os.environ["FEDERATION_DATA_DIR"], study)
        updates = []
        site = Site(model(), data, study, 1, lambda done, total: updates.append([done, total]))
        syft.run_site(site)
        digest = hashlib.sha256(b"".join(v.tobytes() for v in site.get_parameters({}))).hexdigest()
        Path(os.environ["SITE_OUTPUT"]).write_text(
            json.dumps({"digest": digest, "updates": updates})
        )


if __name__ == "__main__":
    main()
