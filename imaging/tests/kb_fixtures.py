"""Disposable PostgreSQL catalogue and fabricated Athena-format vocabulary for integration tests."""

import atexit
import os
import tempfile
import zipfile
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from psycopg import sql

from workshop_ml import catalog, graph, terminology, vectors

CASES = [
    {
        "id": "synthetic-synonym",
        "group": "synthetic-terminology",
        "query": "repérage neuronal synthétique",
        "expected": ["1505.04597"],
    },
    {
        "id": "synthetic-hierarchy",
        "group": "synthetic-terminology",
        "query": "fictieve microscopiefamilie",
        "expected": ["1505.04597"],
    },
    {
        "id": "synthetic-mapping",
        "group": "synthetic-terminology",
        "query": "demo örtlicher alias",
        "expected": ["1505.04597"],
    },
]


def dump(directory, *, archive=False, broken=False, concept_label="neuronal structures"):
    first, child, mapped, retired = range(2000000100, 2000000104)

    def concept(cid, name, vocab, flag, code, invalid=""):
        return [
            cid,
            name,
            "Observation",
            vocab,
            "Research",
            flag,
            code,
            "20000101",
            "20991231",
            invalid,
        ]

    data = {
        "vocabulary": [
            ["SNOMED", "Fabricated test vocabulary", "", "synthetic-research-v1", first]
        ],
        "concept": [
            concept(first, "fictieve microscopiefamilie", "SNOMED", "S", "DEMO-A"),
            concept(child, concept_label, "SNOMED", "S", "DEMO-B"),
            concept(mapped, "demo örtlicher alias", "LOCAL", "", "DEMO-C"),
            concept(retired, "ancien terme inactif", "SNOMED", "S", "DEMO-D", "D"),
        ],
        "concept_synonym": [[child, "repérage neuronal synthétique", 0]],
        "concept_ancestor": [[first, child, 1, 1]],
        "concept_relationship": [[mapped, child, "Maps to", "20000101", "20991231", ""]],
    }
    for table, rows in data.items():
        name = directory / (table.upper() + ".csv")
        header = terminology.TABLES[table].split()
        if broken and table == "concept_synonym":
            header[0] = "wrong_column"
        name.write_text(
            "\n".join(["\t".join(header), *("\t".join(map(str, row)) for row in rows)]) + "\n",
            encoding="utf-8",
        )
    if not archive:
        return directory
    path = directory / "vocabulary.zip"
    with zipfile.ZipFile(path, "w") as bundle:
        for csv in directory.glob("*.csv"):
            bundle.write(csv, "ATHENA/" + csv.name)
    return path


@contextmanager
def database():
    name = "aimer_kb_test_" + uuid4().hex
    with terminology.connect() as admin:
        admin.autocommit = True
        admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            with patch.dict(os.environ, {"PGDATABASE": name, "LITERATURE_LIVE": "0"}):
                yield
        finally:
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


@lru_cache(maxsize=1)
def start():
    resource = database()
    resource.__enter__()
    atexit.register(resource.__exit__, None, None, None)
    collection = catalog.build()

    def cleanup():
        with vectors.client() as api:
            api.delete(f"/collections/{collection}").raise_for_status()

    atexit.register(cleanup)
    return collection


def synthetic(*, concept_label="neuronal structures"):
    with tempfile.TemporaryDirectory() as tmp:
        version = terminology.import_athena(
            dump(Path(tmp), archive=True, concept_label=concept_label)
        )
        edition = graph.synchronize()

        def cleanup():
            with graph.client(writer=True) as api:
                graph.cypher(
                    api,
                    "MATCH (n) WHERE n.edition=$edition OR (n:AimerEdition AND n.key=$edition) DETACH DELETE n",
                    edition=edition,
                )

        atexit.register(cleanup)
        return version
