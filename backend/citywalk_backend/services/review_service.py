from citywalk_backend.repositories.review_repository import ReviewRepository
from citywalk_backend.services.stats_service import StatsService


class ReviewService:
    """Route review business service."""

    def __init__(self, review_repository=None, stats_service=None):
        self.review_repository = review_repository or ReviewRepository()
        self.stats_service = stats_service or StatsService()

    def list_route_reviews(self, route_id, limit=None, offset=0):
        return self.review_repository.list_by_route(route_id, limit=limit, offset=offset)

    def submit_review(self, user_id, route_id, rating, comment):
        if rating < 0 or rating > 5:
            raise ValueError("rating must be between 0 and 5.")
        affected = self.review_repository.upsert(
            route_id=route_id,
            user_id=user_id,
            rating=rating,
            comment=comment,
        )
        if affected:
            self.stats_service.refresh_route_stats_cache_for_route(route_id)
        return affected
