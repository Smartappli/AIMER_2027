"""Evaluate the same occlusion grid with tensor and array backends."""


def patch_scores(image, grid, score, original, *, fill, clone):
    """Cover every pixel exactly once in a channel-first image."""
    height, width = image.shape[-2:]
    cells = []
    for row in range(grid):
        for col in range(grid):
            x0, x1 = width * col // grid, width * (col + 1) // grid
            y0, y1 = height * row // grid, height * (row + 1) // grid
            modified = clone(image)
            modified[:, y0:y1, x0:x1] = fill
            cells.append(
                {
                    "box_xyxy": [x0, y0, x1, y1],
                    "probability_drop": original - score(modified),
                }
            )
    return cells
