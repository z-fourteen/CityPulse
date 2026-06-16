from citywalk_backend.repositories.stats_repository import StatsRepository


class StatsService:
    """Statistic query business service."""

    def __init__(self, stats_repository=None):
        self.stats_repository = stats_repository or StatsRepository()

    def get_top_routes(self, limit=10):
        return self.stats_repository.top_routes(limit)

    def get_top_pois(self, limit=10):
        return self.stats_repository.top_pois(limit)

    def refresh_route_stats_cache(self):
        self.stats_repository.refresh_route_stats_cache()

    def refresh_route_stats_cache_for_route(self, route_id):
        self.stats_repository.refresh_route_stats_cache_for_route(route_id)

