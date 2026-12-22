import csv
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import DEFAULT, patch

from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
import numpy as np

from notebooks.generate_report import MeasurementReport


class MeasurementReportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.data_dir = self.root / "data"
        self.data_dir.mkdir()
        self.output = self.root / "reports" / "report.pdf"
        for concentration in (0, 25):
            for replicate in (1, 2):
                self.write_measurement(concentration, replicate)
        (self.data_dir / "_concentration_curve.csv").write_text(
            "Concentration,Signal [a.u.]\n0,1.5\n25,26.5\n", encoding="ascii",
        )

    def write_measurement(self, concentration, replicate, *, rate=10, samples=101):
        path = self.data_dir / f"c{concentration:.2f}_r{replicate}.csv"
        with path.open("w", newline="", encoding="ascii") as stream:
            writer = csv.writer(stream)
            writer.writerows([
                ["concentration", concentration], ["replicate", replicate],
                ["sample_rate", rate], ["y_start", 1], ["y_peak", 5],
                ["y_end", 1 + concentration + replicate], ["noise_level", 0],
                ["y_error", 0], [], ["Time [s]", "Signal [a.u.]"],
            ])
            for index in range(samples):
                time = index / 10
                value = 1 if time < 1 else 5 if time < 8 else 1 + concentration + replicate
                writer.writerow([time, value])
        return path

    def report(self):
        return MeasurementReport(self.data_dir, self.output)

    def test_rotated_plot_orientation_is_readable_from_the_right(self):
        landscape = Figure(figsize=(2, 1), dpi=20)
        axes = landscape.add_axes((0, 0, 1, 1))
        axes.set(xlim=(0, 1), ylim=(0, 1))
        axes.set_axis_off()
        axes.add_patch(Rectangle((0, 0.75), 0.25, 0.25, color="red"))

        page = self.report()._rotate_plot_to_portrait(landscape)
        image = page.axes[0].images[0].get_array()
        red_pixels = np.argwhere(
            (image[:, :, 0] > 200) & (image[:, :, 1] < 100) & (image[:, :, 2] < 100)
        )

        self.assertGreater(red_pixels[:, 0].mean(), image.shape[0] / 2)
        self.assertLess(red_pixels[:, 1].mean(), image.shape[1] / 2)

    def test_combined_pdf_contains_selected_sections_and_correct_results(self):
        self.output = self.root / "new" / "nested" / "reports" / "report.pdf"
        self.assertFalse(self.output.parent.exists())
        report = self.report()
        text = []
        page_sizes = []
        save_page = report._save_page

        def capture_page(pdf, figure):
            text.extend(item.get_text() for item in figure.texts)
            page_sizes.append(tuple(figure.get_size_inches()))
            if any(axes.images for axes in figure.axes):
                image_pages.append(figure.axes[0].images[0].get_array().shape)
            save_page(pdf, figure)

        image_pages = []
        with patch.object(report, "_save_page", side_effect=capture_page):
            self.assertEqual(report.generate(), self.output.resolve())
        document = self.output.read_bytes()
        self.assertTrue(document.startswith(b"%PDF-"))
        self.assertTrue(document.rstrip().endswith(b"%%EOF"))
        self.assertEqual(len(re.findall(rb"/Type /Page\b", document)), 7)
        embedded_images = [
            (int(width), int(height))
            for width, height in re.findall(
                rb"/Subtype\s*/Image\s*/Width\s+(\d+)\s*/Height\s+(\d+)", document,
            )
        ]
        self.assertEqual(len(embedded_images), 2)
        self.assertTrue(all(width >= 4900 and height >= 7000 for width, height in embedded_images))
        self.assertEqual(report.page_count, 7)
        self.assertIn("Results by concentration", text)
        self.assertIn("Per-replicate extraction (signals in [a.u.])", text)
        self.assertEqual(len(image_pages), 2)
        self.assertTrue(all(height > width for height, width, _ in image_pages))
        self.assertTrue(all(height >= 7000 and width >= 4900 for height, width, _ in image_pages))
        self.assertIn("Raw measurements: concentration 25 [a.u.]", text)
        self.assertTrue(any("Start: mean over [0.5, 1.0)" in item for item in text))
        self.assertTrue(all(size == (210 / 25.4, 297 / 25.4) for size in page_sizes))
        for concentration in (0, 25):
            self.assertAlmostEqual(report.processor.output_data_set[concentration]["value"], concentration + 1.5)
            self.assertAlmostEqual(report.processor.output_data_set[concentration]["std"], 0.5)
        self.assertEqual([result.change for result in report.results], [1, 2, 26, 27])
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_missing_reference_is_warned_and_noted_and_repeat_runs_reset_pages(self):
        (self.data_dir / "_concentration_curve.csv").unlink()
        report = self.report()
        for _ in range(2):
            with self.assertWarnsRegex(UserWarning, "Reference curve unavailable"):
                report.generate()
            self.assertEqual(report.page_count, 6)
            self.assertIn("Reference comparison omitted", report.reference_note)
            self.assertIsNone(report.reference)

    def test_invalid_measurements_preserve_existing_output(self):
        self.output.parent.mkdir()
        self.output.write_bytes(b"existing report")
        for scenario in ("short", "bad_rate", "non_finite", "non_numeric", "shifted_time"):
            with self.subTest(scenario=scenario):
                path = self.write_measurement(
                    0, 1, rate=10.5 if scenario == "bad_rate" else 10,
                    samples=90 if scenario == "short" else 101,
                )
                if scenario in ("non_finite", "non_numeric", "shifted_time"):
                    content = path.read_text(encoding="ascii")
                    replacement = {
                        "non_finite": "0.0,inf",
                        "non_numeric": "0.0,invalid",
                        "shifted_time": "0.05,1",
                    }[scenario]
                    path.write_text(content.replace("0.0,1", replacement, 1), encoding="ascii")
                with self.assertRaises(ValueError):
                    self.report().generate()
                self.assertEqual(self.output.read_bytes(), b"existing report")
                self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_invalid_present_reference_fails(self):
        reference = self.data_dir / "_concentration_curve.csv"
        for content in ("Concentration,Signal\n", "Concentration,Signal\n0,inf\n", "Concentration,Signal\n0,bad\n"):
            with self.subTest(content=content):
                reference.write_text(content, encoding="ascii")
                with self.assertRaises(ValueError):
                    self.report().generate()
                self.assertFalse(self.output.exists())

    def test_overflowing_standard_deviation_fails(self):
        path = self.write_measurement(0, 1)
        lines = path.read_text(encoding="ascii").splitlines()
        for index in range(10, len(lines)):
            time, value = lines[index].split(",")
            if float(time) >= 8:
                lines[index] = f"{time},1e200"
        path.write_text("\n".join(lines) + "\n", encoding="ascii")
        with self.assertWarns(RuntimeWarning):
            with self.assertRaisesRegex(ValueError, "Non-finite aggregate"):
                self.report().generate()
        self.assertFalse(self.output.exists())

    def test_render_failure_preserves_pdf_and_cleans_temporary_file(self):
        report = self.report()
        report.generate()
        original = self.output.read_bytes()
        with patch.object(report, "add_raw_plots", side_effect=RuntimeError("render failed")):
            with self.assertRaisesRegex(RuntimeError, "render failed"):
                report.generate()
        self.assertEqual(self.output.read_bytes(), original)
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_write_permission_failures_include_path_and_preserve_existing_pdf(self):
        self.output.parent.mkdir()
        self.output.write_bytes(b"existing report")
        scenarios = [
            ("pathlib.Path.mkdir", "Check folder write permissions"),
            ("notebooks.generate_report.tempfile.NamedTemporaryFile", "Check folder write permissions"),
            ("notebooks.generate_report.os.replace", "close any PDF viewer"),
        ]
        for target, message in scenarios:
            with self.subTest(target=target):
                report = self.report()
                with patch(target, side_effect=PermissionError("Access denied")), patch.multiple(
                    report, add_results_table=DEFAULT, add_signal_plot=DEFAULT,
                    add_raw_plots=DEFAULT, add_replicate_table=DEFAULT,
                ):
                    with self.assertRaisesRegex(PermissionError, message) as raised:
                        report.generate()
                self.assertIn(str(self.output.parent), str(raised.exception))
                self.assertIsInstance(raised.exception.__cause__, PermissionError)
                self.assertEqual(self.output.read_bytes(), b"existing report")
                self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_tables_and_raw_plots_paginate(self):
        self.write_measurement(0, 3)
        self.write_measurement(0, 4)
        report = self.report()
        report.load_data()
        report.process_data()
        with PdfPages(self.root / "pagination.pdf") as pdf:
            report._add_table(pdf, "Long table", ["Value"], [[str(i)] for i in range(23)])
            self.assertEqual(report.page_count, 2)
            report.add_raw_plots(pdf)
            self.assertEqual(report.page_count, 5)

    def test_missing_or_empty_data_directory_fails(self):
        missing = self.root / "missing"
        empty = self.root / "empty"
        empty.mkdir()
        for directory in (missing, empty):
            with self.subTest(directory=directory):
                with self.assertRaises(FileNotFoundError):
                    MeasurementReport(directory, self.output).generate()


if __name__ == "__main__":
    unittest.main()
