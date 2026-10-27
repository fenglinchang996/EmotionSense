"""Device selection helper for PyTorch models."""

import torch


def get_device() -> str:
    """Return the best available PyTorch device type ('cuda', 'mps', or 'cpu')."""
    device = (
        acc
        if (acc := torch.accelerator.current_accelerator(check_available=True))
        is not None
        else torch.device("cpu")
    )
    return device.type
