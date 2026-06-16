from citywalk_backend.repositories.review_repository import ReviewRepository
from citywalk_backend.repositories.route_repository import RouteRepository
from citywalk_backend.core.security import has_role
from citywalk_backend.db.transaction import transaction


class RouteService:
    """Route browsing and detail business service."""

    def __init__(self, route_repository=None, review_repository=None):
        self.route_repository = route_repository or RouteRepository()
        self.review_repository = review_repository or ReviewRepository()

    def list_routes(self, city_id=None, theme_id=None, sort_by="hot"):
        if sort_by not in {"hot", "latest", "updated", "rating"}:
            raise ValueError("sort_by must be one of: hot, latest, updated, rating.")
        return self.route_repository.list_published(city_id=city_id, theme_id=theme_id, sort_by=sort_by)

    def list_created_routes(self, user_id, published_only=False):
        return self.route_repository.list_by_creator(user_id, published_only=published_only)

    def list_route_poi_summaries(self, route_ids, limit_per_route=4):
        return self.route_repository.list_poi_summaries_for_routes(
            route_ids,
            limit_per_route=limit_per_route,
        )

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

    def create_route(self, user, route_data, poi_items):
        self._require_login(user)
        self._validate_poi_items(poi_items)

        with transaction() as cursor:
            route_id = self.route_repository.create_route(
                route_name=route_data["route_name"],
                theme_id=route_data["theme_id"],
                city_id=route_data["city_id"],
                description=route_data.get("description"),
                cover_image_url=route_data.get("cover_image_url"),
                creator_id=user["user_id"],
                status="pending",
                total_distance=route_data.get("total_distance", 0),
                estimated_duration=route_data.get("estimated_duration", 0),
                cursor=cursor,
            )
            self.route_repository.upsert_route_detail(
                route_id,
                detail_description=route_data.get("detail_description"),
                cultural_background=route_data.get("cultural_background"),
                tips=route_data.get("tips"),
                cursor=cursor,
            )
            self._insert_route_pois(route_id, poi_items, cursor)
            return route_id

    def edit_route(self, user, route_id, route_data, poi_items):
        self._require_route_owner_or_admin(user, route_id)
        is_admin = has_role(user.get("role"), "admin")
        self._validate_poi_items(poi_items)

        with transaction() as cursor:
            self.route_repository.update_route(
                route_id=route_id,
                route_name=route_data["route_name"],
                theme_id=route_data["theme_id"],
                city_id=route_data["city_id"],
                description=route_data.get("description"),
                cover_image_url=route_data.get("cover_image_url"),
                total_distance=route_data.get("total_distance", 0),
                estimated_duration=route_data.get("estimated_duration", 0),
                cursor=cursor,
            )
            self.route_repository.upsert_route_detail(
                route_id,
                detail_description=route_data.get("detail_description"),
                cultural_background=route_data.get("cultural_background"),
                tips=route_data.get("tips"),
                cursor=cursor,
            )
            self.route_repository.delete_route_pois(route_id, cursor=cursor)
            self._insert_route_pois(route_id, poi_items, cursor)
            if not is_admin:
                self.route_repository.update_status(route_id, "pending", cursor=cursor)
            return route_id

    def submit_route_for_audit(self, user, route_id):
        self._require_route_owner_or_admin(user, route_id)
        with transaction() as cursor:
            return self.route_repository.update_status(route_id, "pending", cursor=cursor)

    def audit_route(self, admin_user, route_id, approved=True):
        self._require_role(admin_user, "admin")
        target_status = "published" if approved else "draft"
        with transaction() as cursor:
            affected_rows = self.route_repository.update_pending_status(route_id, target_status, cursor=cursor)
        if affected_rows == 0:
            raise ValueError("Route is not pending or does not exist.")
        return affected_rows

    def archive_route(self, user, route_id):
        self._require_role(user, "admin")
        with transaction() as cursor:
            return self.route_repository.update_status(route_id, "archived", cursor=cursor)

    def _insert_route_pois(self, route_id, poi_items, cursor):
        for index, item in enumerate(poi_items, start=1):
            self.route_repository.add_route_poi(
                route_id=route_id,
                poi_id=item["poi_id"],
                sequence_order=index,
                segment_distance=item.get("segment_distance", 0),
                estimated_time=item.get("estimated_time", 0),
                note=item.get("note"),
                cursor=cursor,
            )

    def _validate_poi_items(self, poi_items):
        if not poi_items:
            raise ValueError("A route must contain at least one POI.")
        for item in poi_items:
            if "poi_id" not in item:
                raise ValueError("Each route POI item must contain poi_id.")

    def _require_login(self, user):
        if not user or not user.get("user_id"):
            raise PermissionError("Login is required.")

    def _require_role(self, user, required_role):
        if not user or not has_role(user.get("role"), required_role):
            raise PermissionError(f"Role '{required_role}' is required.")

    def _require_route_owner_or_admin(self, user, route_id):
        self._require_login(user)
        if has_role(user.get("role"), "admin"):
            return

        route = self.route_repository.get_route_for_permission(route_id)
        if not route:
            raise ValueError("Route not found.")
        if route["creator_id"] != user["user_id"]:
            raise PermissionError("Only the route creator or an admin can edit this route.")

