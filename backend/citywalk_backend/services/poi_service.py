from citywalk_backend.repositories.poi_repository import POIRepository


class POIService:
    """POI search and detail business service."""

    def __init__(self, poi_repository=None):
        self.poi_repository = poi_repository or POIRepository()

    def search_pois(self, city_id=None, category_id=None, keyword=None):
        return self.poi_repository.search(city_id=city_id, category_id=category_id, keyword=keyword)

    def list_pois_by_category(self, category_id):
        if category_id is None:
            raise ValueError("category_id is required.")
        return self.poi_repository.list_by_category(category_id)

    def get_poi_detail(self, poi_id):
        poi = self.poi_repository.get_detail(poi_id)
        if not poi:
            raise ValueError("POI not found.")
        return poi

