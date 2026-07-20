"""Model definition and transfer of the original eight classes."""

import torch
from torch import nn

BASE_CLASSES = 8
ALL_CLASSES = 10
HIDDEN_WIDTHS = (128, 96, 96, 64, 32)
FROZEN_HIDDEN_LAYERS = 3
HIDDEN_LAYER_DIMENSIONS = tuple(zip((28 * 28, *HIDDEN_WIDTHS[:-1]), HIDDEN_WIDTHS))


class DigitClassifier(nn.Module):
    def __init__(self, output_classes: int) -> None:
        super().__init__()
        self.features = nn.Sequential(
            *(nn.Sequential(nn.Linear(input_width, output_width), nn.ReLU())
              for input_width, output_width in HIDDEN_LAYER_DIMENSIONS)
        )
        self.classifier = nn.Linear(HIDDEN_WIDTHS[-1], output_classes)

    def forward(self, images: torch.Tensor) -> torch.Tensor:
        # Flatten each image while keeping the batch dimension intact.
        flattened_images = images.flatten(start_dim=1)
        hidden_features: torch.Tensor = self.features(flattened_images)
        logits: torch.Tensor = self.classifier(hidden_features)
        return logits

    def freeze_early_layers(self) -> None:
        """Keep the first three hidden layers fixed during adaptation."""
        # The layers still transform every image. Their weights and biases
        # stop receiving gradients, while hidden layers 4 and 5 still train.
        self.features[:FROZEN_HIDDEN_LAYERS].requires_grad_(False)


def expand_classifier(base_model: DigitClassifier) -> DigitClassifier:
    # Keep the same five hidden layers and expand only the output from 8 to 10.
    # Each new digit adds 32 weights from the last hidden layer and one bias.
    expanded = DigitClassifier(ALL_CLASSES)
    expanded.features.load_state_dict(base_model.features.state_dict())

    # Copy the learned rows for 0-7 without tracking gradients for the copy.
    # Rows 8 and 9 start random. During training, all ten output rows can update.
    with torch.no_grad():
        expanded.classifier.weight[:BASE_CLASSES].copy_(base_model.classifier.weight)
        expanded.classifier.bias[:BASE_CLASSES].copy_(base_model.classifier.bias)
    return expanded
