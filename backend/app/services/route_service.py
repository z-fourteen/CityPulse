from app.repositories.review_repository import ReviewRepository
from app.repositories.route_repository import RouteRepository


class RouteService:
    """Route browsing and detail business service."""

    def __init__(self, route_repository=None, review_repository=None):
        self.route_repository = route_repository or RouteRepository()
        self.review_repository = review_repository or ReviewRepository()

    def list_routes(self, city_id=None, theme_id=None, sort_by="hot"):
        if sort_by not in {"hot", "latest", "rating"}:
            raise ValueError("sort_by must be one of: hot, latest, rating.")
        return self.route_repository.list_published(city_id=city_id, theme_id=theme_id, sort_by=sort_by)

    def get_route_detail(self, route_id, user_id=None, ip_address=None, record_view=True):
        route = self.route_repository.get_detail(route_id)
        if not route:
            raise ValueError("Route not found or not published.")

        if record_view:
            self.route_repository.add_view_log(route_id, user_id=user_id, ip_address=ip_address)

        return {
            "route": route,
            "pois": self.route_repository.list_route_pois(route_id),
            "reviews": self.review_repository.list_by_route(route_id),
        }
