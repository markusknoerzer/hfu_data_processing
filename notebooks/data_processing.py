import numpy as np
import pandas as pd
from pathlib import Path
import matplotlib.pyplot as plt
from pprint import pprint


# Class for importing whole data sets as CSV files from a specified directory
class ImportDataSet:
    def __init__(self, data_dir='data'):
        self.data_dir = data_dir
        self.input_data_set = self.import_data_set()

    def import_data_set(self):
        # Check if the specified directory exists
        data_dir = Path(self.data_dir)
        if not data_dir.exists():
            raise FileNotFoundError(f"Directory {data_dir} does not exist")
        if data_dir.is_file():
            data_dir = data_dir.parent

        # Get all CSV files starting with 'c' in the directory
        csv_files = sorted(data_dir.glob("c*.csv"))
        if not csv_files:
            raise FileNotFoundError(
                f"No CSV files starting with 'c' found in {data_dir}"
            )

        # Dictionary to store data grouped by concentration and replicate
        data_grouped = {}

        # Helper function to read metadata values from the CSV file
        def read_metadata_value(csv_file, skiprows, label):
            metadata = pd.read_csv(
                csv_file,
                skiprows=skiprows,
                nrows=1,
                header=None,
            )
            if metadata.empty or metadata.shape[1] < 2 or metadata.iloc[0, 1] is None:
                raise ValueError(
                    f"Missing {label} metadata in {csv_file}; expected a value in column 2"
                )

            raw_value = metadata.iloc[0, 1]
            try:
                # Convert through ``str`` so pandas' broad ``Scalar`` type does
                # not get passed directly to ``float``.
                return_value = float(str(raw_value))
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"Invalid {label} metadata in {csv_file}: {raw_value!r}"
                ) from exc
            return return_value

        # Iterate over each CSV file and extract metadata and data frames
        for csv_file in csv_files:
            concentration = float(read_metadata_value(csv_file, 0, "concentration"))
            replicate = int(read_metadata_value(csv_file, 1, "replicate"))
            sample_rate = int(read_metadata_value(csv_file, 2, "sample_rate"))

            group_key = (concentration, replicate)
            group = data_grouped.setdefault(
                group_key,
                {"sample_rate": sample_rate, "frames": []},
            )
            if not np.isclose(sample_rate, group["sample_rate"]):
                raise ValueError(
                    f"CSV files for concentration {concentration}, replicate {replicate} "
                    "have different sample rates."
                )

            data_frame = pd.read_csv(
                csv_file,
                skiprows=9,
                header=None,
                usecols=[0, 1],
            )
            data_frame = data_frame.apply(pd.to_numeric, errors="coerce")
            data_frame = data_frame.dropna(subset=[0, 1])
            group["frames"].append(data_frame)

        input_data_set = {}
        for (concentration, replicate), group in data_grouped.items():
            combined_frame = pd.concat(group["frames"], ignore_index=True)
            if combined_frame.empty:
                raise ValueError(
                    f"No data found for concentration {concentration}, replicate {replicate}"
                )

            data = {
                "sample_rate": group["sample_rate"],
                "x": combined_frame[0].to_numpy(),
                "y": combined_frame[1].to_numpy(),
            }
            input_data_set.setdefault(concentration, {})[replicate] = data

        return input_data_set

    def print_data_set(self):
        # Print the dataset in a structured format
        for concentration, replicates in self.input_data_set.items():
            print(f"Concentration: {concentration}")
            for replicate, data in replicates.items():
                print(f"  Replicate: {replicate}")
                print(f"    Sample rate: {data['sample_rate']}")
                print(f"    X values: {data['x']}")
                print(f"    Y values: {data['y']}")
        print("File path:", self.data_dir)
        for concentration, replicates in self.input_data_set.items():
            print("Concentration:", concentration)
            for replicate, data in replicates.items():
                print("Replicate:", replicate)
                print("Sample rate:", data['sample_rate'])
                print("Number of data points:", len(data['x']))

    def plot_data_set(self):
        # Plot the dataset for each concentration and replicate
        data_items = [
            (concentration, replicate, data)
            for concentration, replicates in self.input_data_set.items()
            for replicate, data in replicates.items()
        ]
        fig, axes = plt.subplots(len(data_items), 1, squeeze=False,
                                 figsize=(10, 4 * len(data_items)))
        for ax, (concentration, replicate, data) in zip(axes.flat, data_items):
            ax.plot(data['x'], data['y'])
            ax.set_title(f"Concentration: {concentration}, Replicate: {replicate}")
            ax.set_xlabel("Time [s]")
            ax.set_ylabel("Normalised Value")
            ax.set_xlim(data['x'][0], data['x'][-1])
            ax.grid(True)
        fig.suptitle("Data Set Plot")
        fig.tight_layout(rect=(0, 0, 1, 0.96))
        plt.show()


