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

    def refresh_route_stats_cache_for_route(self, route_id, cursor=None):
        self.stats_repository.refresh_route_stats_cache_for_route(route_id, cursor=cursor)

    def increment_route_view_count(self, route_id, delta=1):
        self.stats_repository.increment_route_view_count(route_id, delta=delta)

    def increment_route_collect_count(self, route_id, delta=1):
        self.stats_repository.increment_route_collect_count(route_id, delta=delta)

    def refresh_route_review_stats(self, route_id):
        self.stats_repository.refresh_route_review_stats(route_id)

