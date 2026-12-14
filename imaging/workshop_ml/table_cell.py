"""Verify extracted text, headers and spans against a reviewed table cell."""

import unicodedata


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
