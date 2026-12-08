"""Compare the workshop PDF reader with a local Docling installation on paired documents."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import time
from collections import defaultdict
from contextlib import closing
from importlib.metadata import version
from pathlib import Path

# Reference edition, physical PDF page, model, population, metric, printed value.
PAPERS = {
    "msd": "5f7fb6ffc3ef1907f773635b5700baa5a6f0d57bb4b02fe6463a152f0e98c662",
    "pranet": "9892ac94c5319bbf3606582124cedc6946cce9afd4624b3d36f433569982c743",
    "unetplusplus": "fd3fdf5bf3841b1b4aa033c0b2ba222145f4c47b5f79a3f1cc5a977dea463fdb",
}
PAGES = {"msd": 1, "pranet": 7, "unetplusplus": 7, "native": 1, "scan": 1}
SYNTHETIC = (
    ("Model Iris", "Alpha", "Dice", "0.81"),
    ("Model Iris", "Beta", "Dice", "0.72"),
    ("Model Aspen", "Alpha", "Dice", "0.61"),
    ("Model Aspen", "Beta", "Dice", "0.92"),
)
FACTS = {
    "pranet": (
        ("U-Net", "ColonDB", "mean Dice", "0.512"),
        ("U-Net", "ColonDB", "mean IoU", "0.444"),
        ("U-Net++", "ETIS", "mean Dice", "0.401"),
        ("U-Net++", "ETIS", "mean IoU", "0.344"),
    ),
    "unetplusplus": (
        ("U-Net", "cell nuclei", "IoU (%)", "90.77"),
        ("Wide U-Net", "colon polyp", "IoU (%)", "30.14"),
        ("UNet++ w/o DS", "colon polyp", "IoU (%)", "33.45"),
        ("UNet++ w/ DS", "colon polyp", "IoU (%)", "32.12"),
    ),
    "native": SYNTHETIC,
    "scan": SYNTHETIC,
}
ANCHORS = ("The Medical Segmentation Decathlon", "10.1038/s41467-022-30695-9")
COLUMNS = ("orchid", "violet", "amber", "coral")


def prepare(folder):
    """Draw a native page and rasterize that same page at 216 dpi with no text layer."""
    import pypdfium2
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = PdfWriter()
    native = folder / "native.pdf"
    page = writer.add_blank_page(width=612, height=792)
    font = DictionaryObject(
        {
            NameObject(k): NameObject(v)
            for k, v in {"/Type": "/Font", "/Subtype": "/Type1", "/BaseFont": "/Helvetica"}.items()
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): writer._add_object(font)})}
    )
    commands = []

    def label(x, y, text, size=14):
        commands.append(f"BT /F1 {size} Tf 1 0 0 1 {x} {y} Tm ({text}) Tj ET")

    label(52, 723, "Segmentation study", 22)
    label(52, 675, "Table 1. Mean Dice by hospital", 16)
    for y in (541, 575, 609, 643):
        commands.append(f"52 {y} m 545 {y} l S")
    for x in (52, 235, 398, 545):
        commands.append(f"{x} 541 m {x} 643 l S")
    for y, row in zip(
        (620, 586, 552),
        (
            ("Candidate", "Alpha", "Beta"),
            ("Model Iris", "0.81", "0.72"),
            ("Model Aspen", "0.61", "0.92"),
        ),
        strict=True,
    ):
        for x, cell in zip((63, 248, 411), row, strict=True):
            label(x, y, cell)
    # Interleave the drawing commands of two separate columns.
    label(52, 450, "Orchid begins enrollment.")
    label(330, 450, "Amber begins review.")
    label(52, 430, "Violet ends enrollment.")
    label(330, 430, "Coral ends review.")
    stream = DecodedStreamObject()
    stream.set_data("\n".join(commands).encode("ascii"))
    page[NameObject("/Contents")] = writer._add_object(stream)
    writer.write(native)
    with closing(pypdfium2.PdfDocument(native)) as doc, closing(doc[0]) as pdf_page:
        with closing(pdf_page.render(scale=3)) as bitmap, bitmap.to_pil() as image:
            with image.convert("RGB") as rgb:
                rgb.save(
                    folder / "scan.pdf",
                    format="PDF",
                    resolution=216,
                    creationDate=None,
                    modDate=None,
                )


def read_native(path):
    from workshop_ml.pdf_text import passages

    pages = defaultdict(list)
    for number, _, body in passages(path.read_bytes()):
        pages[number].append(body)
    return {n: "".join(parts) for n, parts in pages.items()}, []


def docling_reader():
    from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
    from docling.datamodel.base_models import ConversionStatus, InputFormat
    from docling.datamodel.pipeline_options import (
        PdfPipelineOptions,
        TableFormerMode,
        TableStructureOptions,
        TesseractCliOcrOptions,
    )
    from docling.document_converter import DocumentConverter, PdfFormatOption

    options = PdfPipelineOptions(
        accelerator_options=AcceleratorOptions(device=AcceleratorDevice.CPU, num_threads=2),
        do_table_structure=True,
        table_structure_options=TableStructureOptions(mode=TableFormerMode.ACCURATE),
        do_ocr=True,
        ocr_options=TesseractCliOcrOptions(lang=["eng"]),
        enable_remote_services=False,
    )
    converter = DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)}
    )

    def read(path):
        result = converter.convert(path)
        if result.status != ConversionStatus.SUCCESS:
            raise RuntimeError(f"Incomplete conversion of {path.name}: {result.status}")
        doc = result.document
        tables = [
            {
                "page": table.prov[0].page_no,
                "rows": [[c.text for c in row] for row in table.data.grid],
            }
            for table in doc.tables
            if table.prov
        ]
        return {n: doc.export_to_markdown(page_no=n) for n in doc.pages}, tables

    return read


def score(pages, source):
    page = PAGES[source]
    text = " ".join(pages.get(page, "").lower().split())
    cells = [
        {
            "reference": fact,
            "on_page": bool(re.search(r"(?<![\d.])" + re.escape(fact[3]) + r"(?!\d)", text)),
        }
        for fact in FACTS.get(source, ())
    ]
    result = {"source_page": page, "facts": cells}
    if source == "msd":
        result["anchors"] = [s.lower() in text for s in ANCHORS]
    if source in {"native", "scan"}:
        positions = [text.find(marker) for marker in COLUMNS]
        result["column_order"] = all(i >= 0 for i in positions) and positions == sorted(positions)
    return result


def worker(engine, folder, repeats):
    started = time.perf_counter()
    reader = read_native if engine == "pdfium" else docling_reader()
    output = folder / engine
    output.mkdir(exist_ok=True)
    runs = []
    for repeat in range(repeats):
        times = {}
        scores = {}
        for source in PAGES:
            tick = time.perf_counter()
            pages, tables = reader(folder / f"{source}.pdf")
            times[source] = round(time.perf_counter() - tick, 3)
            scores[source] = score(pages, source)
            if repeat == 0:
                # The review stays local with the licensed full texts.
                review = {
                    "page": PAGES[source],
                    "text": pages.get(PAGES[source], ""),
                    "tables": [t for t in tables if t["page"] == PAGES[source]],
                }
                (output / f"{source}.json").write_text(
                    json.dumps(review, ensure_ascii=False, indent=2), encoding="utf-8"
                )
        runs.append({"document_seconds": times, "scores": scores})
    report = {
        "version": version("pypdfium2" if engine == "pdfium" else "docling"),
        "elapsed_seconds": round(time.perf_counter() - started, 3),
        "runs": runs,
    }
    (output / "run.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


def measure(engine, folder, repeats):
    import psutil

    command = [
        sys.executable,
        "-m",
        "benchmarks.pdf_extraction",
        "_worker",
        str(folder),
        "--engine",
        engine,
        "--repeats",
        str(repeats),
    ]
    start = time.perf_counter()
    peak = 0
    with subprocess.Popen(command) as process:
        parent = psutil.Process(process.pid)
        while process.poll() is None:
            try:
                children = [parent, *parent.children(recursive=True)]
            except psutil.NoSuchProcess:
                children = []
            rss = 0
            for child in children:
                try:
                    rss += child.memory_info().rss
                except psutil.NoSuchProcess:
                    pass
            peak = max(peak, rss)
            time.sleep(0.02)
        if process.returncode:
            raise subprocess.CalledProcessError(process.returncode, command)
    report = {
        "wall_seconds": round(time.perf_counter() - start, 3),
        "peak_tree_rss_mib": round(peak / 2**20, 1),
    }
    (folder / engine / "resources.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(engine, report, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "run", "_worker"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--engine", choices=("pdfium", "docling"))
    parser.add_argument("--repeats", type=int, default=2)
    args = parser.parse_args()
    folder = args.folder.resolve()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    if args.action == "_worker":
        worker(args.engine, folder, args.repeats)
        return
    for name, digest in PAPERS.items():
        path = folder / f"{name}.pdf"
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            parser.error(f"Supply the reference edition of {name}.pdf in {folder}")
    if args.action == "prepare":
        prepare(folder)
    else:
        hashes = {
            name: hashlib.sha256((folder / f"{name}.pdf").read_bytes()).hexdigest()
            for name in PAGES
        }
        engines = [args.engine] if args.engine else ["pdfium", "docling"]
        for engine in engines:
            measure(engine, folder, args.repeats)
            (folder / engine / "inputs.json").write_text(
                json.dumps(hashes, indent=2), encoding="utf-8"
            )


if __name__ == "__main__":
    main()
