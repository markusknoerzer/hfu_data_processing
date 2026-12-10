import numpy as np
import matplotlib.pyplot as plt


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


# Entry point for the script to demonstrate data processing and visualization
if __name__ == "__main__":
    from generate_data import GenerateData
    y_start_in = 0.1
    y_peak_in = 1.0
    y_end_in = 0.2
    sample_rate = 100
    generate_data = GenerateData(y_start=y_start_in, y_peak=y_peak_in, y_end=y_end_in, sample_rate=sample_rate)
    data = generate_data.get_data_dictionary()

    data_processor = DataProcessing(data)
    data_processor.plot_data_extraction()

    print("Input Data Points:")
    print(f"Start: {y_start_in: .2f}")
    print(f"Peak: {y_peak_in: .2f}")
    print(f"End: {y_end_in: .2f}")
    print("Filtered Data Points:")
    print(f"Start: {data_processor.y_start_filtered: .2f}")
    print(f"Peak: {data_processor.y_peak_filtered: .2f}")
    print(f"End: {data_processor.y_end_filtered: .2f}")
