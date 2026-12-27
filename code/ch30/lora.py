"""LoRA in plain PyTorch: freeze the model, train two thin matrices beside it."""

import torch
from torch import nn

TARGETS = ("q_proj", "v_proj", "up_proj", "down_proj")


class LoRA(nn.Module):
    def __init__(self, base: nn.Linear, rank: int = 8, scale: float = 2.0):
        super().__init__()
        self.base, self.scale = base, scale
        self.down = nn.Linear(base.in_features, rank, bias=False)
        self.up = nn.Linear(rank, base.out_features, bias=False)
        nn.init.zeros_(self.up.weight)  # at the start nothing has changed

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.base(x) + self.scale * self.up(self.down(x))


def add_lora(model: nn.Module, rank: int = 8) -> list[nn.Parameter]:
    """Wrap the chosen layers and return only the new weights."""
    for weight in model.parameters():
        weight.requires_grad = False
    for parent in list(model.modules()):
        for name, child in list(parent.named_children()):
            if name in TARGETS and isinstance(child, nn.Linear):
                setattr(parent, name, LoRA(child, rank))
    return [w for w in model.parameters() if w.requires_grad]
