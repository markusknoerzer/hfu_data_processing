# Measurement report decisions

Confirmed with the user on 2026-12-18.

- Script: `notebooks/generate_report.py`, beside `data_processing.py`.
- API: a `MeasurementReport` class with loading, validation, processing,
  section-rendering, and PDF-generation methods; command-line entry point.
- Input: measurement CSVs matching `c*.csv` in the repository's `data/`
  directory. Custom directories are supported through `--data-dir`.
- Output: one combined PDF, `reports/measurement_report.pdf` by default.
  `--output` can select another PDF path. A successful run replaces the previous
  PDF; failures preserve it.
- Create missing output folders recursively. Verify write access through actual
  temporary-file creation, not an advisory permission check. Permission failures
  identify the output path and suggest checking permissions, selecting another
  output path, or closing a PDF viewer that may lock the existing report.
- Language: English. Default title: "Measurement Report".
- Concentration units: arbitrary units `[a.u.]`. Signal units: `[a.u.]`.
- No branding or mandatory author/lab metadata.
- Sections: summary and method; concentration/replicate-count/mean/standard
  deviation table; signal-change plot with error bars; raw plots for each
  concentration; per-replicate extracted values and extraction windows;
  reference-curve comparison.
- Reuse `ImportDataSet`, `DataProcessing`, and `ProcessDataSet` from
  `data_processing.py`, without changing their existing behavior.
- Processing: 0.5-second windows ending at 1, 8, and 10 seconds. The existing
  processor uses half-open, sample-index-based slices: start `[0.5, 1.0)`,
  peak `[7.5, 8.0)`, and end `[9.5, 10.0)`.
- Signal change: filtered end minus filtered start. Peak is descriptive.
  Aggregate using the existing mean and population standard deviation
  (`ddof=0`). No pass/fail criteria.
- Invalid measurements stop generation explicitly, including invalid metadata,
  non-finite values, incompatible time sampling, and incomplete windows.
- Reference: optional `data/_concentration_curve.csv`, resolved inside the
  selected input directory. If missing, issue a warning, note its absence in
  the PDF, and omit comparison. An invalid present reference stops generation.
- PDF backend: Matplotlib `PdfPages`; no new runtime dependency or GUI required.
- Page format: every PDF page is exact A4 (210 x 297 mm) portrait.
- The processed-measurements and reference-comparison plots are landscape
  figures rotated 90 degrees counterclockwise within portrait pages so their
  text reads from the right edge; page numbers remain upright.
- Render those two plots at 600 DPI. Use image interpolation `none` when
  embedding the rotated plots so the PDF backend does not downsample them.
- Default paths are anchored to the repository, independent of the working
  directory. Explicit relative paths are resolved from the working directory.
