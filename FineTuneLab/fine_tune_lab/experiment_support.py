"""Shared batch loading, progress reporting, and evaluation for the two runs."""

from collections.abc import Callable

from torch import Tensor
from torch.utils.data import Dataset

from .data import make_batches, test_set
from .model import BASE_CLASSES, DigitClassifier
from .training import evaluate_classifier, require_accuracy, train_classifier
from .types import BaseCheckpoint, BaseEpochMetrics, Evaluation, FinetuneEpochMetrics, ModelResult

RANDOM_SEED = 42
LEARNING_RATE = 0.001
EVALUATION_BATCH_SIZE = 256


class ExperimentTraining[Metrics]:
    def __init__(
        self,
        training_examples: Dataset[tuple[Tensor, ...]],
        validation_examples: Dataset[tuple[Tensor, ...]],
        test_examples: Dataset[tuple[Tensor, ...]],
        *,
        batch_size: int,
        epochs: int,
        report_progress: Callable[[Metrics], None],
    ) -> None:
        self.training_examples = training_examples
        self.validation_batches = make_batches(validation_examples, EVALUATION_BATCH_SIZE)
        self.test_batches = make_batches(test_examples, EVALUATION_BATCH_SIZE)
        self.batch_size = batch_size
        self.epochs = epochs
        self.report_progress = report_progress
        self.history: list[Metrics] = []

    def train(
        self,
        model: DigitClassifier,
        epoch_metrics: Callable[[int, Evaluation], Metrics],
    ) -> ModelResult:
        # Use a fixed seed so another run sees the same shuffled batch order.
        training_batches = make_batches(self.training_examples, self.batch_size, RANDOM_SEED)

        def record_epoch(epoch: int) -> None:
            scores = evaluate_classifier(model, self.validation_batches)
            metrics = epoch_metrics(epoch, scores)
            self.history.append(metrics)
            self.report_progress(metrics)

        # Epoch 0 measures the starting weights before the first optimizer update.
        record_epoch(0)
        train_classifier(model, training_batches, self.epochs, LEARNING_RATE, record_epoch)
        return {"weights": model.state_dict(), "test": evaluate_classifier(model, self.test_batches)}


def base_validation_metrics(epoch: int, scores: Evaluation) -> BaseEpochMetrics:
    return {"epoch": epoch, "accuracy": require_accuracy(scores["old"])}


def finetune_validation_metrics(epoch: int, scores: Evaluation) -> FinetuneEpochMetrics:
    return {
        "epoch": epoch, "model": "Fine-tuned",
        "overall": require_accuracy(scores["overall"]),
        "old": require_accuracy(scores["old"]),
        "new": require_accuracy(scores["new"]),
    }


def base_result(model: DigitClassifier, checkpoint: BaseCheckpoint) -> ModelResult:
    # Older checkpoints may lack test scores. The base can only predict digits 0-7.
    scores = checkpoint.get("test")
    if scores is None:
        scores = evaluate_classifier(model, make_batches(test_set(range(BASE_CLASSES)), EVALUATION_BATCH_SIZE))
    return {"weights": model.state_dict(), "test": scores}
