"""Read and publish checkpoints shared by the CLI and dashboard."""

from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import cast
from uuid import uuid4

import torch

from .model import (
    ALL_CLASSES, BASE_CLASSES, FROZEN_HIDDEN_LAYERS, HIDDEN_LAYER_DIMENSIONS,
    HIDDEN_WIDTHS, DigitClassifier,
)
from .training import require_accuracy
from .types import (
    BaseCheckpoint, BaseEpochMetrics, FinetuneCheckpoint, FinetuneEpochMetrics,
    ModelName, ModelResult, Weights,
)

ARTIFACTS = Path("artifacts")
BASE_CHECKPOINT_PATH = ARTIFACTS / "base_model.pt"
FINETUNE_CHECKPOINT_PATH = ARTIFACTS / "latest_run.pt"
FINETUNE_METHOD = "frozen-first-three-hidden-layers-v1"

def save_checkpoint(path: Path, checkpoint: BaseCheckpoint | FinetuneCheckpoint) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temporary_path = Path(file.name)
    try:
        # Publish the complete file in one step so the dashboard never reads a partial save.
        torch.save(checkpoint, temporary_path)
        temporary_path.replace(path)
    finally:
        temporary_path.unlink(missing_ok=True)


def load_base_checkpoint(path: Path = BASE_CHECKPOINT_PATH) -> BaseCheckpoint:
    return cast(BaseCheckpoint, torch.load(path, map_location="cpu", weights_only=True))


def load_finetune_checkpoint(path: Path = FINETUNE_CHECKPOINT_PATH) -> FinetuneCheckpoint:
    checkpoint = cast(FinetuneCheckpoint, torch.load(path, map_location="cpu", weights_only=True))
    # Older runs also saved a scratch model and its validation history.
    if "models" in checkpoint:
        checkpoint["models"] = {
            name: result for name, result in checkpoint["models"].items() if name in ("Base", "Fine-tuned")
        }
    if "history" in checkpoint:
        checkpoint["history"] = [
            metrics for metrics in checkpoint["history"] if metrics.get("model") == "Fine-tuned"
        ]
    return checkpoint


def is_current_model(weights: Weights | None, classes: int | None = None) -> bool:
    """Check checkpoint compatibility without constructing a model or changing the RNG."""
    if not isinstance(weights, Mapping):
        return False
    classifier_bias = weights.get("classifier.bias")
    if not isinstance(classifier_bias, torch.Tensor):
        return False
    classes = classifier_bias.numel() if classes is None else classes
    if classes not in (BASE_CLASSES, ALL_CLASSES):
        return False

    expected_shapes: dict[str, tuple[int, ...]] = {
        "classifier.weight": (classes, HIDDEN_WIDTHS[-1]),
        "classifier.bias": (classes,),
    }
    for index, (input_width, output_width) in enumerate(HIDDEN_LAYER_DIMENSIONS):
        expected_shapes[f"features.{index}.0.weight"] = (output_width, input_width)
        expected_shapes[f"features.{index}.0.bias"] = (output_width,)

    return weights.keys() == expected_shapes.keys() and all(
        isinstance(weights[name], torch.Tensor) and weights[name].shape == shape
        for name, shape in expected_shapes.items()
    )


def restore_model(weights: Weights) -> DigitClassifier:
    if not is_current_model(weights):
        raise ValueError("This checkpoint uses a different model architecture. Train a new base model.")
    model = DigitClassifier(weights["classifier.bias"].numel())
    model.load_state_dict(weights)
    return model.eval()


def load_trained_base() -> tuple[DigitClassifier, BaseCheckpoint]:
    try:
        checkpoint = load_base_checkpoint()
    except FileNotFoundError:
        raise SystemExit("Train the base first with: python run_experiment.py base-run") from None
    if not is_current_model(checkpoint.get("weights"), BASE_CLASSES):
        raise SystemExit("Train a compatible base with: python run_experiment.py base-run")
    return restore_model(checkpoint["weights"]), checkpoint


def save_base_result(result: ModelResult, history: list[BaseEpochMetrics]) -> None:
    save_checkpoint(BASE_CHECKPOINT_PATH, {
        "id": uuid4().hex, "hidden_widths": HIDDEN_WIDTHS,
        "weights": result["weights"], "history": history, "test": result["test"],
    })
    print(f"Base test accuracy (digits 0-7): {require_accuracy(result['test']['old']):.1%}")
    print(f"Saved {BASE_CHECKPOINT_PATH}")


def save_finetune_results(
    base_id: str | None,
    results: dict[ModelName, ModelResult],
    history: list[FinetuneEpochMetrics],
    examples_per_digit: int,
    epochs: int,
    elapsed_seconds: float,
) -> None:
    save_checkpoint(FINETUNE_CHECKPOINT_PATH, {
        "adaptation_method": FINETUNE_METHOD,
        "hidden_widths": HIDDEN_WIDTHS,
        "frozen_hidden_layers": FROZEN_HIDDEN_LAYERS,
        "base_id": base_id,
        "models": results,
        "history": history,
        "examples_per_digit": examples_per_digit,
        "epochs": epochs,
        "seconds": elapsed_seconds,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    for model_name, result in results.items():
        scores = result["test"]
        new_accuracy = scores["new"]
        new_score = "unavailable" if new_accuracy is None else f"{new_accuracy:.1%}"
        print(f"{model_name:>12}  test 0-7: {require_accuracy(scores['old']):.1%}  test 8-9: {new_score}")
    print(f"Saved fine-tuned weights and results to {FINETUNE_CHECKPOINT_PATH} in {elapsed_seconds:.1f}s")
