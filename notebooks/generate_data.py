import os
import numpy as np
import matplotlib.pyplot as plt


class GenerateData:
    def __init__(self, y_start, y_peak, y_end, sample_rate=10, noise_level=0.05, y_error=0.1):
        self.y_start = y_start
        self.y_peak = y_peak
        self.y_end = y_end
        self.sample_rate = sample_rate
        self.noise_level = noise_level
        self.y_error = y_error

    def generate_clean_curve(self):
        # Generate the clean curve with three segments: start, peak, and end
        # Segment 1: Stable start segment with value y_start
        x1 = np.linspace(0, 1, 1*self.sample_rate, endpoint=False)
        y1 = self.y_start * np.ones(self.sample_rate)

        # Segment 2: Rising segment towards y_peak
        x2 = np.linspace(0, 7, 7*self.sample_rate, endpoint=False)
        y2 = (self.y_peak-self.y_start) * (1-np.exp(-0.8*x2)) + self.y_start

        # Segment 3: Falling segment towards y_end
        x3 = np.linspace(0, 2, 2*self.sample_rate + 1, endpoint=True)
        y3 = (y2[-1]-self.y_end) * (np.exp(-5*x3)) + self.y_end

        # Combine the segments into a single curve
        self.x = np.linspace(0, 10, 10*self.sample_rate + 1, endpoint=True)
        self.y_clean = np.concatenate([y1, y2, y3])

        # Return the combined curve
        return self.x, self.y_clean

    def generate_noisy_curve(self):
        # Generate the noisy curve by adding random noise to the clean curve
        # Ensure the clean curve is available before adding noise
        if not hasattr(self, 'x') or not hasattr(self, 'y_clean'):
            self.generate_clean_curve()
      
        # Add random noise to the curve
        self.y_noisy = self.y_clean + self.noise_level * np.random.randn(len(self.y_clean))
        
        # Return the noisy curve
        return self.x, self.y_noisy

    def plot_curves(self):
        # Ensure the clean curve is available before adding noise
        if not hasattr(self, 'x') or not hasattr(self, 'y_clean'):
            self.generate_clean_curve()

        # Ensure the noisy curve is available before plotting
        if not hasattr(self, 'y_noisy'):
            self.generate_noisy_curve()

        # Plot the curves for visual comparison
        plt.plot(self.x, self.y_clean, label='Clean Curve')
        plt.plot(self.x, self.y_noisy, label='Noisy Curve')
        plt.title('Clean vs Noisy Curve with Noise Level {:.2f} and Value Error {:.2f}'.format(self.noise_level, self.y_error))
        plt.xlabel('Time [s]')
        plt.ylabel('Normalised Value')
        plt.xlim(self.x[0], self.x[-1])
        plt.grid(True)
        plt.legend()
        plt.show()

    def get_data_dictionary(self):
        # Provide a dictionary containing the generated data

        # Ensure the clean and noisy curves are generated
        if not hasattr(self, 'x') or not hasattr(self, 'y_clean'):
            self.generate_clean_curve()
        if not hasattr(self, 'y_noisy'):
            self.generate_noisy_curve()

        # Return the data as a dictionary
        return {
            'x': self.x,
            'y': self.y_noisy,
            'sample_rate': self.sample_rate
        }

    def export_csv(self, concentration=None, replicate=1):
        # Ensure the data is available
        if not hasattr(self, 'x') or not hasattr(self, 'y_clean'):
            self.generate_clean_curve()
        if not hasattr(self, 'y_noisy'):
            self.generate_noisy_curve()

        # Export filename
        if concentration is not None:
            concentration_str = f"c{concentration:.2f}"
        else:
            concentration_str = "data"

        parameters_str = f"sr{self.sample_rate:d}_ys{self.y_start:.2f}_yp{self.y_peak:.2f}_ye{self.y_end:.2f}_nl{self.noise_level:.2f}_ye{self.y_error:.2f}_"
        # filename = f"{concentration_str}_r{replicate:d}_{parameters_str}.csv"
        filename = f"{concentration_str}_r{replicate:d}.csv"
        export_path = os.path.join(os.getcwd(), "data", filename)

        # Export the data to a CSV file
        # Ensure the export directory exists
        os.makedirs(os.path.dirname(export_path), exist_ok=True)

        data = np.column_stack((self.x, self.y_noisy))
        np.savetxt(export_path, data, fmt="%.3f", delimiter=",", header="Time [s], Signal [a.u.]", 
                   comments="concentration,{:.2f}\nreplicate,{:d}\nsample_rate,{:d}\ny_start,{:.2f}\ny_peak,{:.2f}\ny_end,{:.2f}\nnoise_level,{:.2f}\ny_error,{:.2f}\n\n".format(concentration, replicate, self.sample_rate, self.y_start, self.y_peak, self.y_end, self.noise_level, self.y_error))


class GenerateDataSet:
    def __init__(self, n_samples=11, replicates=3, sample_rate=10, noise_level=0.05, y_error=0.1):
        self.n_samples = n_samples
        self.replicates = replicates
        self.sample_rate = sample_rate
        self.noise_level = noise_level
        self.y_error = y_error
        self.y_start = 0.5
        self.y_peak = self.y_start + 9

        # Generate the concentration curve and store it
        self.concentration_curve = self.generate_concentration_curve()
        self.export_concentration_curve()

    def generate_concentration_curve(self):
        # Generate the x and y values for the concentration curve
        x = np.linspace(0, 100, self.n_samples)
        y = 8*(1-np.exp(-0.05*x))
        return x, y

    def export_concentration_curve(self):
        x, y = self.concentration_curve
        export_path = os.path.join(os.getcwd(), "data", "_concentration_curve.csv")
        os.makedirs(os.path.dirname(export_path), exist_ok=True)
        data = np.column_stack((x, y))
        np.savetxt(export_path, data, fmt="%.3f", delimiter=",", header="Concentration, Signal [a.u.]", comments="")

    def plot_concentration_curve(self):
        # Plot the concentration curve
        x, y = self.concentration_curve
        plt.plot(x, y)
        plt.show()

    def generate_data_points(self):
        # Generate data points for each concentration and replicate
        for x, y in zip(*self.concentration_curve):
            for r in range(self.replicates):
                y_end = self.y_start + y

                data_point = GenerateData(
                    y_start=self.y_start,
                    y_peak=self.y_peak,
                    y_end=y_end,
                    sample_rate=self.sample_rate,
                    noise_level=self.noise_level,
                    y_error=self.y_error
                )
                # data_point.plot_curves()
                # Export the generated data point to a CSV file
                data_point.export_csv(concentration=x, replicate=r+1) # Add 1 for human-readable replicate numbering (starting from 1 instead of 0)



# Entry point for the script to plot the curves
if __name__ == "__main__":
    # data_generator = GenerateData(y_start=0.1, y_peak=1.0, y_end=0.2, sample_rate=10, noise_level=0.05, y_error=0.1)
    # data_generator.plot_curves()
    # data_generator.export_csv()

    data_set_generator = GenerateDataSet(n_samples=5, replicates=3, sample_rate=10, noise_level=0.5, y_error=1)
    data_set_generator.plot_concentration_curve()
    data_set_generator.generate_data_points()
