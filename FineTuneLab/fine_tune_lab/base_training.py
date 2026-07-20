"""Train the first classifier from scratch on digits 0 through 7."""

from collections.abc import Callable

from .checkpoints import save_base_result
from .data import base_training_set, load_mnist, test_set, validation_set
from .experiment_support import ExperimentTraining, base_validation_metrics
from .model import BASE_CLASSES, DigitClassifier
from .types import BaseEpochMetrics

BASE_EPOCHS = 8
BASE_BATCH_SIZE = 128
BASE_EXAMPLES_PER_DIGIT = 3_000


class BaseTraining:
    def run(self, report_progress: Callable[[BaseEpochMetrics], None]) -> None:
        training_data = load_mnist(train=True, download=True)
        base_digits = range(BASE_CLASSES)

        # The base starts with random weights and can output only digits 0-7.
        base_model = DigitClassifier(BASE_CLASSES)

        # Use one slice for training and a separate slice for validation.
        training = ExperimentTraining(
            base_training_set(training_data, BASE_EXAMPLES_PER_DIGIT, base_digits),
            validation_set(training_data, base_digits),
            test_set(base_digits, download=True),
            batch_size=BASE_BATCH_SIZE,
            epochs=BASE_EPOCHS,
            report_progress=report_progress,
        )

        # The shared loop tracks validation each epoch, then scores the final model on test images.
        result = training.train(base_model, base_validation_metrics)
        save_base_result(result, training.history)
