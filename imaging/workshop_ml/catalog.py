"""Build a versioned, offline-retrievable index of upstream models and publications."""

import inspect
import json
import re
from pathlib import Path

import segmentation_models_pytorch as smp
import timm

EVIDENCE = Path(__file__).resolve().parents[1] / "evidence"
ARXIV = re.compile(r"(?:arxiv\s*:\s*|arxiv\.org/(?:abs|pdf)/)(\d{4}\.\d{4,5})", re.I)
DECODERS = {
    "unet": "1505.04597",
    "unetplusplus": "1807.10165",
    "linknet": "1707.03718",
    "fpn": "1612.03144",
    "pspnet": "1612.01105",
    "deeplabv3": "1706.05587",
    "deeplabv3plus": "1802.02611",
    "pan": "1805.10180",
    "upernet": "1807.10221",
    "segformer": "2105.15203",
    "dpt": "2103.13413",
}
MANET = "https://ieeexplore.ieee.org/document/9201310"
YOLO = "https://docs.ultralytics.com/tasks/detect/"
VERIFIED_DOIS = {
    "https://doi.org/10.1109/ICCV51701.2025.01852": "An Efficient Hybrid Vision Transformer for TinyML Applications",
}
ENCODER_FAMILIES = {
    "efficientnet": "1905.11946",
    "tf_efficientnet": "1905.11946",
    "inception": "1602.07261",
    "mit_b": "2105.15203",
    "mobilenet_v2": "1801.04381",
    "resnext": "1611.05431",
    "se_res": "1709.01507",
    "skres": "1903.06586",
    "xception": "1610.02357",
}


def inventory():
    cards = json.loads((EVIDENCE / "timm-cards.json").read_text())
    docs = json.loads((EVIDENCE / "timm-docs.json").read_text(encoding="utf-8"))
    if docs["version"] != timm.__version__:
        raise ValueError(
            f"Bibliography {docs['version']} does not match timm {timm.__version__}. Run python tools/refresh_literature.py --catalog-only from imaging/."
        )
    families = {
        model: (family, entry["papers"])
        for family, entry in docs["families"].items()
        for model in entry["models"]
    }
    refs_by_arch = {}
    modules = {}
    for model in sorted(set(timm.list_models()) | set(timm.list_models(include_tags=True))):
        arch = model.split(".")[0]
        entry = timm.model_entrypoint(arch)
        module = inspect.getmodule(entry)
        path = module.__name__.replace(".", "/")
        source = f"https://github.com/huggingface/pytorch-image-models/blob/v{timm.__version__}/{path}.py"
        if path not in modules:
            modules[path] = sorted(set(ARXIV.findall(inspect.getdoc(module) or "")))
        cfg = timm.get_pretrained_cfg(model, allow_unregistered=True)
        card = model if model in cards else getattr(cfg, "hf_hub_id", "") or ""
        card = card.removeprefix("timm/")
        refs = {
            pid: ("model-card", f"https://huggingface.co/timm/{card}")
            for pid in cards.get(card, [])
        }
        for pid in ARXIV.findall(
            str(getattr(cfg, "paper_ids", "")) + " " + (inspect.getdoc(entry) or "")
        ):
            refs[pid] = ("model", source)
        if not refs:
            refs = {pid: ("module-bibliography", source) for pid in modules[path]}
        if not refs and arch.startswith("csatv2"):
            # The upstream implementation lists the architecture paper as TBD.
            refs["2002.12416"] = ("related-method", "https://arxiv.org/abs/2002.12416")
        if arch in families:
            family, papers = families[arch]
            doc_url = f"https://github.com/huggingface/pytorch-image-models/blob/v{timm.__version__}/hfdocs/source/models/{family}.mdx#papers"
            for pid in papers:
                refs.setdefault(pid, ("documentation-family", doc_url))
        if model == arch:
            refs_by_arch[arch] = refs
        yield "timm", model, "classification", source, refs
    for name in sorted(smp.encoders.get_encoder_names()):
        refs = refs_by_arch.get(name, {})
        if not refs:
            family = name.removeprefix("timm-")
            refs = {
                pid: ("family", "https://smp.readthedocs.io/en/latest/encoders.html")
                for prefix, pid in ENCODER_FAMILIES.items()
                if family.startswith(prefix)
            }
        if not refs:
            encoder = smp.encoders.encoders[name]["encoder"]
            doc = inspect.getdoc(inspect.getmodule(encoder)) or ""
            refs = {
                pid: (
                    "module-bibliography",
                    "https://github.com/qubvel-org/segmentation_models.pytorch",
                )
                for pid in ARXIV.findall(doc)
            }
        yield (
            "smp-encoder",
            name,
            "encoder",
            "https://smp.readthedocs.io/en/latest/encoders.html",
            refs,
        )
    for name in sorted(smp.MODEL_ARCHITECTURES_MAPPING):
        source = "https://smp.readthedocs.io/en/latest/models.html#" + name
        refs = {DECODERS[name]: ("architecture", source)} if name in DECODERS else {}
        if name == "manet":
            refs[MANET] = ("architecture", source)
            refs["2206.01653"] = ("validation-method", "https://arxiv.org/abs/2206.01653")
        refs["pmid:35840566"] = ("validation-method", "https://pubmed.ncbi.nlm.nih.gov/35840566/")
        yield "smp", name, "segmentation", source, refs
    yield (
        "ultralytics",
        "YOLO",
        "count",
        YOLO,
        {"1506.02640": ("family", YOLO), YOLO: ("documentation", YOLO)},
    )


def build():
    from .evidence import read_cards
    from .retrieval import publish

    titles = json.loads((EVIDENCE / "papers.json").read_text(encoding="utf-8"))
    articles = json.loads((EVIDENCE / "articles.json").read_text(encoding="utf-8"))["articles"]
    papers = {pid: {"title": title, "url": publication_url(pid)} for pid, title in titles.items()}
    for pid, record in articles.items():
        papers[pid] = {**record, "url": publication_url(pid)}
    models = [
        (lib, model, goal, source, dict(links)) for lib, model, goal, source, links in inventory()
    ]
    cards = read_cards(papers, models)
    return publish(papers, models, cards)


def publication_url(pid):
    if pid.startswith("pmid:"):
        return "https://pubmed.ncbi.nlm.nih.gov/" + pid.removeprefix("pmid:") + "/"
    return pid if pid.startswith("https://") else "https://arxiv.org/abs/" + pid


if __name__ == "__main__":
    print(build())
