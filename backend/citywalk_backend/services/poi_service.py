from citywalk_backend.repositories.poi_repository import POIRepository


class POIService:
    """POI search and detail business service."""

    USER_DISCOVERED_CATEGORY = "用户发现"

    def __init__(self, poi_repository=None):
        self.poi_repository = poi_repository or POIRepository()

    def search_pois(self, city_id=None, category_id=None, keyword=None, limit=None):
        return self.poi_repository.search(
            city_id=city_id,
            category_id=category_id,
            keyword=keyword,
            limit=limit,
        )

    def list_pois_by_category(self, category_id):
        if category_id is None:
            raise ValueError("category_id is required.")
        return self.poi_repository.list_by_category(category_id)

    def get_poi_detail(self, poi_id):
        poi = self.poi_repository.get_detail(poi_id)
        if not poi:
            raise ValueError("POI not found.")
        return poi

    def ensure_poi(self, city_id, poi_data):
        if city_id is None:
            raise ValueError("city_id is required.")
        if not poi_data:
            raise ValueError("poi_data is required.")

        existing_poi_id = poi_data.get("poi_id")
        if existing_poi_id:
            return int(existing_poi_id)

        poi_name = (poi_data.get("poi_name") or poi_data.get("display_name") or "").strip()
        address = (poi_data.get("address") or poi_name).strip()
        if not poi_name:
            raise ValueError("poi_name is required.")
        if not address:
            raise ValueError("address is required.")

        latitude = self._normalize_coordinate(poi_data.get("latitude"), 8)
        longitude = self._normalize_coordinate(poi_data.get("longitude"), 8)

        return self.poi_repository.find_or_create_from_map(
            city_id=city_id,
            poi_name=poi_name,
            latitude=latitude,
            longitude=longitude,
            address=address,
            description=(poi_data.get("description") or poi_name).strip(),
            image_url=poi_data.get("image_url"),
            category_name=poi_data.get("category_name"),
            fallback_category_name=self.USER_DISCOVERED_CATEGORY,
        )

    def _normalize_coordinate(self, value, digits):
        try:
            return f"{round(float(value), digits):.{digits}f}"
        except (TypeError, ValueError):
            raise ValueError("latitude and longitude are required.")
