"""Generate the teaching deck with ReportLab."""

from pathlib import Path

from PIL import Image, ImageOps
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
SLIDE_WIDTH = 960
SLIDE_HEIGHT = 540
INK = "#101D2A"
SUB = "#44566A"
PAPER = "#F4F2EB"
DARK = "#10202F"
LIGHT = "#EDF6F5"
TEAL = "#00776B"
MINT = "#7AE5CC"
ORANGE = "#F4AA66"
LINE = "#CDD5D1"
SLIDE_COUNT = 11
HIDDEN_WIDTHS = (128, 96, 96, 64, 32)
FROZEN_HIDDEN_LAYERS = 3


class TeachingDeck:
    def __init__(self, output_path: Path) -> None:
        self.canvas = Canvas(str(output_path), pagesize=(SLIDE_WIDTH, SLIDE_HEIGHT))
        self.canvas.setTitle("Fine-Tuning | FineTuneLab")
        self.canvas.setAuthor("FineTuneLab")

    def draw_text(self, x: float, top: float, value: str, size: int = 20, color: str = INK, font: str = "Helvetica") -> None:
        self.canvas.setFillColor(HexColor(color))
        self.canvas.setFont(font, size)
        limit = SLIDE_WIDTH - 36 if x > 500 else SLIDE_WIDTH - 54
        if x + self.canvas.stringWidth(value, font, size) > limit:
            raise ValueError(f"Text outside slide {self.canvas.getPageNumber()}: {value}")
        self.canvas.drawString(x, SLIDE_HEIGHT - top - size, value)


    def draw_rectangle(self, x: float, top: float, width: float, height: float, color: str) -> None:
        self.canvas.setFillColor(HexColor(color))
        self.canvas.rect(x, SLIDE_HEIGHT - top - height, width, height, fill=1, stroke=0)


    def draw_arrow(self, x1: float, x2: float, top: float, color: str = TEAL) -> None:
        self.canvas.setStrokeColor(HexColor(color))
        self.canvas.setLineWidth(2)
        self.canvas.line(x1, SLIDE_HEIGHT - top, x2, SLIDE_HEIGHT - top)
        self.canvas.line(x2 - 7, SLIDE_HEIGHT - top + 5, x2, SLIDE_HEIGHT - top)
        self.canvas.line(x2 - 7, SLIDE_HEIGHT - top - 5, x2, SLIDE_HEIGHT - top)


    def start_slide(self, number: int, title: str | None = None, dark: bool = False) -> None:
        self.draw_rectangle(0, 0, SLIDE_WIDTH, SLIDE_HEIGHT, DARK if dark else PAPER)
        accent = MINT if dark else TEAL
        self.draw_rectangle(56, 45, 44, 4, accent)
        self.draw_text(56, 59, "FINETUNELAB / " + ("LIVE DEMO" if 9 <= number <= 10 else "WORKSHOP"), 11,
             accent, "Helvetica-Bold")
        self.draw_text(56, 500, "Fine-tuning with handwritten digits", 10, MINT if dark else SUB)
        self.draw_text(875, 500, f"{number:02} / {SLIDE_COUNT}", 10, MINT if dark else SUB)
        if title:
            self.draw_text(56, 94, title, 40, LIGHT if dark else INK, "Helvetica-Bold")


    def finish_slide(self) -> None:
        self.canvas.showPage()


    def draw_card(self, x: float, top: float, width: float, name: str, detail: str, color: str = DARK, text_color: str = LIGHT) -> None:
        self.draw_rectangle(x, top, width, 104, color)
        self.draw_text(x + 14, top + 20, name, 24, text_color, "Helvetica-Bold")
        self.draw_text(x + 14, top + 62, detail, 14, text_color)


    def draw_explanation_rows(self, items: list[tuple[str, str]], top: int = 179, gap: int = 76) -> None:
        for left, right in items:
            self.draw_text(56, top, left, 19, TEAL, "Helvetica-Bold")
            self.draw_text(301, top, right, 18)
            self.draw_rectangle(56, top + 41, 848, 1, LINE)
            top += gap


    def draw_digit_image(self, x: float, top: float, scale: int, digit: str) -> None:
        size = scale * 8
        path = ROOT / "slides" / f"mnist-{digit}.png"
        with Image.open(path) as pixels:
            tinted = ImageOps.colorize(pixels, "#213548", MINT)
            enlarged = tinted.resize((size, size), Image.Resampling.NEAREST)
            self.canvas.drawImage(ImageReader(enlarged), x, SLIDE_HEIGHT - top - size, size, size)


    def draw_link(self, x: float, top: float, label: str, url: str) -> None:
        self.draw_text(x, top, label, 12, TEAL, "Helvetica-Bold")
        width = self.canvas.stringWidth(label, "Helvetica-Bold", 12)
        self.canvas.linkURL(url, (x, SLIDE_HEIGHT - top - 15, x + width, SLIDE_HEIGHT - top), relative=0)


    def draw_centered_text(self, x: float, top: float, value: str, size: int, color: str = INK, font: str = "Helvetica") -> None:
        self.draw_text(x - self.canvas.stringWidth(value, font, size) / 2, top, value, size, color, font)


    def draw_network_diagram(self, outputs: int = 8) -> None:
        expanded = outputs > 8
        freeze_color = "#506779"
        orange_edge = "#AD601F"
        output_layer = len(HIDDEN_WIDTHS) + 1
        last_column = 868
        first_column = 96
        step = (last_column - first_column) / output_layer
        layers = [
            ("Input", "784 pixels", 7),
            *((f"Hidden {i}", f"{width} neurons", 6) for i, width in enumerate(HIDDEN_WIDTHS, 1)),
            ("Output", f"{outputs} digit scores", outputs),
        ]
        columns = [first_column + index * step for index in range(len(layers))]
        # Each column shows a representative subset of the actual neurons.
        positions = [
            [330 + (i - (n - 1) / 2) * (20 if index == output_layer else 23) for i in range(n)]
            for index, (_, _, n) in enumerate(layers)
        ]
        first_hidden_left = columns[1] - step / 2
        boundary = columns[FROZEN_HIDDEN_LAYERS] + step / 2
        if expanded:
            self.draw_rectangle(first_hidden_left, 155, boundary - first_hidden_left - 5, 24, "#E0E8EE")
            self.draw_rectangle(boundary + 5, 155, 904 - boundary - 5, 24, "#DDEEE8")
            self.draw_centered_text((first_hidden_left + boundary - 5) / 2, 161, "Frozen", 12, freeze_color, "Helvetica-Bold")
            self.draw_centered_text((boundary + 5 + 904) / 2, 161, "Trainable", 12, TEAL, "Helvetica-Bold")
        for right in range(1, len(layers)):
            left = right - 1
            for start in positions[left]:
                for digit, stop in enumerate(positions[right]):
                    new_connection = expanded and right == output_layer and digit >= 8
                    edge_color = "#A8BCB7"
                    if expanded and right <= FROZEN_HIDDEN_LAYERS:
                        edge_color = "#ABB8C3"
                    self.canvas.setStrokeColor(HexColor(orange_edge if new_connection else edge_color))
                    self.canvas.setLineWidth(0.72 if new_connection else 0.52)
                    self.canvas.line(columns[left], SLIDE_HEIGHT - start, columns[right], SLIDE_HEIGHT - stop)
        for layer, (label, count, _) in enumerate(layers):
            x = columns[layer]
            output = layer == output_layer
            frozen = expanded and 1 <= layer <= FROZEN_HIDDEN_LAYERS
            self.draw_centered_text(x, 190, label, 17, TEAL if output else INK, "Helvetica-Bold")
            self.draw_centered_text(x, 213, count, 13, SUB)
            for digit, y in enumerate(positions[layer]):
                new_output = expanded and output and digit >= 8
                color = ORANGE if new_output else TEAL if output else "#E0E8EE" if frozen else "#DBE9E5"
                border = orange_edge if new_output else freeze_color if frozen else TEAL
                self.canvas.setFillColor(HexColor(color))
                self.canvas.setStrokeColor(HexColor(border))
                self.canvas.setLineWidth(1.1)
                self.canvas.circle(x, SLIDE_HEIGHT - y, 8.5 if output else 9, fill=1, stroke=1)
                if output:
                    self.draw_centered_text(x, y - 7, str(digit), 11, INK if new_output else LIGHT, "Helvetica-Bold")


    def draw_output_tiles(self, top: float, count: int) -> None:
        for digit in range(count):
            x = 299 + digit * 60
            self.draw_rectangle(x, top, 51, 43, TEAL if digit < 8 else ORANGE)
            self.draw_centered_text(x + 25.5, top + 6, str(digit), 23, LIGHT if digit < 8 else INK, "Helvetica-Bold")

    def draw_model_slides(self) -> None:
        self.start_slide(1, dark=True)
        self.draw_text(56, 151, "Fine-tuning", 76, LIGHT, "Helvetica-Bold")
        self.draw_text(59, 256, "Can a model learn two new digits", 29, MINT)
        self.draw_text(59, 295, "from just a few examples?", 29, MINT)
        self.draw_text(59, 403, "A Python experiment with handwritten digits", 17, LIGHT)
        self.draw_digit_image(680, 132, 27, "9")
        self.finish_slide()

        self.start_slide(2, "An image is a grid of numbers")
        self.draw_digit_image(58, 176, 25, "3")
        self.draw_arrow(288, 345, 283)
        self.draw_card(366, 232, 227, "784 values", "28 x 28 grayscale pixels")
        self.draw_arrow(613, 669, 283)
        self.draw_card(689, 232, 215, "One prediction", "The highest-scoring digit")
        self.draw_text(58, 431, "The model sees pixel intensities scaled from 0 to 1.", 21, SUB)
        self.draw_link(58, 466, "Dataset: MNIST", "https://archive.ics.uci.edu/dataset/683/mnist")
        self.finish_slide()

        self.start_slide(3, "The output layer defines the choices")
        blocks = [
            (56, 180, "Input", "784 pixel values"),
            (284, 348, "Five hidden layers", "128, 96, 96, 64, and 32 activations"),
            (682, 222, "Output", "8 digit scores"),
        ]
        for index, (x, width, label, detail) in enumerate(blocks):
            self.draw_card(x, 224, width, label, detail, TEAL if index == len(blocks) - 1 else DARK)
            if index < len(blocks) - 1:
                self.draw_arrow(x + width + 5, blocks[index + 1][0] - 6, 276)
        self.draw_text(56, 384, "The base model can choose only digits 0 through 7.", 25)
        self.draw_text(56, 427, "The hidden layers learn intermediate representations from pixels.", 19, SUB)
        self.finish_slide()

        self.start_slide(4, "Inside the digit classifier")
        self.draw_network_diagram()
        self.draw_text(56, 452, "Each line represents a weight. The diagram shows a subset of inputs and hidden neurons.", 16, SUB)
        self.finish_slide()

    def draw_adaptation_slides(self) -> None:
        self.start_slide(5, "How we teach the model 8 and 9")
        self.draw_text(56, 189, "Before fine-tuning", 21, INK, "Helvetica-Bold")
        self.draw_text(56, 219, "Eight possible answers", 15, SUB)
        self.draw_output_tiles(183, 8)
        self.draw_rectangle(56, 256, 843, 1, LINE)
        self.draw_text(56, 284, "Ready to fine-tune", 21, INK, "Helvetica-Bold")
        self.draw_text(56, 314, "Ten possible answers", 15, SUB)
        self.draw_output_tiles(278, 10)
        self.draw_text(299, 330, "0 to 7 reuse learned weights", 16, TEAL, "Helvetica-Bold")
        self.draw_text(779, 330, "8 and 9 start with", 14, INK, "Helvetica-Bold")
        self.draw_text(779, 348, "random weights", 14, INK, "Helvetica-Bold")
        self.draw_text(56, 390, "Freeze hidden layers 1 to 3. Train layers 4 and 5 and the output layer.", 21)
        self.draw_text(56, 429, "The last two hidden layers can learn new ways to combine the frozen features.", 18, SUB)
        self.finish_slide()

        self.start_slide(6, "The network with outputs for 8 and 9")
        self.draw_network_diagram(outputs=10)
        self.draw_text(56, 452, "8,618 of 130,794 parameters train (6.6%). Orange marks the two new outputs and their connections.", 16, SUB)
        self.finish_slide()

        self.start_slide(7, "Which weights should training update?")
        self.draw_explanation_rows([
            ("Full fine-tuning", "Update all weights in the model."),
            ("Freeze some layers", "In our demo, hidden layers 1 to 3 freeze and the rest train."),
            ("LoRA and adapters", "Train small additions to a frozen base. LoRA learns a low-rank update."),
            ("QLoRA", "Use a frozen 4-bit base and train LoRA adapters to save memory."),
            ("DoRA", "Learn weight magnitudes and use LoRA for direction updates."),
        ], top=157, gap=54)
        self.draw_text(56, 439, "The fraction of layers to unfreeze is a choice you validate on your task.", 16, SUB)
        self.draw_link(56, 470, "PyTorch transfer learning", "https://docs.pytorch.org/tutorials/beginner/transfer_learning_tutorial")
        self.draw_link(245, 470, "LoRA (2021)", "https://arxiv.org/abs/2106.09685")
        self.draw_link(338, 470, "QLoRA (2023)", "https://arxiv.org/abs/2305.14314")
        self.draw_link(442, 470, "DoRA (2024)", "https://arxiv.org/abs/2402.09353")
        self.draw_link(543, 470, "Hugging Face PEFT", "https://huggingface.co/docs/peft/en/methods/overview")
        self.finish_slide()

        self.start_slide(8, "How do we know what the model learned?")
        self.draw_explanation_rows([
            ("During training", "Track each model on the same validation images after every epoch."),
            ("After training", "Measure accuracy on the untouched MNIST test split."),
            ("Original digits 0 to 7", "Compare against the base model to measure what it retained."),
            ("New digits 8 and 9", "Measure how well the fine-tuned model learned them."),
        ], top=172, gap=70)
        self.finish_slide()

    def draw_demo_slides(self) -> None:
        self.start_slide(9, "Try the base model in the browser", dark=True)
        self.draw_digit_image(62, 192, 25, "9")
        self.draw_text(323, 191, "1. Click Train base from scratch.", 25, LIGHT)
        self.draw_text(323, 250, "2. Watch the validation accuracy rise.", 25, LIGHT)
        self.draw_text(323, 309, "3. Try digit 4, image 2, or digit 2, image 1.", 25, LIGHT)
        self.draw_text(323, 368, "4. Select digit 9, image 2, and keep it open.", 25, LIGHT)
        self.draw_text(62, 449, "The base model can choose only digits 0 through 7.", 20, MINT)
        self.finish_slide()

        self.start_slide(10, "What the fine-tuning code does", dark=True)
        self.draw_card(56, 177, 244, "Load the base", "Read base_model.pt", "#1C3548")
        self.draw_arrow(310, 342, 230, MINT)
        self.draw_card(354, 177, 245, "Add two outputs", "Keep 0 to 7 and add 8 and 9", "#1C3548")
        self.draw_arrow(610, 642, 230, MINT)
        self.draw_card(654, 177, 250, "Freeze and train", "Train layers 4 and 5 and the output", "#1C3548")
        for i, (label, line) in enumerate([
            ("Load", "base_model, base_checkpoint = load_trained_base()"),
            ("Expand", "finetuned_model = expand_classifier(base_model)"),
            ("Freeze", "finetuned_model.freeze_early_layers()"),
        ]):
            y = 311 + i * 38
            self.draw_text(56, y, label, 15, MINT, "Helvetica-Bold")
            self.draw_text(140, y, line, 14, LIGHT, "Courier")
        self.draw_text(56, 434, "The last two hidden layers and the output layer update over 40 epochs.", 17, MINT)
        self.finish_slide()

        self.start_slide(11, dark=True)
        self.draw_text(56, 179, "Questions?", 92, LIGHT, "Helvetica-Bold")
        self.draw_text(60, 312, "What would you freeze if the model had a billion weights?", 24, MINT)
        self.finish_slide()

    def build(self) -> None:
        self.draw_model_slides()
        self.draw_adaptation_slides()
        self.draw_demo_slides()
        self.canvas.save()


if __name__ == "__main__":
    TeachingDeck(ROOT / "Fine Tuning.pdf").build()
