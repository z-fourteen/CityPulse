import sys

from PyQt6.QtWidgets import QApplication

from client.style_loader import load_styles
from client.widgets.login_window import LoginWindow
from client.widgets.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    load_styles(app)

    login = LoginWindow()
    main_window_holder = {}

    def open_main_window(current_user):
        main_window = MainWindow(current_user)
        main_window_holder["window"] = main_window
        main_window.show()

    login.login_success.connect(open_main_window)
    if login.exec() == LoginWindow.DialogCode.Accepted:
        return app.exec()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