# Class for processing individual datasets
class DataProcessing:
    def __init__(self, data):
        self.data = data
        self.x = data['x']
        self.y = data['y']
        self.sample_rate = data['sample_rate']
        self.data_points = [1, 8, 10]
        self.length = 0.5

        # Initialize dictionary to store x-coordinates for start, peak, and end points with the specified length window
        self.x_coord = {}
        self.compute_x_coordinates()

        # Extract the data points for start, peak, and end regions based on the computed x-coordinates
        self.extract_data_points()

    def compute_x_coordinates(self):
        # Calculate the x-coordinates corresponding to the start, peak, and end data points with the specified length 
        # For each region (start, peak, end), calculate the left, center, and right x-coordinates based on the specified length window
        self.x_coord['start'] = {}
        self.x_coord['start']['l'] = {}
        self.x_coord['start']['l']['value'] = self.data_points[0]-self.length
        self.x_coord['start']['l']['index'] = int(self.x_coord['start']['l']['value']*self.sample_rate)
        self.x_coord['start']['c'] = {}
        self.x_coord['start']['c']['value'] = self.data_points[0]-self.length/2
        self.x_coord['start']['c']['index'] = int(self.x_coord['start']['c']['value']*self.sample_rate)
        self.x_coord['start']['r'] = {}
        self.x_coord['start']['r']['value'] = self.data_points[0]
        self.x_coord['start']['r']['index'] = int(self.x_coord['start']['r']['value']*self.sample_rate)
        self.x_coord['peak'] = {}
        self.x_coord['peak']['l'] = {}
        self.x_coord['peak']['l']['value'] = self.data_points[1]-self.length
        self.x_coord['peak']['l']['index'] = int(self.x_coord['peak']['l']['value']*self.sample_rate)
        self.x_coord['peak']['c'] = {}
        self.x_coord['peak']['c']['value'] = self.data_points[1]-self.length/2
        self.x_coord['peak']['c']['index'] = int(self.x_coord['peak']['c']['value']*self.sample_rate)
        self.x_coord['peak']['r'] = {}
        self.x_coord['peak']['r']['value'] = self.data_points[1]
        self.x_coord['peak']['r']['index'] = int(self.x_coord['peak']['r']['value']*self.sample_rate)
        self.x_coord['end'] = {}
        self.x_coord['end']['l'] = {}
        self.x_coord['end']['l']['value'] = self.data_points[2]-self.length
        self.x_coord['end']['l']['index'] = int(self.x_coord['end']['l']['value']*self.sample_rate)
        self.x_coord['end']['c'] = {}
        self.x_coord['end']['c']['value'] = self.data_points[2]-self.length/2
        self.x_coord['end']['c']['index'] = int(self.x_coord['end']['c']['value']*self.sample_rate)
        self.x_coord['end']['r'] = {}
        self.x_coord['end']['r']['value'] = self.data_points[2]
        self.x_coord['end']['r']['index'] = int(self.x_coord['end']['r']['value']*self.sample_rate)

    def extract_data_points(self):
        # Extract the y-values corresponding to the start, peak, and end regions based on the calculated x-coordinates
        self.y_start_array = self.y[self.x_coord['start']['l']['index']:self.x_coord['start']['r']['index']]
        self.y_peak_array = self.y[self.x_coord['peak']['l']['index']:self.x_coord['peak']['r']['index']]
        self.y_end_array = self.y[self.x_coord['end']['l']['index']:self.x_coord['end']['r']['index']]

    def filter_data_points(self):
        # Apply filtering to the extracted y-values to obtain representative values for each region
        # For now just take the mean of the extracted y-values as the filtered value
        self.y_start_filtered = np.mean(self.y_start_array)
        self.y_peak_filtered = np.mean(self.y_peak_array)
        self.y_end_filtered = np.mean(self.y_end_array)

        return self.y_start_filtered, self.y_peak_filtered, self.y_end_filtered

    def plot_data_extraction(self):
        # Plot the data extraction and filtering results

        # Ensure the extracted data points are available before plotting
        if not hasattr(self, 'y_start_filtered') or not hasattr(self, 'y_peak_filtered') or not hasattr(self, 'y_end_filtered'):
            self.filter_data_points()

        # Plot the original data and highlight the start, peak, and end regions with shaded areas
        # The shaded areas represent the regions used for data extraction, and the scatter points show the filtered values
        plt.figure(figsize=(10, 6))
        plt.plot(self.x, self.y, label='Original Data', linewidth=1)
        plt.axvspan(self.x_coord['start']['l']['value'], self.x_coord['start']['r']['value'], color='r', alpha=0.2)
        plt.axvspan(self.x_coord['peak']['l']['value'], self.x_coord['peak']['r']['value'], color='g', alpha=0.2)
        plt.axvspan(self.x_coord['end']['l']['value'], self.x_coord['end']['r']['value'], color='b', alpha=0.2)
        plt.scatter(self.x_coord['start']['c']['value'], self.y_start_filtered, color='r', marker='o', label='Filtered Start', zorder=3)
        plt.scatter(self.x_coord['peak']['c']['value'], self.y_peak_filtered, color='g', marker='o', label='Filtered Peak', zorder=3)
        plt.scatter(self.x_coord['end']['c']['value'], self.y_end_filtered, color='b', marker='o', label='Filtered End', zorder=3)
        plt.xlabel('Time [s]')
        plt.ylabel('Normalised Value')
        plt.title('Data Extraction and Filtering')
        plt.xlim(self.x[0], self.x[-1])
        plt.grid(True)
        plt.legend()
        plt.show()

    def get_value_change(self):
        # Calculate the change in value from start to end
        if not hasattr(self, 'y_start_filtered') or not hasattr(self, 'y_end_filtered'):
            self.filter_data_points()
        return float(self.y_end_filtered - self.y_start_filtered)


