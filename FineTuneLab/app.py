"""Run and inspect the FineTuneLab experiment from the browser."""

import json
import subprocess
import sys
from collections import deque
from collections.abc import Callable, Sequence
from pathlib import Path
from threading import Lock
from typing import cast

import altair as alt
import pandas as pd
import streamlit as st
import torch
from PIL import Image
from streamlit.delta_generator import DeltaGenerator
from streamlit.elements.lib.mutable_status_container import StatusContainer

from fine_tune_lab.base_training import BASE_EPOCHS
from fine_tune_lab.checkpoints import (
    BASE_CHECKPOINT_PATH, FINETUNE_CHECKPOINT_PATH, FINETUNE_METHOD,
    is_current_model, load_base_checkpoint, load_finetune_checkpoint, restore_model,
)
from fine_tune_lab.data import VALIDATION_EXAMPLES_PER_DIGIT, load_mnist, validation_set
from fine_tune_lab.finetune_training import FINETUNE_EPOCHS
from fine_tune_lab.model import (
    ALL_CLASSES, BASE_CLASSES, FROZEN_HIDDEN_LAYERS, HIDDEN_WIDTHS, DigitClassifier,
)
from fine_tune_lab.training import require_accuracy
from fine_tune_lab.types import (
    AccuracyColumn, BaseCheckpoint, EpochMetrics,
    FinetuneCheckpoint, ModelName, TrainingCommand,
)

CHART_DATA = alt.NamedData(name="observations")
FINETUNE_COMMAND = "docker compose run --rm lab python run_experiment.py finetune-run"
IMAGES_PER_PAGE = 8
# Page-one selections verified against the default rehearsal run.
DEMO_IMAGES = {4: 2, 9: 2}
MODEL_COLORS: dict[ModelName, str] = {"Base": "#4e667b", "Fine-tuned": "#007866"}


@st.cache_resource
def training_lock() -> Lock:
    return Lock()


@st.cache_resource
def load_gallery() -> torch.Tensor:
    dataset = load_mnist(train=True)
    validation = validation_set(dataset)
    images, _ = dataset.tensors
    return images[validation.indices].reshape(ALL_CLASSES, VALIDATION_EXAMPLES_PER_DIGIT, 28, 28)


@st.cache_resource(max_entries=4)
def get_checkpoint[Checkpoint](path: Path, version: int, _load: Callable[[Path], Checkpoint]) -> Checkpoint:
    return _load(path)


def checkpoint_snapshot[Checkpoint](path: Path, load: Callable[[Path], Checkpoint]) -> tuple[int | None, Checkpoint | None]:
    # The modification timestamp invalidates the cache after a new checkpoint is saved.
    try:
        version = path.stat().st_mtime_ns
        return version, get_checkpoint(path, version, load)
    except FileNotFoundError:
        return None, None


def is_current_run(run: FinetuneCheckpoint, base: BaseCheckpoint) -> bool:
    return (
        run.get("base_id") == base.get("id")
        and run.get("adaptation_method") == FINETUNE_METHOD
        and "Base" in run["models"]
        and "Fine-tuned" in run["models"]
        and is_current_model(run["models"]["Fine-tuned"]["weights"], ALL_CLASSES)
    )


@st.cache_resource(max_entries=8)
def get_model(path: Path, version: int, name: ModelName = "Base") -> DigitClassifier:
    if path == BASE_CHECKPOINT_PATH:
        weights = get_checkpoint(path, version, load_base_checkpoint)["weights"]
    else:
        weights = get_checkpoint(path, version, load_finetune_checkpoint)["models"][name]["weights"]
    return restore_model(weights)


def render_chart(chart: alt.Chart, frame: pd.DataFrame) -> None:
    # A stable dataset name lets Vega replace the rows during Streamlit reruns.
    spec = chart.configure_view(strokeOpacity=0).to_dict()
    spec["datasets"] = {CHART_DATA.name: frame}
    st.vega_lite_chart(spec=spec, use_container_width=True)


