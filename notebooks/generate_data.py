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
        x3 = np.linspace(0, 2, 2*self.sample_rate, endpoint=True)
        y3 = (y2[-1]-self.y_end) * (np.exp(-5*x3)) + self.y_end

        # Combine the segments into a single curve
        self.x = np.linspace(0, 10, 10*self.sample_rate, endpoint=True)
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


# Entry point for the script to plot the curves
if __name__ == "__main__":
    data_generator = GenerateData(y_start=0.1, y_peak=1.0, y_end=0.2, sample_rate=10, noise_level=0.05, y_error=0.1)
    data_generator.plot_curves()
