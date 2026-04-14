import glob
import os
import pandas as pd
from matplotlib import pyplot as plt


if __name__ == '__main__':
    csvs = glob.glob(os.path.join(os.path.dirname(__file__), "*.csv"))
    print(os.path.dirname(__file__))
    for f in csvs:
        csv = pd.read_csv(f)
        name = os.path.basename(f)
        plt.plot(csv.iloc[:, 0], csv.iloc[:, 1], label=name)
        plt.legend(loc='lower right')

    plt.xlabel("Wavelength (nm)")
    plt.ylabel("Reflection")
    plt.grid()
    plt.title("Reflection Standards")
    plt.ylim(0, 1)
    plt.show()

