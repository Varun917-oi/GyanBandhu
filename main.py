"""GYANBANDHU desktop learning companion — Stage 1 entry point."""
import sys

from PySide6.QtWidgets import QApplication

from app.main_window import MainWindow
from app.styles import APP_STYLE


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("GYANBANDHU")
    app.setStyleSheet(APP_STYLE)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
