from citywalk_backend.repositories.city_repository import CityRepository


class CityService:
    """City master-data and city-statistics service."""

    def __init__(self, city_repository=None):
        self.city_repository = city_repository or CityRepository()

    def list_all_cities(self):
        return self.city_repository.list_all()

    def list_hot_cities(self, limit=12):
        return self.city_repository.list_hot_by_published_routes(limit=limit)

    def list_user_published_cities(self, user_id):
        if user_id is None:
            return []
        return self.city_repository.list_by_user_published_routes(user_id)
