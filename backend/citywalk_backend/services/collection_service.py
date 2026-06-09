from pymysql.err import IntegrityError

from citywalk_backend.repositories.collection_repository import CollectionRepository


class CollectionService:
    """Route collection business service."""

    def __init__(self, collection_repository=None):
        self.collection_repository = collection_repository or CollectionRepository()

    def list_user_collections(self, user_id):
        return self.collection_repository.list_by_user(user_id)

    def is_collected(self, user_id, route_id):
        return self.collection_repository.is_collected(user_id, route_id)

    def collect_route(self, user_id, route_id):
        try:
            return self.collection_repository.add(user_id, route_id)
        except IntegrityError:
            return 0

    def cancel_collection(self, user_id, route_id):
        return self.collection_repository.remove(user_id, route_id)