def accuracy_chart(history: Sequence[EpochMetrics], group: AccuracyColumn = "accuracy") -> None:
    frame = pd.DataFrame(history).rename(columns={group: "Accuracy"})
    axis_title = "Validation accuracy on 8 and 9" if group == "new" else "Accuracy"
    chart = alt.Chart(CHART_DATA).mark_line(point=True, strokeWidth=2.5, color="#007866").encode(
        x=alt.X("epoch:Q", title="Epoch", axis=alt.Axis(format="d", tickMinStep=1)),
        y=alt.Y("Accuracy:Q", title=axis_title, scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%")),
        tooltip=["epoch:Q", alt.Tooltip("Accuracy:Q", format=".1%")],
    ).properties(height=215)
    render_chart(chart, frame)


def stream_training_progress(
    command: TrainingCommand,
    status: StatusContainer,
    progress_bar: DeltaGenerator,
    chart_area: DeltaGenerator,
) -> bool:
    is_base_run = command == "base-run"
    epochs = BASE_EPOCHS if is_base_run else FINETUNE_EPOCHS
    accuracy_column: AccuracyColumn = "accuracy" if is_base_run else "new"
    history: list[EpochMetrics] = []
    recent_output: deque[str] = deque(maxlen=8)
    with subprocess.Popen(
        [sys.executable, "-u", "run_experiment.py", command, "--progress-json"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    ) as process:
        assert process.stdout is not None
        for line in process.stdout:
            if not line.startswith("PROGRESS "):
                if line.strip():
                    recent_output.append(line.strip())
                continue

            # The CLI prefixes structured epoch messages so they can share stdout with logs.
            metrics = cast(EpochMetrics, json.loads(line.removeprefix("PROGRESS ")))
            history.append(metrics)
            epoch = metrics["epoch"]
            model_name = "Base" if is_base_run else "Fine-tuned"
            progress_bar.progress(epoch / epochs)
            status.update(label=f"{model_name} · epoch {epoch} of {epochs}")
            with chart_area:
                accuracy_chart(history, accuracy_column)

        if process.wait() != 0:
            status.update(label="Training stopped", state="error")
            st.code("\n".join(recent_output))
            return False

    status.update(label="Training complete. Weights saved.", state="complete", expanded=False)
    return True


def train_in_browser(command: TrainingCommand) -> bool:
    lock = training_lock()
    if not lock.acquire(blocking=False):
        st.warning("Another browser session is training. Try again when it finishes.")
        return False

    try:
        label = "Preparing MNIST and the base model..." if command == "base-run" else "Loading the base weights..."
        with st.status(label, expanded=True) as status:
            return stream_training_progress(command, status, st.progress(0), st.empty())
    except OSError as error:
        st.error(f"Could not start the training process: {error}")
        return False
    finally:
        lock.release()


def show_architecture() -> None:
    layers = [(f"Hidden {i}", str(width), "freeze" if i <= FROZEN_HIDDEN_LAYERS else "train")
              for i, width in enumerate(HIDDEN_WIDTHS, 1)]
    layers = [("Input", "784", "input"), *layers, ("Output", "8 → 10", "train")]
    meanings = {"input": "Pixels", "freeze": "Frozen", "train": "Trainable"}
    cells = "".join(
        f'<li class="layer {kind}"><span class="layer-name">{name}</span>'
        f'<strong>{size}</strong><span class="layer-state">{meanings[kind]}</span></li>'
        for name, size, kind in layers
    )
    st.html(f"""
    <section class="architecture" aria-labelledby="architecture-title">
      <div class="architecture-heading">
        <h2 id="architecture-title">What changes during fine-tuning?</h2>
        <p>The base run trains all five hidden layers. Fine-tuning holds the first three fixed.</p>
      </div>
      <ol class="architecture-layers">{cells}</ol>
    </section>
    """)


@torch.inference_mode()
def predict(model: DigitClassifier, image: torch.Tensor) -> list[float]:
    # Match training's pixel scaling, then turn the logits into scores for the chart.
    return cast(list[float], model(image.unsqueeze(0).float() / 255).softmax(dim=1).squeeze(0).tolist())


def display_image(image: torch.Tensor, size: int) -> Image.Image:
    return Image.fromarray(image.numpy()).resize((size, size), Image.Resampling.NEAREST)


def prediction_panel(name: str, scores: list[float], digit: int) -> None:
    predicted = max(range(len(scores)), key=scores.__getitem__)
    st.markdown(f"**{name}**")
    st.metric("Predicted digit", predicted)
    if digit >= len(scores):
        st.caption(f"Digit {digit} is outside this model's 0 to 7 output labels.")
    elif predicted == digit:
        st.caption("Correct prediction")
    else:
        st.caption(f"Incorrect prediction · Actual digit {digit}")
    st.caption(f"Model score · {scores[predicted]:.0%}")


def score_chart(predictions: dict[ModelName, list[float]]) -> None:
    frame = pd.DataFrame([
        {"Digit": str(digit), "Score": score, "Model": name}
        for name, scores in predictions.items()
        for digit, score in enumerate(scores)
    ])
    chart = alt.Chart(CHART_DATA).mark_bar(cornerRadiusEnd=3).encode(
        x=alt.X("Digit:N", sort=[str(i) for i in range(ALL_CLASSES)], axis=alt.Axis(labelAngle=0)),
        xOffset="Model:N",
        y=alt.Y("Score:Q", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format="%")),
        color=alt.Color("Model:N", scale=alt.Scale(domain=list(MODEL_COLORS), range=list(MODEL_COLORS.values())),
                        legend=alt.Legend(title=None)),
        tooltip=["Model:N", "Digit:N", alt.Tooltip("Score:Q", format=".1%")],
    ).properties(height=176)
    render_chart(chart, frame)


def validation_gallery() -> tuple[int, int, torch.Tensor]:
    st.subheader("Validation gallery")
    st.caption(f"Choose from {VALIDATION_EXAMPLES_PER_DIGIT} held-out images per digit.")
    digit = st.radio(
        "True digit", range(ALL_CLASSES), index=4, horizontal=True, key="gallery_digit",
        on_change=st.session_state.update, args=({"gallery_page": 1},),
    )
    selected_key = f"selected_image_{digit}"
    last_page = (VALIDATION_EXAMPLES_PER_DIGIT + IMAGES_PER_PAGE - 1) // IMAGES_PER_PAGE
    page = st.number_input("Gallery page", min_value=1, max_value=last_page, key="gallery_page", step=1)
    start = (page - 1) * IMAGES_PER_PAGE
    stop = min(start + IMAGES_PER_PAGE, VALIDATION_EXAMPLES_PER_DIGIT)
    images = load_gallery()[digit]
    selected = st.session_state.get(selected_key, DEMO_IMAGES.get(digit, 1))
    if not start < selected <= stop:
        selected = start + 1
        st.session_state[selected_key] = selected

    for index, column in zip(range(start, stop), st.columns(IMAGES_PER_PAGE)):
        with column:
            st.image(display_image(images[index], 64))
            st.button(
                str(index + 1), key=f"pick_{digit}_{index}", use_container_width=True,
                type="primary" if index + 1 == selected else "secondary",
                on_click=st.session_state.update, args=({selected_key: index + 1},),
            )
    st.caption(f"Selected image {selected} of {VALIDATION_EXAMPLES_PER_DIGIT} · True label {digit}")
    return digit, selected, images[selected - 1]


def show_predictions(base_version: int, run_version: int | None) -> None:
    with st.container(border=True, key="gallery"):
        digit, selected, pixels = validation_gallery()

    with st.container(border=True, key="comparison"):
        st.subheader("Compare on the same image" if run_version else "Inspect the base model")
        image_panel, *panels = st.columns([1.1, 1.4, 1.4] if run_version else [1.1, 2.7])
        with image_panel:
            st.markdown(f"**Actual digit {digit}**")
            st.image(display_image(pixels, 128))
            st.caption(f"Validation image {selected}")
        predictions: dict[ModelName, list[float]] = {"Base": predict(get_model(BASE_CHECKPOINT_PATH, base_version), pixels)}
        if run_version is not None:
            model = get_model(FINETUNE_CHECKPOINT_PATH, run_version, "Fine-tuned")
            predictions["Fine-tuned"] = predict(model, pixels)
        for (name, scores), panel in zip(predictions.items(), panels):
            with panel:
                prediction_panel(name, scores, digit)
        with st.expander("View scores for every digit", expanded=False):
            score_chart(predictions)


def show_test_accuracy(run: FinetuneCheckpoint) -> None:
    st.subheader("Held-out test accuracy")
    model_results = run["models"]
    metrics = st.columns(3)
    with metrics[0]:
        st.metric("Base · digits 0 to 7", f"{require_accuracy(model_results['Base']['test']['old']):.1%}")
    with metrics[1]:
        st.metric("Fine-tuned · digits 0 to 7", f"{require_accuracy(model_results['Fine-tuned']['test']['old']):.1%}")
    with metrics[2]:
        new_accuracy = model_results["Fine-tuned"]["test"]["new"]
        st.metric("Fine-tuned · digits 8 and 9", f"{require_accuracy(new_accuracy):.1%}")
    rows = []
    for name in MODEL_COLORS:
        scores = model_results[name]["test"]
        rows.append({
            "Model": name,
            "Digits 0 to 7": f"{require_accuracy(scores['old']):.1%}",
            "Digits 8 and 9": f"{scores['new']:.1%}" if scores["new"] is not None else "N/A",
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)


def show_finetune_training_graph(run: FinetuneCheckpoint) -> None:
    st.subheader("Fine-tuned model training")
    accuracy_chart(run["history"], "new")


def show_results(base: BaseCheckpoint, run: FinetuneCheckpoint | None) -> None:
    if run is None:
        st.info("Run fine-tuning to see how the model performs on the held-out test set.")
    else:
        show_test_accuracy(run)
        show_finetune_training_graph(run)

    if "history" in base:
        with st.expander("Base model training", expanded=run is None):
            if "test" in base:
                accuracy = require_accuracy(base["test"]["old"])
                st.metric("Base test accuracy · digits 0 to 7", f"{accuracy:.1%}")
            st.caption("Validation on digits 0 to 7. Epoch 0 shows the random initialization.")
            accuracy_chart(base["history"])


def show_controls(base_ready: bool) -> tuple[bool, bool, bool]:
    base_step, fine_step = st.columns(2)
    with base_step:
        with st.container(border=True, key="base_step"):
            st.markdown("**Base model · digits 0 to 7**")
            st.caption(f"{'Checkpoint ready' if base_ready else 'No compatible checkpoint'} · {BASE_EPOCHS} epochs")
            train_pressed = st.button(
                "Train base from scratch", key="train_base", type="secondary" if base_ready else "primary",
            )
    with fine_step:
        with st.container(border=True, key="fine_step"):
            st.markdown("**Fine-tuning · add digits 8 and 9**")
            st.caption(f"{FROZEN_HIDDEN_LAYERS} frozen layers · {FINETUNE_EPOCHS} epochs")
            fine_pressed = st.button("Run fine-tuning", key="run_finetune", type="primary", disabled=not base_ready)
    with st.expander("Terminal command and saved weights"):
        st.code(FINETUNE_COMMAND, language="bash", wrap_lines=True)
        load_pressed = st.button("Load fine-tuned weights", key="load_finetuned", disabled=not base_ready)
    return train_pressed, fine_pressed, load_pressed


def show_page_header() -> None:
    st.set_page_config(page_title="FineTuneLab", page_icon="✎", layout="wide", initial_sidebar_state="collapsed")
    stylesheet = (Path(__file__).parent / ".streamlit" / "lab.css").read_text(encoding="utf-8-sig")
    st.html(f"<style>{stylesheet}</style>")
    st.html("""
    <header class="lab-hero">
      <div>
        <span class="lab-context">MNIST / FINE-TUNING LAB</span>
        <h1>Teach the model 8 and 9.</h1>
        <p>Start with a network that knows 0 to 7. Then adapt it on just a few new examples.</p>
      </div>
      <div class="hero-digits" aria-hidden="true"><span>8</span><span>9</span></div>
    </header>
    """)


def show_training_notice() -> None:
    notice = st.session_state.pop("training_notice", None)
    if notice:
        st.success(notice)


def select_prediction_run(run_version: int | None) -> int | None:
    if run_version is None:
        return None
    show_finetuned = st.session_state.get("show_finetuned", False)
    if show_finetuned and st.button("Show base model only", key="show_base"):
        st.session_state.show_finetuned = False
        return None
    if not show_finetuned and st.button("Show saved comparison", key="show_comparison"):
        st.session_state.show_finetuned = True
        return run_version
    return run_version if show_finetuned else None


def show_experiment(
    base_version: int,
    base: BaseCheckpoint,
    run_version: int | None,
    run: FinetuneCheckpoint | None,
) -> None:
    prediction_run_version = select_prediction_run(run_version)
    predictions, results = st.tabs(["Predictions", "Experiment results"])
    with predictions:
        show_predictions(base_version, prediction_run_version)
    with results:
        show_results(base, run)


def main() -> None:
    show_page_header()
    base_version, base = checkpoint_snapshot(BASE_CHECKPOINT_PATH, load_base_checkpoint)
    base_ready = base is not None and is_current_model(base.get("weights"), BASE_CLASSES)
    train_base_clicked, finetune_clicked, load_saved_clicked = show_controls(base_ready)

    if train_base_clicked and train_in_browser("base-run"):
        st.session_state.show_finetuned = False
        st.session_state.training_notice = "Base weights saved to artifacts/base_model.pt."
        st.rerun()
    show_training_notice()

    if base_ready and finetune_clicked and train_in_browser("finetune-run"):
        st.session_state.show_finetuned = True
        st.success("Fine-tuned weights saved to artifacts/latest_run.pt.")

    show_architecture()
    if not base_ready or base is None or base_version is None:
        if base is not None:
            st.info("The saved checkpoint uses an older architecture. Train the new base model to begin.")
        else:
            st.info("Train the base model to unlock the gallery and fine-tuning.")
        return

    run_version, run = checkpoint_snapshot(FINETUNE_CHECKPOINT_PATH, load_finetune_checkpoint)
    # A fresh base run invalidates any fine-tuning results from the previous base.
    if run is not None and not is_current_run(run, base):
        run_version, run = None, None
    if load_saved_clicked:
        st.session_state.show_finetuned = run is not None
        if run is None:
            st.warning("Run fine-tuning for this base model to create compatible weights.")
    show_experiment(base_version, base, run_version, run)


if __name__ == "__main__":
    main()
