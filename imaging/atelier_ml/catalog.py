"""Build a versioned, offline-retrievable index of upstream models and publications."""

import inspect
import json
import re
import sqlite3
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
        raise ValueError("Refresh the bibliography for the installed timm version")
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


def build(destination):
    titles = json.loads((EVIDENCE / "papers.json").read_text(encoding="utf-8"))
    articles = json.loads((EVIDENCE / "articles.json").read_text(encoding="utf-8"))["articles"]
    titles.update({pid: item["title"] for pid, item in articles.items()})
    db = sqlite3.connect(destination)
    with db:
        db.execute("DROP TABLE IF EXISTS documents")
        db.execute("DROP TABLE IF EXISTS articles")
        db.execute("DROP TABLE IF EXISTS model_articles")
        db.execute("CREATE VIRTUAL TABLE articles USING fts5(pid UNINDEXED, title, abstract)")
        db.execute(
            "CREATE TABLE model_articles (document_id INTEGER, pid TEXT, PRIMARY KEY (document_id,pid))"
        )
        db.execute("CREATE INDEX article_models ON model_articles(pid)")
        db.executemany(
            "INSERT INTO articles VALUES (?,?,?)",
            ((pid, item["title"], item["abstract"]) for pid, item in articles.items()),
        )
        db.execute(
            "CREATE VIRTUAL TABLE documents USING fts5(library,model,goal,titles,source UNINDEXED,refs UNINDEXED)"
        )
        for lib, model, goal, source, links in inventory():
            references = []
            for pid, (relation, provenance) in links.items():
                if pid not in titles:
                    continue
                references.append(
                    {
                        "title": titles[pid],
                        "id": pid,
                        "url": publication_url(pid),
                        "relation": relation,
                        "source": provenance,
                    }
                )
            row = db.execute(
                "INSERT INTO documents VALUES(?,?,?,?,?,?)",
                (
                    lib,
                    model,
                    goal,
                    " ".join(r["title"] for r in references),
                    source,
                    json.dumps(references),
                ),
            )
            db.executemany(
                "INSERT INTO model_articles VALUES (?,?)",
                ((row.lastrowid, r["id"]) for r in references if r["id"] in articles),
            )
    db.close()


def retrieve(db, goal, query="", limit=8):
    terms = re.findall(r"[\w]+", query, flags=re.UNICODE)[:12]
    if query and not terms:
        return []
    if terms:
        search = " AND ".join('"' + term + '"*' for term in terms)
        rows = list(
            db.execute(
                "SELECT library,model,source,refs FROM documents WHERE documents MATCH ? "
                "AND (goal=? OR ?='all') ORDER BY (model=? COLLATE NOCASE) DESC,rank,model LIMIT ?",
                (search, goal, goal, query, limit),
            )
        )
        if len(rows) < limit:
            papers = db.execute(
                "SELECT d.library,d.model,d.source,d.refs FROM documents d JOIN "
                "(SELECT m.document_id,MIN(a.rank) AS score FROM articles a "
                "JOIN model_articles m ON m.pid=a.pid WHERE articles MATCH ? GROUP BY m.document_id) hits "
                "ON hits.document_id=d.rowid WHERE (d.goal=? OR ?='all') ORDER BY hits.score,d.model LIMIT ?",
                (search, goal, goal, limit * 2),
            )
            known = {(r[0], r[1]) for r in rows}
            rows.extend(r for r in papers if (r[0], r[1]) not in known)
            rows = rows[:limit]
    else:
        defaults = {
            "segmentation": ("unet", "unetplusplus", "fpn"),
            "classification": ("resnet18", "efficientnet_b0", "convnext_tiny"),
            "count": ("YOLO", "", ""),
        }
        wanted = defaults.get(goal, ("", "", ""))
        rows = db.execute(
            "SELECT library,model,source,refs FROM documents WHERE goal=? "
            "AND model IN (?,?,?) ORDER BY (model=?) DESC,model LIMIT ?",
            (goal, *wanted, wanted[0], limit),
        )
    results = []
    for lib, name, source, refs in rows:
        references = json.loads(refs)
        ids = [r["id"] for r in references]
        abstracts = dict(
            db.execute(
                "SELECT pid,abstract FROM articles WHERE pid IN (SELECT value FROM json_each(?))",
                (json.dumps(ids),),
            )
        )
        for ref in references:
            if ref["id"] in abstracts:
                ref["abstract"] = abstracts[ref["id"]]
        results.append({"library": lib, "model": name, "source": source, "references": references})
    return results


def publication_url(pid):
    if pid.startswith("pmid:"):
        return "https://pubmed.ncbi.nlm.nih.gov/" + pid.removeprefix("pmid:") + "/"
    return pid if pid.startswith("https://") else "https://arxiv.org/abs/" + pid


if __name__ == "__main__":
    import sys

    build(sys.argv[1] if len(sys.argv) > 1 else "catalog.sqlite3")
