"""Train and evaluate a digit classifier."""

from collections.abc import Callable
from typing import cast

import torch
from torch import nn

from .model import ALL_CLASSES, BASE_CLASSES, DigitClassifier
from .types import DigitBatches, Evaluation


def require_accuracy(accuracy: float | None) -> float:
    if accuracy is None:
        raise ValueError("Expected at least one example for this group of digits.")
    return accuracy


# Evaluation runs the forward pass without recording gradients or updating weights.
@torch.inference_mode()
def evaluate_classifier(model: DigitClassifier, batches: DigitBatches) -> Evaluation:
    model.eval()
    confusion_matrix = torch.zeros((ALL_CLASSES, ALL_CLASSES), dtype=torch.long)
    for pixels, labels in batches:
        logits: torch.Tensor = model(pixels.float() / 255)
        predictions = logits.argmax(dim=1)
        # Encode each (actual, predicted) pair as a single bin in the matrix.
        pair_indices = labels * ALL_CLASSES + predictions
        confusion_matrix += torch.bincount(pair_indices, minlength=ALL_CLASSES**2).reshape(
            ALL_CLASSES, ALL_CLASSES,
        )

    correct_by_digit = confusion_matrix.diag()

    def accuracy(first_digit: int, stop_digit: int) -> float | None:
        total = confusion_matrix[first_digit:stop_digit].sum().item()
        return float(correct_by_digit[first_digit:stop_digit].sum().item() / total) if total else None

    return {
        "overall": accuracy(0, ALL_CLASSES),
        "old": accuracy(0, BASE_CLASSES),
        "new": accuracy(BASE_CLASSES, ALL_CLASSES),
        "matrix": cast(list[list[int]], confusion_matrix.tolist()),
    }


def train_classifier(
    model: DigitClassifier,
    training_batches: DigitBatches,
    epochs: int,
    learning_rate: float,
    after_epoch: Callable[[int], None],
) -> None:
    # Frozen layers still process images, but Adam receives only trainable parameters.
    trainable_parameters = [parameter for parameter in model.parameters() if parameter.requires_grad]
    optimizer = torch.optim.Adam(trainable_parameters, lr=learning_rate)
    loss_function = nn.CrossEntropyLoss()

    # One epoch is one pass over the training set, with one update per batch.
    for epoch in range(1, epochs + 1):
        model.train()
        for pixels, labels in training_batches:
            # Clear the previous batch's gradients and scale pixels to 0-1.
            optimizer.zero_grad(set_to_none=True)
            logits: torch.Tensor = model(pixels.float() / 255)
            # Cross-entropy compares raw scores with the true digit labels.
            loss: torch.Tensor = loss_function(logits, labels)
            # Backpropagation computes how each trainable parameter affects the loss.
            # Adam uses those gradients to update the weights and biases.
            torch.autograd.backward(loss)
            optimizer.step()
        after_epoch(epoch)
