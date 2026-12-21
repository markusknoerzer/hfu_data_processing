import os
import numpy as np
import matplotlib.pyplot as plt


class GenerateData:
    def __init__(self, y_start, y_peak, y_end, sample_rate=10, noise_level=0.05, y_error=0.1, noise_mode='gaussian'):
        self.y_start = y_start
        self.y_peak = y_peak
        self.y_end = y_end
        self.sample_rate = sample_rate
        self.noise_level = noise_level
        self.y_error = y_error
        self.noise_mode = noise_mode

    def generate_clean_curve(self):
        # Add measurement error three data points
        self.y_start += self.y_error * np.random.randn()
        self.y_peak += self.y_error * np.random.randn()
        self.y_end += self.y_error * np.random.randn()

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
        # This simulates additional random noise on top of the measurement error
        if self.noise_mode == 'gaussian':
            self.y_noisy = self.y_clean + self.noise_level * np.random.normal(size=len(self.y_clean))
        elif self.noise_mode == 'normal':
            self.y_noisy = self.y_clean + self.noise_level * np.random.standard_normal(size=len(self.y_clean))
        elif self.noise_mode == 'uniform':
            self.y_noisy = self.y_clean + self.noise_level * np.random.uniform(low=-1.0, high=1.0, size=len(self.y_clean))
        elif self.noise_mode == '50_Hz':
            t = np.arange(len(self.y_clean)) / self.sample_rate
            self.y_noisy = np.add(self.y_clean, self.noise_level * np.sin(2 * np.pi * 50 * t))
        elif self.noise_mode == 'none':
            self.y_noisy = self.y_clean.copy()
        else:
            raise ValueError(f"Unsupported noise mode: {self.noise_mode}")
        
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

    def export_csv(self, concentration: float = 0.0, replicate: int = 1):
        # Ensure the data is available
        if not hasattr(self, 'x') or not hasattr(self, 'y_clean'):
            self.generate_clean_curve()
        if not hasattr(self, 'y_noisy'):
            self.generate_noisy_curve()

        # Construct the filename based on concentration and replicate
        filename = f"c{concentration:.2f}_r{replicate:d}.csv"
        export_path = os.path.join(os.getcwd(), "data", filename)

        # Export the data to a CSV file
        # Ensure the export directory exists
        os.makedirs(os.path.dirname(export_path), exist_ok=True)

        # Stack the x and y_noisy arrays column-wise for CSV export
        # Add parameter information as comments in the CSV file
        data = np.column_stack((self.x, self.y_noisy))
        np.savetxt(export_path, data, fmt="%.3f", delimiter=",", header="Time [s], Signal [a.u.]", 
                   comments=f"concentration,{concentration:.2f}\nreplicate,{replicate:d}\nsample_rate,{self.sample_rate:d}\ny_start,{self.y_start:.2f}\ny_peak,{self.y_peak:.2f}\ny_end,{self.y_end:.2f}\nnoise_level,{self.noise_level:.3f}\ny_error,{self.y_error:.3f}\n\n")


class GenerateDataSet:
    def __init__(self, n_samples=11, replicates=3, sample_rate=10, noise_level=0.05, y_error=0.01, noise_mode='gaussian'):
        self.n_samples = n_samples
        self.replicates = replicates
        self.sample_rate = sample_rate
        self.noise_level = noise_level
        self.y_error = y_error
        self.noise_mode = noise_mode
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
        plt.title("Concentration Curve")
        plt.xlabel("Concentration")
        plt.ylabel("Signal difference [a.u.]")
        plt.grid(True)
        plt.show()

    def generate_and_export_data_points(self):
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
                    y_error=self.y_error,
                    noise_mode=self.noise_mode
                )
                # Plot the generated curves for each data point
                # data_point.plot_curves()

                # Export the generated data point to a CSV file
                data_point.export_csv(concentration=x, replicate=r+1) # Add 1 for human-readable replicate numbering (starting from 1 instead of 0)



# Entry point for the script to plot the curves
if __name__ == "__main__":
    # data_generator = GenerateData(y_start=0.1, y_peak=1.0, y_end=0.2, sample_rate=200, noise_level=0.1, y_error=0.2, noise_mode='50_Hz')
    # data_generator.plot_curves()
    # data_generator.export_csv()

    data_set_generator = GenerateDataSet(n_samples=5, replicates=3, sample_rate=10, noise_level=0.5, y_error=0.2, noise_mode='gaussian')
    data_set_generator.plot_concentration_curve()
    data_set_generator.generate_and_export_data_points()
