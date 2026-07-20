# FineTuneLab

A 45-minute workshop on fine-tuning a PyTorch classifier for handwritten digits. The base model learns digits 0 through 7. During the live demo, we add digits 8 and 9, freeze the first three hidden layers, and train the last two hidden layers and the output layer.

## Model architecture

| Layer | Width | During fine-tuning |
| --- | ---: | --- |
| Input | 784 | Flattened 28×28 image |
| Hidden 1 | 128 | Frozen |
| Hidden 2 | 96 | Frozen |
| Hidden 3 | 96 | Frozen |
| Hidden 4 | 64 | Trainable |
| Hidden 5 | 32 | Trainable |
| Output | 8 to 10 | Trainable |

Each hidden layer uses ReLU. The first training stage learns all five hidden layers. Fine-tuning copies the base weights, initializes two output rows for digits 8 and 9, and updates only the last two hidden layers and the output layer over 40 epochs. A checkpoint from the old two-layer architecture requires a fresh base training run.

## Rehearse before the talk

Run these commands from this directory with Docker Desktop running:

```bash
docker compose up -d --build
```

Open [FineTuneLab](http://localhost:8501). Click **Train base from scratch** to run the initial training. The first build downloads CPU-only PyTorch and the first training downloads MNIST. Compose volumes share data and checkpoints with the dashboard. Once the data is downloaded, training can run offline. The experiment uses two CPU threads and needs no GPU. To use a different browser port, set `LAB_PORT` in a project-local `.env` file.

To train the base from the terminal, run `docker compose run --rm lab python run_experiment.py base-run`. Both entry points save `artifacts/base_model.pt`, validation accuracy from epoch 0 through epoch 8, and base test accuracy.

Click **Run fine-tuning** to train, save `artifacts/latest_run.pt`, and compare the models on the selected image. For the terminal walkthrough, use the equivalent command:

```bash
docker compose run --rm lab python run_experiment.py finetune-run
```

## Present the live experiment

1. Click **Train base from scratch** and watch validation accuracy update. You can return to the curve in **Experiment results**. With an existing base checkpoint, you can start directly in **Predictions**.
2. In the **Validation gallery**, choose a true digit and click the number beneath any thumbnail. **Gallery page** browses all 200 images for that digit. The examples below show the before-and-after predictions from the earlier run with 100 training images per digit.
3. Keep the selected image open. Show `FinetuneTraining.run()` in `fine_tune_lab/finetune_training.py` and `expand_classifier()` in `fine_tune_lab/model.py`, then click **Run fine-tuning**. For a terminal walkthrough, run the command above and open **Terminal command and saved weights** to load the finished run.
4. Compare the predictions for the same validation image. Use **Show base model only** to return to the original model or open **Experiment results** for learning curves and test accuracy.

| True digit | Gallery page | Image number | Base | Fine-tuned |
| --- | --- | --- | --- | --- |
| 4 | 1 | 2 | 4 | 4 |
| 2 | 1 | 1 | 2 | 2 |
| 8 | 1 | 1 | 0 | 8 |
| 9 | 1 | 2 | 4 | 9 |

Training the base again makes earlier fine-tuning runs stale. Run `finetune-run` again to compare against the new checkpoint.

The container can be stopped with `docker compose down`. The default command preserves the data and checkpoints.

## What the experiment controls

| Stage | Data | Purpose |
| --- | --- | --- |
| Base training | 3,000 official training images per digit, 0 through 7 | Learn initial weights in eight epochs |
| Fine-tuning | 1,500 different training images per digit, 0 through 9 | Adapt the base model over 40 epochs |
| Validation gallery | 200 images per digit from a held-out slice of the official training split | Plot learning curves and inspect predictions |
| Test | Official MNIST test split | Evaluate final accuracy on separate images |

The eight existing outputs start with learned weights, and the two new outputs start with random weights. Adam updates the final two hidden layers and the output layer. The dashboard compares the base and fine-tuned models on the original digits and reports how well the fine-tuned model learned 8 and 9.

At 40 epochs, increasing the training set from 20 to 100 images per digit raised test accuracy on 8 and 9 from **73.4% to 82.6%** and lowered test accuracy on 0 through 7 from **93.2% to 92.5%**. The base scored **97.5%** on 0 through 7.

Training settings live at the top of `fine_tune_lab/base_training.py` and `fine_tune_lab/finetune_training.py`. Edit the constants there to change the number of images, epochs, or batch size. Rebuild the Docker image after editing the code.

## Presenter notes

- **Slides 1 to 3, 8 min.** Start with a handwritten 9. Explain the input pixels, hidden activations and the finite set of output classes.
- **Slides 4 to 7, 11 min.** Trace the network connections and the new outputs, show which weights are frozen, then introduce full fine-tuning, freezing layers, LoRA, QLoRA and DoRA.
- **Slide 8, 5 min.** Separate training, validation and test data. Explain why retention and adaptation need separate measurements.
- **Slides 9 and 10, 16 min.** Follow the live walkthrough above. Spend most of this time on comparing predictions and reading the curves.
- **Slide 11, 5 min.** Questions.

## Source map

- `fine_tune_lab/base_training.py` shows how `BaseTraining.run()` trains the first classifier on digits 0 through 7.
- `fine_tune_lab/finetune_training.py` shows how `FinetuneTraining.run()` expands the base, freezes its first three hidden layers, and trains the remaining layers.
- `fine_tune_lab/experiment_support.py` handles batch loading, validation progress, and final evaluation for both runs.
- `fine_tune_lab/types.py` contains the shared type aliases and record definitions.
- `run_experiment.py` parses the CLI arguments and starts the selected run.
- `fine_tune_lab/data.py` defines the partitions and reproducible batch order.
- `fine_tune_lab/model.py` defines the dense neural network and copies the pretrained weights.
- `fine_tune_lab/training.py` contains `train_classifier()` and `evaluate_classifier()`, shared by both runs.
- `fine_tune_lab/checkpoints.py` publishes checkpoints so the UI can reload a complete run.
- `app.py` runs training, displays the freeze boundary, and compares predictions and learning curves. `.streamlit/lab.css` styles the lecture interface.
- `slides/build_pdf.py` and the images beside it are the editable source for the 11-slide PDF. To rebuild locally, install ReportLab and run `python slides/build_pdf.py`.

Run the checks with `docker compose run --rm lab python -m unittest discover -s tests`.

Dataset: [MNIST, UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/683/mnist).
