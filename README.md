# hfu_data_processing
Python measurement-data processing and automatic PDF reports for the HFU lecture.

## Setup (Windows)

Install Python 3 and run these commands from the project root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The commands below use the virtual environment directly; activation is not
required.

## Start the notebooks

```powershell
.\.venv\Scripts\python.exe -m jupyterlab notebooks
```

- [01_Generate_synthetic_data.ipynb](notebooks/01_Generate_synthetic_data.ipynb):
  generate example measurements.
- [02_Simple_Import_and_Plot.ipynb](notebooks/02_Simple_Import_and_Plot.ipynb):
  import and plot a single measurement.
- [03_Analyse_one_data_point.ipynb](notebooks/03_Analyse_one_data_point.ipynb):
  process and inspect one measurement.
- [04_Import_all_data_and_plot.ipynb](notebooks/04_Import_all_data_and_plot.ipynb):
  import, process, and compare a complete dataset.

Put input files in `data/` at the project root. Relative paths are resolved from
the notebook kernel's working directory. In a Python cell, check the location
with:

```python
from pathlib import Path

print(Path.cwd())
print(Path("data").resolve())
```

### Reload changed code and data

Jupyter keeps imported modules and variables in memory. To reload edits from
Python modules automatically, run this in the first notebook cell:

```python
%load_ext autoreload
%autoreload 2
```

This reloads edited Python modules, but it does not recreate existing dataset
objects. After replacing CSV files, rerun the import cell to read them again:

```python
from data_processing import ImportDataSet, ProcessDataSet

importer = ImportDataSet(data_dir="data/")
processor = ProcessDataSet(importer.input_data_set)
```

Alternatively, use **Restart Kernel** followed by **Run All**. Clearing cell
output alone does not clear Python's in-memory data.

## Numeric parameter types

Type annotations document intent but do not convert values at runtime. Use
`float(...)` for continuous values and `int(...)` for counts and integer
settings:

```python
concentration = float(concentration)
sample_rate = int(sample_rate)
replicates = int(replicates)
```

For NumPy arrays, specify `dtype` directly:

```python
float_values = np.asarray(values, dtype=float)
integer_values = np.asarray(values, dtype=int)
```

Converting a non-integer float with `int(...)` truncates its decimal part.
Validate integer input first when truncation is not desired:

```python
numeric_value = float(value)
if not numeric_value.is_integer():
    raise ValueError("value must be an integer")
integer_value = int(numeric_value)
```

## Generate a measurement report

After setup, run from the project root:

```powershell
.\.venv\Scripts\python.exe notebooks\generate_report.py
```

This creates `reports/measurement_report.pdf` using measurement CSVs in `data/`.
The PDF includes processing details, summary statistics, raw signals with
extraction windows, per-replicate results, and an optional reference comparison.
Concentration and signal units are arbitrary units `[a.u.]`.

```powershell
.\.venv\Scripts\python.exe notebooks\generate_report.py --data-dir data --output reports\custom_report.pdf --title "Measurement Report"
```

Measurement filenames must match `c*.csv` and use the metadata and two-column
time/signal format produced by [generate_data.py](notebooks/generate_data.py).
The optional reference file is `_concentration_curve.csv` in the input folder.

Processing reuses [data_processing.py](notebooks/data_processing.py): mean
signals in the start `[0.5, 1.0)`, peak `[7.5, 8.0)`, and end `[9.5, 10.0)`
second windows; signal change is end minus start. Concentration results are
replicate means with population standard deviations. No pass/fail criteria
are applied.

Default paths work from any working directory. Explicit relative paths use the
current working directory. Invalid input stops generation; a missing optional
`_concentration_curve.csv` produces a warning and a note in the report.
Existing reports are replaced only after successful generation.
Missing output folders are created automatically, including parent folders.
Write access is checked by creating the temporary PDF in the output folder.
Permission errors identify the output path; if replacing an existing PDF fails,
close any PDF viewer holding it open or choose another `--output` path.

For use from Python code running at the project root:

```python
from notebooks.generate_report import MeasurementReport

report = MeasurementReport()
pdf_path = report.generate()
print(pdf_path)
```

See [REPORT_DECISIONS.md](REPORT_DECISIONS.md) for the confirmed requirements.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s notebooks -p test_generate_report.py -v
```
