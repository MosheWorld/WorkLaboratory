"""Deterministic, disjoint partitions from the official MNIST splits."""

from pathlib import Path

import torch
from torch.utils.data import DataLoader, Dataset, Subset, TensorDataset
from torchvision.datasets import MNIST

from .types import DigitBatches

DATA_DIR = Path("data")
SPLIT_SEED = 3407

# Split the official training set per digit after shuffling with a fixed seed.
# The first 3,000 positions are reserved for base training on 0-7.
# Fine-tuning uses the next 500 and can continue after the validation slice.
# Keep the same 200 validation images per digit so earlier runs stay comparable.
BASE_TRAINING_POOL_SIZE = 3_000
FINETUNE_IMAGES_BEFORE_VALIDATION = 500
FINETUNE_EXAMPLE_LIMIT = 1_500
VALIDATION_START = BASE_TRAINING_POOL_SIZE + FINETUNE_IMAGES_BEFORE_VALIDATION
VALIDATION_EXAMPLES_PER_DIGIT = 200
VALIDATION_STOP = VALIDATION_START + VALIDATION_EXAMPLES_PER_DIGIT


def select_digit_indices(labels: torch.Tensor, start: int, stop: int, digits: range) -> list[int]:
    """Take a fixed slice from the same shuffled index list for each digit."""
    generator = torch.Generator().manual_seed(SPLIT_SEED)
    selected_indices: list[int] = []
    # Shuffle every digit in order so validation and training calls agree on the split.
    for digit in range(10):
        digit_indices = torch.where(labels == digit)[0]
        shuffled_indices = digit_indices[torch.randperm(len(digit_indices), generator=generator)]
        if digit in digits:
            selected_indices.extend(shuffled_indices[start:stop].tolist())
    return selected_indices


def load_mnist(train: bool, download: bool = False) -> TensorDataset:
    # TorchVision downloads missing MNIST files into the shared data directory.
    source = MNIST(DATA_DIR, train=train, download=download)
    return TensorDataset(source.data, source.targets)


def digit_subset(dataset: TensorDataset, start: int, stop: int, digits: range) -> Subset[tuple[torch.Tensor, ...]]:
    return Subset(dataset, select_digit_indices(dataset.tensors[1], start, stop, digits))


def base_training_set(
    dataset: TensorDataset, examples_per_digit: int, digits: range,
) -> Subset[tuple[torch.Tensor, ...]]:
    if not 1 <= examples_per_digit <= BASE_TRAINING_POOL_SIZE:
        raise ValueError(f"Base examples per digit must be in 1..{BASE_TRAINING_POOL_SIZE}.")
    return digit_subset(dataset, 0, examples_per_digit, digits)


def finetune_training_set(
    dataset: TensorDataset, examples_per_digit: int, digits: range,
) -> Subset[tuple[torch.Tensor, ...]]:
    if not 1 <= examples_per_digit <= FINETUNE_EXAMPLE_LIMIT:
        raise ValueError(f"Fine-tuning examples per digit must be in 1..{FINETUNE_EXAMPLE_LIMIT}.")
    # Take fresh images after the base slice, skipping the held-out validation images.
    before_validation = min(examples_per_digit, FINETUNE_IMAGES_BEFORE_VALIDATION)
    after_validation = examples_per_digit - before_validation
    labels = dataset.tensors[1]
    indices = select_digit_indices(
        labels, BASE_TRAINING_POOL_SIZE, BASE_TRAINING_POOL_SIZE + before_validation, digits,
    )
    if after_validation:
        indices.extend(select_digit_indices(labels, VALIDATION_STOP, VALIDATION_STOP + after_validation, digits))
    return Subset(dataset, indices)


def validation_set(dataset: TensorDataset, digits: range = range(10)) -> Subset[tuple[torch.Tensor, ...]]:
    # These held-out images feed the learning curves and the browser gallery.
    return digit_subset(dataset, VALIDATION_START, VALIDATION_STOP, digits)


def test_set(digits: range = range(10), *, download: bool = False) -> Subset[tuple[torch.Tensor, ...]]:
    # Use MNIST's separate official test split for final accuracy.
    dataset = load_mnist(train=False, download=download)
    labels = dataset.tensors[1]
    return Subset(dataset, torch.where((labels >= digits.start) & (labels < digits.stop))[0].tolist())


def make_batches(dataset: Dataset[tuple[torch.Tensor, ...]], batch_size: int, shuffle_seed: int | None = None) -> DigitBatches:
    generator = torch.Generator().manual_seed(shuffle_seed) if shuffle_seed is not None else None
    return DataLoader(dataset, batch_size=batch_size, shuffle=generator is not None, generator=generator)
