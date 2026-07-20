"""Add digits 8 and 9 to the trained base classifier."""

from collections.abc import Callable
from time import perf_counter

import torch

from .checkpoints import load_trained_base, save_finetune_results
from .data import finetune_training_set, load_mnist, test_set, validation_set
from .experiment_support import RANDOM_SEED, ExperimentTraining, base_result, finetune_validation_metrics
from .model import ALL_CLASSES, expand_classifier
from .types import FinetuneEpochMetrics, ModelName, ModelResult

FINETUNE_EPOCHS = 40
FINETUNE_EXAMPLES_PER_DIGIT = 1_500
FINETUNE_BATCH_SIZE = 32


class FinetuneTraining:
    def run(
        self,
        report_progress: Callable[[FinetuneEpochMetrics], None],
    ) -> None:
        started_at = perf_counter()
        base_model, base_checkpoint = load_trained_base()

        # Copy the learned weights, add outputs for 8 and 9, and freeze hidden layers 1-3.
        torch.manual_seed(RANDOM_SEED)
        finetuned_model = expand_classifier(base_model)
        finetuned_model.freeze_early_layers()

        training_data = load_mnist(train=True)
        # Use fresh examples from all ten digits. Examples of 0-7 help retain the old task.
        training = ExperimentTraining(
            finetune_training_set(training_data, FINETUNE_EXAMPLES_PER_DIGIT, range(ALL_CLASSES)),
            validation_set(training_data),
            test_set(),
            batch_size=FINETUNE_BATCH_SIZE,
            epochs=FINETUNE_EPOCHS,
            report_progress=report_progress,
        )

        results: dict[ModelName, ModelResult] = {
            "Fine-tuned": training.train(finetuned_model, finetune_validation_metrics),
            "Base": base_result(base_model, base_checkpoint),
        }
        save_finetune_results(
            base_checkpoint.get("id"), results, training.history,
            FINETUNE_EXAMPLES_PER_DIGIT, FINETUNE_EPOCHS, perf_counter() - started_at,
        )