# Class for processing an entire dataset with multiple concentrations and replicates
class ProcessDataSet:
    def __init__(self, input_data_set):
        self.input_data_set = input_data_set
        self.extracted_data = {}
        self.output_data_set = {}

        self.extract_data_from_input_data_set()
        self.compute_mean_and_std()

    def extract_data_from_input_data_set(self):
        # Extract signal changes for each concentration and replicate in the dataset using the DataProcessing class
        for concentration, replicates in self.input_data_set.items():
            self.extracted_data[concentration] = {}
            for replicate, data in replicates.items():
                data_processor = DataProcessing(data)
                self.extracted_data[concentration][replicate] = (
                    data_processor.get_value_change()
                )

    def compute_mean_and_std(self):
        # Compute the mean and standard deviation of signal changes for each concentration
        for concentration, replicates in self.extracted_data.items():
            self.output_data_set[concentration] = {
                'value': float(np.mean(list(replicates.values()))), 
                'std': float(np.std(list(replicates.values())))}

    def print_output_data(self):
        # Print the header for the output data
        print("Processed Output Data:")
        # Print the output data for each concentration
        for concentration, data in sorted(self.output_data_set.items()):
            print(f"Concentration: {concentration:.1f}, Value: {data['value']:.3f}, Std: {data['std']:.3f}")

    def plot_output_data(self):
        # Plot the output data with error bars for each concentration
        concentrations = sorted(self.output_data_set.keys())
        values = [self.output_data_set[conc]['value'] for conc in concentrations]
        stds = [self.output_data_set[conc]['std'] for conc in concentrations]

        plt.errorbar(concentrations, values, yerr=stds, fmt='o', capsize=5, color='darkgreen')
        plt.xlabel('Concentration')
        plt.ylabel('Signal Change')
        plt.title('Processed Data')
        plt.grid(True)
        plt.show()


# Class for comparing processed datasets with a reference concentration curve
class CompareDataSets:
    def __init__(self, output_data_set):
        self.concentration_curve = self.load_concentration_curve()
        self.output_data_set = output_data_set

    def load_concentration_curve(self, concentration_curve_file="data/_concentration_curve.csv"):
        # Load the reference concentration curve from a CSV file
        try:
            df_concentration_curve = pd.read_csv(concentration_curve_file, skiprows=0)
            concentration_curve = {'concentration': df_concentration_curve.iloc[:, 0], 'value': df_concentration_curve.iloc[:, 1]}
        except (TypeError, ValueError):
            concentration_curve = {'concentration': [], 'value': []}

        return concentration_curve

    def plot_comparison(self):
        # Sort the output data by concentration for plotting
        sorted_data = sorted(self.output_data_set.items())
        concentrations = [concentration for concentration, _ in sorted_data]
        values = [data['value'] for _, data in sorted_data]
        stds = [data['std'] for _, data in sorted_data]

        # Plot the comparison between the reference concentration curve and the processed data
        plt.plot(self.concentration_curve['concentration'], self.concentration_curve['value'], label='Concentration Curve', linestyle='-', color='blue')
        plt.plot(concentrations, values, label='Processed Data', linestyle='-', color='darkgreen')
        plt.errorbar(concentrations, values, yerr=stds, fmt='o', capsize=5, color='darkgreen')
        plt.xlabel('Concentration')
        plt.ylabel('Signal Change')
        plt.title('Comparison of Data Sets')
        plt.legend()
        plt.grid(True)
        plt.show()


# Entry point for the script to demonstrate data processing and visualization
if __name__ == "__main__":
    # Import and process the dataset, then compare with the reference concentration curve
    importer = ImportDataSet(data_dir="data/")
    data_set_processor = ProcessDataSet(importer.input_data_set)
    data_set_processor.print_output_data()

    data_comparer = CompareDataSets(data_set_processor.output_data_set)
    data_comparer.plot_comparison()
