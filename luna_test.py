import sys
from PySide6.QtWidgets import QApplication, QMessageBox

def main():
    app = QApplication(sys.argv)
    QMessageBox.information(None, "LUNA Test", "LUNA Test OK!")
    sys.exit(0)

if __name__ == "__main__":
    main()
