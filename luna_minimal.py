import sys
from PySide6.QtWidgets import QApplication, QLabel, QWidget

class MinimalApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("LUNA Minimal")
        self.resize(300, 200)
        label = QLabel("🌙 LUNA Assistant is running!", self)
        label.move(50, 80)

def main():
    app = QApplication(sys.argv)
    window = MinimalApp()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
