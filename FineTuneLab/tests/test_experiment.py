import unittest

import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from fine_tune_lab.base_training import BASE_EXAMPLES_PER_DIGIT
from fine_tune_lab.checkpoints import is_current_model
from fine_tune_lab.data import base_training_set, finetune_training_set, validation_set
from fine_tune_lab.finetune_training import FINETUNE_EXAMPLES_PER_DIGIT
from fine_tune_lab.model import (
    ALL_CLASSES, BASE_CLASSES, FROZEN_HIDDEN_LAYERS, HIDDEN_WIDTHS, DigitClassifier,
    expand_classifier,
)
from fine_tune_lab.training import train_classifier


class ExperimentTests(unittest.TestCase):
    def test_expansion_preserves_original_logits_and_new_initialization(self) -> None:
        base = DigitClassifier(BASE_CLASSES)
        torch.manual_seed(42)
        expanded = expand_classifier(base)
        torch.manual_seed(42)
        scratch = DigitClassifier(ALL_CLASSES)
        images = torch.rand((4, 28, 28))

        torch.testing.assert_close(expanded(images)[:, :BASE_CLASSES], base(images))
        torch.testing.assert_close(
            expanded.classifier.weight[BASE_CLASSES:],
            scratch.classifier.weight[BASE_CLASSES:],
        )
        torch.testing.assert_close(
            expanded.classifier.bias[BASE_CLASSES:],
            scratch.classifier.bias[BASE_CLASSES:],
        )
        self.assertIsNot(expanded.features[0][0].weight, base.features[0][0].weight)

    def test_current_checkpoint_accepts_both_heads_and_rejects_old_architecture(self) -> None:
        base = DigitClassifier(BASE_CLASSES)
        expanded = expand_classifier(base)
        self.assertEqual(tuple(block[0].out_features for block in base.features), HIDDEN_WIDTHS)
        self.assertTrue(is_current_model(base.state_dict(), BASE_CLASSES))
        self.assertTrue(is_current_model(expanded.state_dict(), ALL_CLASSES))
        self.assertFalse(is_current_model(expanded.state_dict(), BASE_CLASSES))

        legacy = nn.Module()
        legacy.features = nn.Sequential(
            nn.Flatten(), nn.Linear(784, 64), nn.ReLU(), nn.Linear(64, 32), nn.ReLU()
        )
        legacy.classifier = nn.Linear(32, BASE_CLASSES)
        self.assertFalse(is_current_model(legacy.state_dict()))

    def test_fine_tuning_updates_only_the_last_two_hidden_layers_and_head(self) -> None:
        torch.manual_seed(42)
        adapted = expand_classifier(DigitClassifier(BASE_CLASSES))
        adapted.freeze_early_layers()
        original = {name: parameter.detach().clone() for name, parameter in adapted.named_parameters()}
        frozen = {
            name for name, _ in adapted.named_parameters()
            if name.startswith(tuple(f"features.{index}." for index in range(FROZEN_HIDDEN_LAYERS)))
        }
        self.assertEqual({name for name, parameter in adapted.named_parameters() if not parameter.requires_grad}, frozen)
        pixels = torch.randint(0, 256, (20, 28, 28), dtype=torch.uint8)
        labels = torch.arange(ALL_CLASSES).repeat(2)
        train_classifier(adapted, DataLoader(TensorDataset(pixels, labels), batch_size=10), 1, 0.001, lambda _: None)
        for name, parameter in adapted.named_parameters():
            if name in frozen:
                self.assertTrue(torch.equal(original[name], parameter), name)
            else:
                self.assertFalse(torch.equal(original[name], parameter), name)

    def test_training_and_validation_indices_are_disjoint(self) -> None:
        labels = torch.arange(10).repeat_interleave(5_000)
        dataset = TensorDataset(torch.zeros_like(labels), labels)
        base = set(base_training_set(dataset, BASE_EXAMPLES_PER_DIGIT, range(BASE_CLASSES)).indices)
        finetune = set(finetune_training_set(dataset, FINETUNE_EXAMPLES_PER_DIGIT, range(ALL_CLASSES)).indices)
        validation = set(validation_set(dataset).indices)

        self.assertEqual(len(base), 24_000)
        self.assertEqual(len(finetune), FINETUNE_EXAMPLES_PER_DIGIT * ALL_CLASSES)
        self.assertEqual(len(validation), 2_000)
        self.assertFalse(base & finetune)
        self.assertFalse(base & validation)
        self.assertFalse(finetune & validation)
