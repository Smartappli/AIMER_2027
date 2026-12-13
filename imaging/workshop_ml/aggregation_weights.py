"""Compute sample weights independently of the checkpoint format."""


def capped_weights(sizes):
    """No hospital can supply more than half of the total effective weight."""
    total = sum(sizes)
    return [min(n, total - n) for n in sizes]
