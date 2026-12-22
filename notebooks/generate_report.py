"""Generate a measurement PDF using the existing data-processing classes."""

import argparse
from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
import tempfile
import warnings

from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.transforms import Bbox
import numpy as np
import pandas as pd

if __package__:
    from .data_processing import DataProcessing, ImportDataSet, ProcessDataSet
else:
    from data_processing import DataProcessing, ImportDataSet, ProcessDataSet


PROJECT_ROOT = Path(__file__).resolve().parent.parent
A4_FIGSIZE = (210 / 25.4, 297 / 25.4)
A4_LANDSCAPE_FIGSIZE = (A4_FIGSIZE[1], A4_FIGSIZE[0])


@dataclass(frozen=True)
class ReplicateResult:
    concentration: float
    replicate: int
    sample_rate: int
    points: int
    start: float
    peak: float
    end: float
    change: float


class MeasurementReport:
    """Load, validate, process, and render one combined measurement report."""

    def __init__(
        self,
        data_dir: str | Path = PROJECT_ROOT / "data",
        output_file: str | Path = PROJECT_ROOT / "reports" / "measurement_report.pdf",
        title: str = "Measurement Report",
    ):
        self.data_dir = Path(data_dir).resolve()
        self.output_file = Path(output_file).resolve()
        if self.output_file.suffix.lower() != ".pdf":
            raise ValueError("The output file must have a .pdf extension")
        self.title = title
        self.results: list[ReplicateResult] = []
        self.reference: pd.DataFrame | None = None
        self.reference_note = ""
        self.page_count = 0

    def load_data(self) -> None:
        """Validate source CSVs before the importer can discard invalid rows."""
        if not self.data_dir.is_dir():
            raise FileNotFoundError(f"Data directory does not exist: {self.data_dir}")
        csv_files = sorted(self.data_dir.glob("c*.csv"))
        if not csv_files:
            raise FileNotFoundError(f"No measurement CSVs found in {self.data_dir}")
        for csv_file in csv_files:
            metadata = pd.read_csv(csv_file, header=None, nrows=3)
            if metadata.shape != (3, 2):
                raise ValueError(f"Expected three metadata rows in {csv_file}")
            if list(metadata.iloc[:, 0]) != ["concentration", "replicate", "sample_rate"]:
                raise ValueError(f"Invalid metadata labels in {csv_file}")
            values = pd.to_numeric(metadata.iloc[:, 1], errors="raise").to_numpy(dtype=float)
            if not np.isfinite(values).all():
                raise ValueError(f"Non-finite metadata in {csv_file}")
            for label, value in zip(("replicate", "sample_rate"), values[1:]):
                if value <= 0 or not value.is_integer():
                    raise ValueError(f"{label} must be a positive integer in {csv_file}")
            frame = pd.read_csv(csv_file, skiprows=9)
            if frame.empty or frame.shape[1] != 2:
                raise ValueError(f"Expected two non-empty measurement columns in {csv_file}")
            samples = frame.apply(pd.to_numeric, errors="raise").to_numpy(dtype=float)
            if not np.isfinite(samples).all():
                raise ValueError(f"Non-finite measurement values in {csv_file}")
        self.input_data_set = ImportDataSet(self.data_dir).input_data_set
        for concentration, replicates in self.input_data_set.items():
            for replicate, data in replicates.items():
                x = data["x"]
                rate = data["sample_rate"]
                # The supplied processor indexes windows by time * sample rate.
                expected_time = np.arange(len(x)) / rate
                if not np.allclose(x, expected_time, rtol=0, atol=0.001):
                    raise ValueError(
                        f"Concentration {concentration}, replicate {replicate}: "
                        "time must start at zero and follow the sample rate"
                    )
                processor = DataProcessing(data)
                for region, coordinates in processor.x_coord.items():
                    left = coordinates["l"]["index"]
                    right = coordinates["r"]["index"]
                    if left < 0 or right <= left or right > len(x):
                        raise ValueError(
                            f"Concentration {concentration}, replicate {replicate}: "
                            f"incomplete {region} extraction window"
                        )

    def process_data(self) -> None:
        """Reuse end-minus-start extraction and population standard deviation."""
        self.processor = ProcessDataSet(self.input_data_set)
        for concentration, result in self.processor.output_data_set.items():
            if not np.isfinite([result["value"], result["std"]]).all():
                raise ValueError(f"Non-finite aggregate result for concentration {concentration}")
        self.results = []
        for concentration, replicates in sorted(self.input_data_set.items()):
            for replicate, data in sorted(replicates.items()):
                extraction = DataProcessing(data)
                start, peak, end = extraction.filter_data_points()
                change = self.processor.extracted_data[concentration][replicate]
                if not np.isfinite([start, peak, end, change]).all():
                    raise ValueError(
                        f"Non-finite result for concentration {concentration}, "
                        f"replicate {replicate}"
                    )
                self.results.append(ReplicateResult(
                    concentration, replicate, data["sample_rate"], len(data["x"]),
                    float(start), float(peak), float(end), change,
                ))

    def load_reference(self) -> None:
        """Load the optional reference from the selected data directory."""
        reference_file = self.data_dir / "_concentration_curve.csv"
        self.reference = None
        self.reference_note = ""
        if not reference_file.exists():
            self.reference_note = (
                "Reference curve unavailable: _concentration_curve.csv is missing. "
                "Reference comparison omitted."
            )
            warnings.warn(self.reference_note, UserWarning, stacklevel=2)
            return
        frame = pd.read_csv(reference_file)
        if frame.empty or frame.shape[1] != 2:
            raise ValueError(f"Expected two non-empty reference columns in {reference_file}")
        frame = frame.apply(pd.to_numeric, errors="raise")
        if not np.isfinite(frame.to_numpy(dtype=float)).all():
            raise ValueError(f"Non-finite reference values in {reference_file}")
        self.reference = frame.sort_values(frame.columns[0])

    def _save_page(self, pdf: PdfPages, figure: Figure) -> None:
        self.page_count += 1
        figure.text(0.95, 0.025, f"Page {self.page_count}", ha="right", fontsize=9)
        pdf.savefig(figure)
        figure.clear()

    def _rotate_plot_to_portrait(self, figure: Figure) -> Figure:
        canvas = FigureCanvasAgg(figure)
        canvas.draw()
        rotated_image = np.rot90(np.asarray(canvas.buffer_rgba()), k=1)

        page = Figure(figsize=A4_FIGSIZE)
        axes = page.add_axes((0.05, 0.06, 0.90, 0.90))
        axes.imshow(rotated_image, interpolation="none")
        axes.set_axis_off()
        return page

    def add_summary(self, pdf: PdfPages) -> None:
        figure = Figure(figsize=A4_FIGSIZE)
        figure.text(0.08, 0.92, self.title, fontsize=24, weight="bold")
        rates = sorted({result.sample_rate for result in self.results})
        lines = [
            f"Generated: {datetime.now().astimezone().isoformat(timespec='seconds')}",
            f"Concentrations: {len(self.processor.output_data_set)}",
            f"Measurements / replicates: {len(self.results)}",
            f"Sample rates [Hz]: {', '.join(str(rate) for rate in rates)}",
            "",
            "Processing method",
            "Start: mean over [0.5, 1.0) seconds",
            "Peak: mean over [7.5, 8.0) seconds",
            "End: mean over [9.5, 10.0) seconds",
            "Signal change = filtered end - filtered start",
            "Concentration results = mean across replicate signal changes",
            "Error bars = population standard deviation (ddof=0)",
            "Peak values are descriptive and do not enter the signal change.",
            "",
            "Concentration and signal units: arbitrary units [a.u.]",
            "No pass/fail criteria applied.",
            "",
            self.reference_note or "Reference curve: _concentration_curve.csv",
        ]
        figure.text(0.08, 0.84, "\n".join(lines), fontsize=11, va="top", linespacing=1.7)
        figure.text(0.08, 0.16, f"Source directory:\n{self.data_dir}", fontsize=9, wrap=True)
        self._save_page(pdf, figure)

    def _add_table(
        self, pdf: PdfPages, title: str, columns: list[str], rows: list[list[str]],
    ) -> None:
        rows_per_page = 22
        for offset in range(0, len(rows), rows_per_page):
            figure = Figure(figsize=A4_FIGSIZE)
            figure.suptitle(title, fontsize=17, y=0.94)
            axes = figure.add_axes((0.05, 0.10, 0.90, 0.78))
            axes.set_axis_off()
            chunk = rows[offset:offset + rows_per_page]
            table = axes.table(
                cellText=chunk, colLabels=columns, cellLoc="center",
                bbox=Bbox.from_bounds(
                    0, 1 - (len(chunk) + 1) / 24, 1, (len(chunk) + 1) / 24,
                ),
            )
            table.auto_set_font_size(False)
            table.set_fontsize(9)
            for column in range(len(columns)):
                table[(0, column)].set_facecolor("#dce8f0")
                table[(0, column)].set_text_props(weight="bold")
            self._save_page(pdf, figure)

    def add_results_table(self, pdf: PdfPages) -> None:
        rows = [
            [
                f"{concentration:g}", str(len(self.input_data_set[concentration])),
                f"{data['value']:.4f}", f"{data['std']:.4f}",
            ]
            for concentration, data in sorted(self.processor.output_data_set.items())
        ]
        self._add_table(
            pdf, "Results by concentration",
            ["Concentration\n[a.u.]", "Replicates", "Mean change\n[a.u.]", "Population SD\n[a.u.]"],
            rows,
        )

    def add_signal_plot(self, pdf: PdfPages, compare_reference: bool = False) -> None:
        figure = Figure(figsize=A4_LANDSCAPE_FIGSIZE, dpi=600)
        axes = figure.add_subplot(111)
        concentrations = sorted(self.processor.output_data_set)
        values = [self.processor.output_data_set[c]["value"] for c in concentrations]
        deviations = [self.processor.output_data_set[c]["std"] for c in concentrations]
        axes.errorbar(
            concentrations, values, yerr=deviations, fmt="o-", capsize=5,
            color="darkgreen", label="Measured mean +/- population SD",
        )
        if compare_reference:
            if self.reference is None:
                raise ValueError("No reference curve loaded")
            axes.plot(
                self.reference.iloc[:, 0], self.reference.iloc[:, 1],
                color="blue", label="Reference curve",
            )
        axes.set(
            xlabel="Concentration [a.u.]", ylabel="Signal change [a.u.]",
            title="Reference comparison" if compare_reference else "Processed measurements",
        )
        axes.grid(True, alpha=0.3)
        axes.legend()
        figure.subplots_adjust(left=0.13, right=0.94, bottom=0.14, top=0.88)
        self._save_page(pdf, self._rotate_plot_to_portrait(figure))

    def add_raw_plots(self, pdf: PdfPages) -> None:
        for concentration, replicates in sorted(self.input_data_set.items()):
            items = sorted(replicates.items())
            for offset in range(0, len(items), 3):
                figure = Figure(figsize=A4_FIGSIZE)
                figure.suptitle(f"Raw measurements: concentration {concentration:g} [a.u.]", y=0.96)
                chunk = items[offset:offset + 3]
                for index, (replicate, data) in enumerate(chunk, start=1):
                    axes = figure.add_subplot(len(chunk), 1, index)
                    axes.plot(data["x"], data["y"], linewidth=1, label="Raw signal")
                    extraction = DataProcessing(data)
                    filtered = extraction.filter_data_points()
                    for (region, coordinates), value, color in zip(
                        extraction.x_coord.items(), filtered, ("red", "green", "blue"),
                    ):
                        axes.axvspan(
                            coordinates["l"]["value"], coordinates["r"]["value"],
                            color=color, alpha=0.15,
                        )
                        axes.scatter(
                            coordinates["c"]["value"], value, color=color,
                            label=f"{region.capitalize()} mean", zorder=3,
                        )
                    axes.set(
                        title=f"Replicate {replicate} | {data['sample_rate']} Hz",
                        xlabel="Time [s]", ylabel="Signal [a.u.]",
                        xlim=(data["x"][0], data["x"][-1]),
                    )
                    axes.legend(fontsize=8, loc="best")
                    axes.grid(True, alpha=0.3)
                figure.tight_layout(rect=(0.03, 0.05, 0.97, 0.93))
                self._save_page(pdf, figure)

    def add_replicate_table(self, pdf: PdfPages) -> None:
        rows = [
            [
                f"{result.concentration:g}", str(result.replicate),
                str(result.points), f"{result.start:.4f}", f"{result.peak:.4f}",
                f"{result.end:.4f}", f"{result.change:.4f}",
            ]
            for result in self.results
        ]
        self._add_table(
            pdf, "Per-replicate extraction (signals in [a.u.])",
            ["Conc.\n[a.u.]", "Replicate", "Points", "Start", "Peak", "End", "Change"],
            rows,
        )

    def generate(self) -> Path:
        """Generate atomically, preserving an existing PDF if generation fails."""
        self.load_data()
        self.process_data()
        self.load_reference()
        self.page_count = 0
        try:
            self.output_file.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                dir=self.output_file.parent, suffix=".pdf", delete=False,
            ) as temporary:
                temporary_file = Path(temporary.name)
        except PermissionError as exc:
            raise PermissionError(
                f"Cannot create the report in {self.output_file.parent}. "
                "Check folder write permissions or select another --output path."
            ) from exc
        try:
            with PdfPages(temporary_file, metadata={
                "Title": self.title,
                "Subject": "Measurement extraction and concentration comparison",
                "Creator": "MeasurementReport",
            }) as pdf:
                self.add_summary(pdf)
                self.add_results_table(pdf)
                self.add_signal_plot(pdf)
                self.add_raw_plots(pdf)
                self.add_replicate_table(pdf)
                if self.reference is not None:
                    self.add_signal_plot(pdf, compare_reference=True)
            os.replace(temporary_file, self.output_file)
        except PermissionError as exc:
            raise PermissionError(
                f"Cannot save the report to {self.output_file}. "
                "Check write permissions and close any PDF viewer using this file, "
                "or select another --output path."
            ) from exc
        finally:
            temporary_file.unlink(missing_ok=True)
        return self.output_file


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=PROJECT_ROOT / "data")
    parser.add_argument(
        "--output", type=Path, default=PROJECT_ROOT / "reports" / "measurement_report.pdf",
    )
    parser.add_argument("--title", default="Measurement Report")
    args = parser.parse_args()
    report = MeasurementReport(args.data_dir, args.output, args.title)
    output = report.generate()
    print(f"Generated {output} ({report.page_count} pages)")


if __name__ == "__main__":
    main()