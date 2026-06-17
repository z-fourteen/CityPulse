from citywalk_backend.repositories.theme_repository import ThemeRepository


class ThemeService:
    """Theme master-data service."""

    def __init__(self, theme_repository=None):
        self.theme_repository = theme_repository or ThemeRepository()

    def list_themes(self):
        return self.theme_repository.list_all()

    def get_theme_by_name(self, theme_name):
        if not theme_name:
            return None
        return self.theme_repository.get_by_name(theme_name.strip())
