import os
import sys
import multiprocessing

if sys.stdout is None:
    sys.stdout = open(os.devnull, 'w')
if sys.stderr is None:
    sys.stderr = open(os.devnull, 'w')

if __name__ == "__main__":
    multiprocessing.freeze_support()
    multiprocessing.set_start_method("spawn", force=True)

    from PySide6.QtWidgets import QApplication
    from simulation_GUI import CovSimulator

    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    window = CovSimulator()
    window.show()
    sys.exit(app.exec())
