from pathlib import Path


STYLE_PATH = Path(__file__).resolve().parent / "styles" / "app.qss"


def load_styles(app):
    if STYLE_PATH.exists():
        app.setStyleSheet(STYLE_PATH.read_text(encoding="utf-8"))
        return True
    app.setStyleSheet("")
    return False
