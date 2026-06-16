from citywalk_backend.repositories.theme_repository import ThemeRepository


class ThemeService:
    """Theme master-data service."""

    def __init__(self, theme_repository=None):
        self.theme_repository = theme_repository or ThemeRepository()

    def list_themes(self):
        return self.theme_repository.list_all()
