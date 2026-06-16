from pymysql.err import IntegrityError

from citywalk_backend.repositories.collection_repository import CollectionRepository
from citywalk_backend.services.stats_service import StatsService


class CollectionService:
    """Route collection business service."""

    def __init__(self, collection_repository=None, stats_service=None):
        self.collection_repository = collection_repository or CollectionRepository()
        self.stats_service = stats_service or StatsService()

    def list_user_collections(self, user_id):
        return self.collection_repository.list_by_user(user_id)

    def is_collected(self, user_id, route_id):
        return self.collection_repository.is_collected(user_id, route_id)

    def collect_route(self, user_id, route_id):
        try:
            affected = self.collection_repository.add(user_id, route_id)
        except IntegrityError:
            return 0
        if affected:
            self.stats_service.refresh_route_stats_cache_for_route(route_id)
        return affected

    def cancel_collection(self, user_id, route_id):
        affected = self.collection_repository.remove(user_id, route_id)
        if affected:
            self.stats_service.refresh_route_stats_cache_for_route(route_id)
        return affected
