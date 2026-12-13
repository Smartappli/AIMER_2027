"""Compare synthetic right shifts of two public annotations on their native grids.

The four examples in docs/practical-data are byte-for-byte copies, renamed only.
Both datasets use CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).

SkyFinder v1, Nathan Jacobs and Radu Paul Mihail (2016)
https://doi.org/10.5281/zenodo.5884485
    sky.jpg       858.zip / 858/20140611_220257.jpg
    sky-mask.png  skyfinder_masks.zip / skyfinder_masks/858.png
The sky annotation is shared by the frames from fixed camera 858.

NCCD-PF v1.0, Karolina Tomaszkiewicz and Tomasz Owerko (2023)
https://doi.org/10.5281/zenodo.8215100
    NCCD-PF_Dataset.zip / NCCD-PF_Dataset/Dataset_for_semantic_segmentation/
    cracks.jpg       Images/image_1626.jpg
    cracks-mask.png  Masks/mask_1626.png
White pixels identify cracks in this particular photograph.
"""

import json
import shutil
import tempfile
from pathlib import Path

from PIL import Image

from workshop_ml import paired_masks

DATA = Path(__file__).resolve().parents[2] / "docs" / "practical-data"
BASELINE = 4


def _shift(mask, pixels):
    """Paste onto black so the right edge is clipped and the left edge stays empty."""
    shifted = Image.new(mask.mode, mask.size)
    shifted.paste(mask, (pixels, 0))
    return shifted


def _scores(name):
    # Each call to compare gets just one photo. The manifest's grouping key
    # identifies that scene, and the nine offsets are separate comparisons.
    case = {
        "patient": name,
        "image": f"{name}.jpg",
        "mask": f"{name}-mask.png",
        "baseline": "baseline.png",
    }
    comparisons = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        manifest = root / "case.json"
        for key in ("image", "mask"):
            shutil.copyfile(DATA / case[key], root / case[key])
        with Image.open(root / case["mask"]) as mask:
            _shift(mask, BASELINE).save(root / case["baseline"])
            for offset in range(9):
                case["candidate"] = f"candidate-{offset}.png"
                _shift(mask, offset).save(root / case["candidate"])
                manifest.write_text(json.dumps({"cases": [case]}), encoding="utf-8")
                dice = paired_masks.compare(manifest)["dice_on_positive_cases"]
                if dice["cases"] != 1:
                    raise ValueError(f"Expected one nonempty reference mask for {name}.")
                comparisons.append(dice)
    baseline = comparisons[BASELINE]["candidate"]
    if any(dice["baseline"] != baseline for dice in comparisons):
        raise ValueError(f"The four-pixel shift must match every baseline for {name}.")
    return [round(dice["candidate"], 6) for dice in comparisons]


def build():
    """Return one Dice score per rightward offset, indexed by native pixel count."""
    return {name: _scores(name) for name in ("sky", "cracks")}
