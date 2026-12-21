import os
import numpy as np
import matplotlib.pyplot as plt


# Variables
data_folder = 'data'
file_name = 'c25.00_r1.csv'
data_path = os.path.join(data_folder, file_name)

# Import data
data = np.loadtxt(data_path, delimiter=',', skiprows=10)

# Very simple plot
plt.figure(1)
plt.plot(data[:, 0], data[:, 1])
plt.show()

# A nicer plot
x = data[:, 0]
y = data[:, 1]
plt.figure(2)
plt.plot(x, y)
plt.xlabel('Time [s]')
plt.ylabel('Normalised Value')
plt.title('One data set: ' + file_name)
plt.xlim(x[0], x[-1])
plt.grid(True)
plt.legend([file_name])
plt.show()

# Export plot
export_path = os.path.join(data_folder, 'plot_' + file_name.replace('.csv', '.png'))
plt.figure(3, figsize=(8, 4))
plt.tight_layout()
plt.plot(x, y)
plt.xlabel('Time [s]')
plt.ylabel('Normalised Value')
plt.title('One data set: ' + file_name)
plt.xlim(x[0], x[-1])
plt.grid(True)
plt.legend([file_name])
plt.savefig(export_path)
print(f'Plot saved to {export_path}')
