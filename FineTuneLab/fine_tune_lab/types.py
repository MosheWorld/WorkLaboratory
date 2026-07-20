"""Types used by the training runs, checkpoints, CLI, and dashboard."""

import argparse
from collections.abc import Mapping
from typing import Literal, NotRequired, TypedDict

import torch
from torch.utils.data import DataLoader


type DigitBatches = DataLoader[tuple[torch.Tensor, ...]]
type Weights = Mapping[str, torch.Tensor]
type ModelName = Literal["Base", "Fine-tuned"]
type TrainingCommand = Literal["base-run", "finetune-run"]
type AccuracyColumn = Literal["accuracy", "new"]
type EpochMetrics = BaseEpochMetrics | FinetuneEpochMetrics


class Evaluation(TypedDict):
    overall: float | None
    old: float | None
    new: float | None
    matrix: list[list[int]]


class BaseEpochMetrics(TypedDict):
    epoch: int
    accuracy: float


class FinetuneEpochMetrics(TypedDict):
    epoch: int
    model: Literal["Fine-tuned"]
    overall: float
    old: float
    new: float


class ModelResult(TypedDict):
    weights: Weights
    test: Evaluation


class BaseCheckpoint(TypedDict):
    id: str
    hidden_widths: tuple[int, ...]
    weights: Weights
    history: NotRequired[list[BaseEpochMetrics]]
    test: NotRequired[Evaluation]


class FinetuneCheckpoint(TypedDict):
    adaptation_method: str
    hidden_widths: tuple[int, ...]
    frozen_hidden_layers: int
    base_id: str | None
    models: dict[ModelName, ModelResult]
    history: list[FinetuneEpochMetrics]
    examples_per_digit: int
    epochs: int
    seconds: float
    created_at: str


class TrainingArguments(argparse.Namespace):
    training_command: TrainingCommand
    progress_json: bool
