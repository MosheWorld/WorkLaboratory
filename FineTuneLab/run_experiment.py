"""Command-line entry point for the two training runs."""

import argparse
import json

import torch

from fine_tune_lab.base_training import BASE_EPOCHS, BaseTraining
from fine_tune_lab.experiment_support import RANDOM_SEED
from fine_tune_lab.finetune_training import FinetuneTraining
from fine_tune_lab.types import BaseEpochMetrics, EpochMetrics, FinetuneEpochMetrics, TrainingArguments


def report_json(metrics: EpochMetrics) -> None:
    print(f"PROGRESS {json.dumps(metrics)}", flush=True)


def report_base_epoch(metrics: BaseEpochMetrics) -> None:
    print(f"Base epoch {metrics['epoch']}/{BASE_EPOCHS}  validation {metrics['accuracy']:.1%}")


def report_finetune_epoch(metrics: FinetuneEpochMetrics) -> None:
    print(f"{metrics['model']:>12}  epoch {metrics['epoch']:2}  "
          f"validation {metrics['overall']:.1%}  new digits {metrics['new']:.1%}")


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    base_parser = commands.add_parser("base-run", aliases=["prepare"], help="Train the base model")
    base_parser.add_argument("--progress-json", action="store_true", help=argparse.SUPPRESS)
    base_parser.set_defaults(training_command="base-run")

    finetune_parser = commands.add_parser(
        "finetune-run", aliases=["finetune", "compare"], help="Fine-tune the trained base model",
    )
    finetune_parser.add_argument("--progress-json", action="store_true", help=argparse.SUPPRESS)
    finetune_parser.set_defaults(training_command="finetune-run")
    return parser


def main() -> None:
    parser = build_argument_parser()
    arguments = TrainingArguments()
    parser.parse_args(namespace=arguments)

    torch.set_num_threads(2)
    torch.manual_seed(RANDOM_SEED)
    if arguments.training_command == "base-run":
        BaseTraining().run(report_json if arguments.progress_json else report_base_epoch)
        return

    FinetuneTraining().run(
        report_json if arguments.progress_json else report_finetune_epoch,
    )


if __name__ == "__main__":
    main()
