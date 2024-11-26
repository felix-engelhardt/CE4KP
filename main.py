from IO import kplib_reader
from sys import argv


if __name__ == "__main__":
    # Example execution: python3 main.py 'strongly_correlated' 50 1000 0
    weights, costs, objective = kplib_reader(
        argv[1], int(argv[2]), int(argv[3]), int(argv[4])
    )
