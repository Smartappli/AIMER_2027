"""Convert one physical PDF page and check reviewed table coordinates against Docling's grid."""

import io
import json
import os
import re
import sys
import unicodedata
from contextlib import closing
from importlib.metadata import version

from pypdfium2 import PdfDocument

from .article_sources import MAX_PDF
from .pdf_text import MAX_PAGES


def converter(*, full_page=False, languages=("eng",)):
    from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
    from docling.datamodel.base_models import InputFormat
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
        ocr_options=TesseractCliOcrOptions(lang=list(languages), force_full_page_ocr=full_page),
        enable_remote_services=False,
    )
    return DocumentConverter(
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)}
    )


def normalized(text):
    return "".join(unicodedata.normalize("NFKC", text).casefold().replace("’", "'").split())


def check_cell(grid, cell):
    row, col = cell["row"] - 1, cell["column"] - 1
    observed = {}
    if not grid:
        return "needs_review", observed
    try:
        value = grid[row][col]
        row_header = grid[row][cell["row_header"][0] - 1]
        column_header = grid[cell["column_header"][0] - 1][col]
        observed = {
            "value": value.text[:200],
            "row_header": row_header.text[:200],
            "column_header": column_header.text[:200],
        }
        matches = (
            value.row_span == value.col_span == 1
            and row_header.row_span == 1
            and column_header.col_span == 1
            and normalized(value.text) == normalized(cell["value"])
            and normalized(row_header.text) == normalized(cell["row_header"][1])
            and normalized(column_header.text) == normalized(cell["column_header"][1])
        )
        if group := cell.get("group_header"):
            first, column, label = group
            observed["group_header"] = grid[first - 1][column - 1].text[:200]
            matches = (
                matches
                and first <= row + 1
                and normalized(observed["group_header"]) == normalized(label)
                and all(
                    normalized(line[column - 1].text) in {"", normalized(label)}
                    for line in grid[first : row + 1]
                )
            )
    except IndexError:
        return "needs_review", observed
    return ("confirmed" if matches else "needs_review"), observed


def inspect_tables(doc, cells):
    grids = {}
    targets = {cell["table"] for cell in cells}
    for table in doc.tables:
        caption = table.caption_text(doc).strip()
        match = re.match(r"^(?:table|tableau|tabel|tabelle)\s+(\d+)\b", caption, re.I)
        if not match or (number := int(match[1])) not in targets:
            continue
        data = table.data
        # A duplicate printed table number or a pathological grid cannot identify one cell.
        if number in grids or data.num_rows * data.num_cols > 8192:
            grids[number] = None
        else:
            grids[number] = (caption[:280], data.grid)
    receipts = []
    for cell in cells:
        caption, grid = grids.get(cell["table"]) or ("", [])
        status, observed = check_cell(grid, cell)
        receipts.append(
            {
                "table": cell["table"],
                "row": cell["row"],
                "column": cell["column"],
                "status": status,
                "observed": observed | {"caption": caption},
            }
        )
    return receipts


def convert_page(raw, page, plan):
    from docling.datamodel.base_models import ConversionStatus, DocumentStream

    if len(raw) > MAX_PDF:
        raise ValueError("PDF exceeds the extraction budget")
    stream = io.BytesIO()
    with closing(PdfDocument(raw)) as original, closing(PdfDocument.new()) as single:
        if not 1 <= page <= len(original) <= MAX_PAGES:
            raise ValueError("Invalid physical PDF page")
        single.import_pages(original, pages=[page - 1])
        single.save(stream)
    stream.seek(0)
    languages = os.getenv("DOCLING_OCR_LANGUAGES", "eng,fra,nld,deu").split(",")
    if not languages or set(languages) - {"eng", "fra", "nld", "deu"}:
        raise ValueError("Unsupported OCR languages")
    engine = converter(full_page=plan["ocr"], languages=languages)
    result = engine.convert(DocumentStream(name="page.pdf", stream=stream))
    if result.status != ConversionStatus.SUCCESS or set(result.document.pages) != {1}:
        raise ValueError("Incomplete Docling page")
    text = ""
    if plan["ocr"]:
        text = " ".join(
            result.document.export_to_markdown()
            .replace("<!-- image -->", "")
            .replace("\x00", "")
            .split()
        )
        if len(text) > 50_000:
            raise ValueError("OCR page text exceeds the extraction budget")
    return {
        "text": text,
        "metrics": inspect_tables(result.document, plan["cells"]),
        "extractor": "docling-" + version("docling"),
    }


if __name__ == "__main__":
    payload = convert_page(
        sys.stdin.buffer.read(MAX_PDF + 1), int(sys.argv[1]), json.loads(sys.argv[2])
    )
    sys.stdout.buffer.write(json.dumps(payload, ensure_ascii=True).encode())
