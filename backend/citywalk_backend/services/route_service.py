from citywalk_backend.core.security import has_role
from citywalk_backend.db.transaction import transaction
from citywalk_backend.repositories.poi_repository import POIRepository
from citywalk_backend.repositories.review_repository import ReviewRepository
from citywalk_backend.repositories.route_repository import RouteRepository
from citywalk_backend.repositories.theme_repository import ThemeRepository
from citywalk_backend.services.poi_service import POIService
from citywalk_backend.services.stats_service import StatsService


class RouteService:
    """Route browsing and detail business service."""

    def __init__(self, route_repository=None, review_repository=None, theme_repository=None, poi_service=None, stats_service=None):
        self.route_repository = route_repository or RouteRepository()
        self.review_repository = review_repository or ReviewRepository()
        self.theme_repository = theme_repository or ThemeRepository()
        self.poi_service = poi_service or POIService(POIRepository())
        self.stats_service = stats_service or StatsService()

    def list_routes(self, city_id=None, theme_id=None, sort_by="hot", limit=None, offset=0):
        if sort_by not in {"hot", "latest", "updated", "rating"}:
            raise ValueError("sort_by must be one of: hot, latest, updated, rating.")
        return self.route_repository.list_published(
            city_id=city_id,
            theme_id=theme_id,
            sort_by=sort_by,
            limit=limit,
            offset=offset,
        )

    def list_routes_light(self, city_id=None, theme_id=None, sort_by="updated", limit=None, offset=0):
        if sort_by not in {"latest", "updated"}:
            raise ValueError("sort_by must be one of: latest, updated.")
        return self.route_repository.list_published_light(
            city_id=city_id,
            theme_id=theme_id,
            sort_by=sort_by,
            limit=limit,
            offset=offset,
        )

    def search_routes(self, keyword, city_id=None, theme_id=None, limit=20, offset=0):
        keyword = (keyword or "").strip()
        if len(keyword) < 2:
            return []
        return self.route_repository.search_published(
            keyword=keyword,
            city_id=city_id,
            theme_id=theme_id,
            limit=limit,
            offset=offset,
        )

    def list_created_routes(self, user_id, published_only=False):
        return self.route_repository.list_by_creator(user_id, published_only=published_only)

    def list_pending_routes(self, admin_user):
        self._require_role(admin_user, "admin")
        return self.route_repository.list_pending()

    def list_route_poi_summaries(self, route_ids, limit_per_route=4):
        return self.route_repository.list_poi_summaries_for_routes(
            route_ids,
            limit_per_route=limit_per_route,
        )

    def list_route_pois_for_routes(self, route_ids):
        return self.route_repository.list_route_pois_for_routes(route_ids)

    def list_routes_by_poi(self, poi_id, limit=12):
        return self.route_repository.list_routes_by_poi(poi_id, limit=limit)

    def get_route_detail_base(self, route_id, user_id=None, ip_address=None, record_view=True):
        route = self.route_repository.get_detail_base(route_id)
        if not route:
            raise ValueError("Route not found or not published.")
        if record_view:
            affected = self.route_repository.add_view_log(route_id, user_id=user_id, ip_address=ip_address)
            if affected:
                self.stats_service.increment_route_view_count(route_id)
        return route

    def get_route_pois(self, route_id):
        return self.route_repository.list_route_pois(route_id)

    def get_route_reviews(self, route_id, limit=None, offset=0):
        return self.review_repository.list_by_route(route_id, limit=limit, offset=offset)

    def get_route_detail(self, route_id, user_id=None, ip_address=None, record_view=True):
        route = self.get_route_detail_base(
            route_id,
            user_id=user_id,
            ip_address=ip_address,
            record_view=record_view,
        )
        return {
            "route": route,
            "pois": self.route_repository.list_route_pois(route_id),
            "reviews": self.review_repository.list_by_route(route_id, limit=20, offset=0),
        }

    def get_route_detail_for_admin(self, admin_user, route_id):
        self._require_role(admin_user, "admin")
        route = self.route_repository.get_detail_for_admin(route_id)
        if not route:
            raise ValueError("Route not found.")
        return {
            "route": route,
            "pois": self.route_repository.list_route_pois(route_id),
            "reviews": [],
        }

    def create_route(self, user, route_data, poi_items):
        self._require_login(user)
        self._validate_poi_items(poi_items)
        self._validate_theme_fields(route_data)

        with transaction() as cursor:
            route_id = self.route_repository.create_route(
                route_name=route_data["route_name"],
                theme_id=route_data["theme_id"],
                city_id=route_data["city_id"],
                requested_theme_name=route_data.get("requested_theme_name"),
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
            self.stats_service.refresh_route_stats_cache_for_route(route_id, cursor=cursor)
        return route_id

    def edit_route(self, user, route_id, route_data, poi_items):
        is_admin = has_role(user.get("role"), "admin")
        self._validate_poi_items(poi_items)
        self._validate_theme_fields(route_data)

        with transaction() as cursor:
            self._require_route_owner_or_admin(user, route_id, cursor=cursor)
            self.route_repository.update_route(
                route_id=route_id,
                route_name=route_data["route_name"],
                theme_id=route_data["theme_id"],
                city_id=route_data["city_id"],
                requested_theme_name=route_data.get("requested_theme_name"),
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
            self.stats_service.refresh_route_stats_cache_for_route(route_id, cursor=cursor)
        return route_id

    def submit_route_for_audit(self, user, route_id):
        with transaction() as cursor:
            self._require_route_owner_or_admin(user, route_id, cursor=cursor)
            affected = self.route_repository.update_status(route_id, "pending", cursor=cursor)
            if affected:
                self.stats_service.refresh_route_stats_cache_for_route(route_id, cursor=cursor)
        return affected

    def audit_route(self, admin_user, route_id, approved=True):
        self._require_role(admin_user, "admin")
        target_status = "published" if approved else "draft"
        with transaction() as cursor:
            if approved:
                self._resolve_requested_theme(route_id, cursor)
            affected_rows = self.route_repository.update_pending_status(route_id, target_status, cursor=cursor)
            if affected_rows:
                self.stats_service.refresh_route_stats_cache_for_route(route_id, cursor=cursor)
        if affected_rows == 0:
            raise ValueError("Route is not pending or does not exist.")
        return affected_rows

    def archive_route(self, user, route_id):
        self._require_role(user, "admin")
        with transaction() as cursor:
            affected = self.route_repository.update_status(route_id, "archived", cursor=cursor)
            if affected:
                self.stats_service.refresh_route_stats_cache_for_route(route_id, cursor=cursor)
        return affected

    def _insert_route_pois(self, route_id, poi_items, cursor):
        for index, item in enumerate(poi_items, start=1):
            poi_id = item.get("poi_id")
            if not poi_id:
                poi_id = self.poi_service.ensure_poi(item.get("city_id"), item)
            self.route_repository.add_route_poi(
                route_id=route_id,
                poi_id=poi_id,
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
            if item.get("poi_id"):
                continue
            if item.get("city_id") is None:
                raise ValueError("Each route POI item without poi_id must contain city_id.")
            if not (item.get("poi_name") or item.get("display_name")):
                raise ValueError("Each route POI item without poi_id must contain poi_name.")
            if item.get("latitude") in (None, "") or item.get("longitude") in (None, ""):
                raise ValueError("Each route POI item without poi_id must contain latitude and longitude.")

    def _validate_theme_fields(self, route_data):
        theme_id = route_data.get("theme_id")
        requested_theme_name = (route_data.get("requested_theme_name") or "").strip()
        if theme_id and requested_theme_name:
            raise ValueError("Cannot submit both theme_id and requested_theme_name.")
        if not theme_id and not requested_theme_name:
            raise ValueError("Either theme_id or requested_theme_name is required.")

    def _resolve_requested_theme(self, route_id, cursor):
        route = self.route_repository.get_route_for_permission(route_id, cursor=cursor)
        if not route:
            raise ValueError("Route not found.")
        requested_theme_name = (route.get("requested_theme_name") or "").strip()
        if not requested_theme_name:
            return

        existing = self.theme_repository.get_by_name(requested_theme_name, cursor=cursor)
        if existing:
            theme_id = existing["theme_id"]
        else:
            theme_id = self.theme_repository.create_theme(
                requested_theme_name,
                theme_description=f"由用户投稿路线审核通过后新增的主题：{requested_theme_name}",
                cursor=cursor,
            )
        self.route_repository.update_theme(route_id, theme_id, requested_theme_name=None, cursor=cursor)

    def _require_login(self, user):
        if not user or not user.get("user_id"):
            raise PermissionError("Login is required.")

    def _require_role(self, user, required_role):
        if not user or not has_role(user.get("role"), required_role):
            raise PermissionError(f"Role '{required_role}' is required.")

    def _require_route_owner_or_admin(self, user, route_id, cursor=None):
        self._require_login(user)
        if has_role(user.get("role"), "admin"):
            return

        route = self.route_repository.get_route_for_permission(route_id, cursor=cursor)
        if not route:
            raise ValueError("Route not found.")
        if route["creator_id"] != user["user_id"]:
            raise PermissionError("Only the route creator or an admin can edit this route.")
