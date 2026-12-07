"""Apply Flower's sample-weighted FedAvg to the approved checkpoints of one study round."""

from contextlib import ExitStack

import numpy as np
import torch
from flwr.server.strategy.aggregate import aggregate
from safetensors import safe_open
from safetensors.torch import load_file, save_file


def average_checkpoints(model, seed, contributions, destination, progress):
    if len(contributions) < 2:
        raise ValueError("A federated average needs two or more sites")
    with safe_open(seed, framework="pt") as source:
        metadata = source.metadata() or {}
    identity = {k: v for k, v in metadata.items() if k != "training_examples"}
    state = load_file(str(seed))
    model.load_state_dict(state, strict=True)
    names = [
        name
        for name, value in model.named_parameters()
        if value.is_floating_point() and ".dfl." not in name
    ]
    progress(0, len(names))
    with ExitStack() as stack:
        inputs = [stack.enter_context(safe_open(path, framework="pt")) for path in contributions]
        sizes = []
        for source in inputs:
            meta = source.metadata() or {}
            samples = int(meta.pop("training_examples", "0"))
            if samples < 1 or meta != identity or set(source.keys()) != set(state):
                raise ValueError("Incompatible checkpoint or missing training sample count")
            sizes.append(samples)
        for step, name in enumerate(names, start=1):
            values = [source.get_tensor(name) for source in inputs]
            base = state[name]
            if any(
                v.shape != base.shape or v.dtype != base.dtype or not torch.isfinite(v).all()
                for v in values
            ):
                raise ValueError("Invalid participant tensor")
            updates = [
                ([value.double().numpy()], n) for value, n in zip(values, sizes, strict=True)
            ]
            result = aggregate(updates)[0]
            if not np.isfinite(result).all():
                raise ValueError("Invalid aggregated tensor")
            state[name] = torch.from_numpy(result).to(base.dtype)
            progress(step, len(names))
    save_file(state, str(destination), metadata={**identity, "training_examples": str(sum(sizes))})
