import uuid

from citywalk_backend.services.auth_service import AuthService
from citywalk_backend.services.city_service import CityService
from citywalk_backend.services.collection_service import CollectionService
from citywalk_backend.services.poi_service import POIService
from citywalk_backend.services.review_service import ReviewService
from citywalk_backend.services.route_service import RouteService
from citywalk_backend.services.theme_service import ThemeService


class ApiError(Exception):
    def __init__(self, code, message, status=400, details=None):
        super().__init__(message)
        self.code = code
        self.status = status
        self.details = details or {}


def unwrap_data(response):
    if response.get("code") != 0:
        raise ApiError(
            response.get("error_code", "INTERNAL_ERROR"),
            response.get("message", "Unknown API error."),
            status=response.get("status", 500),
            details=response.get("details") or {},
        )
    return response.get("data")


class LocalApiClient:
    def __init__(self):
        self.auth_service = AuthService()
        self.city_service = CityService()
        self.collection_service = CollectionService()
        self.poi_service = POIService()
        self.review_service = ReviewService()
        self.route_service = RouteService()
        self.theme_service = ThemeService()

    def post_auth_login(self, payload):
        return self._handle(
            lambda: self.auth_service.login(
                (payload or {}).get("username", ""),
                (payload or {}).get("password", ""),
            )
        )

    def post_auth_register(self, payload):
        return self._handle(
            lambda: self.auth_service.register(
                (payload or {}).get("username", ""),
                (payload or {}).get("password", ""),
                (payload or {}).get("phone_number", ""),
            ),
            status=201,
        )

    def patch_user_avatar(self, user_id, payload):
        return self._handle(
            lambda: self.auth_service.update_avatar(
                user_id,
                (payload or {}).get("avatar_url"),
            )
        )

    def get_home_bootstrap(self, query):
        query = query or {}

        def action():
            user_id = query.get("user_id")
            sort_by = query.get("sort_by", "updated")
            if sort_by == "hot":
                routes = self.route_service.list_routes(
                    sort_by=sort_by,
                    limit=query.get("limit"),
                    offset=query.get("offset", 0),
                )
            else:
                routes = self.route_service.list_routes_light(
                    sort_by=sort_by,
                    limit=query.get("limit"),
                    offset=query.get("offset", 0),
                )
            route_ids = [route["route_id"] for route in routes]
            return {
                "routes": routes,
                "route_poi_summaries": self.route_service.list_route_poi_summaries(route_ids),
                "common_cities": self.city_service.list_user_published_cities(user_id),
                "hot_cities": self.city_service.list_hot_cities(limit=query.get("hot_city_limit", 12)),
                "all_cities": self.city_service.list_all_cities(),
                "themes": self.theme_service.list_themes(),
            }

        return self._handle(action)

    def get_explore_bootstrap(self, query):
        query = query or {}

        def action():
            routes = self.route_service.list_routes_light(
                sort_by=query.get("sort_by", "updated"),
                limit=query.get("limit"),
                offset=query.get("offset", 0),
            )
            route_ids = [route["route_id"] for route in routes]
            return {
                "routes": routes,
                "route_pois": self.route_service.list_route_pois_for_routes(route_ids),
            }

        return self._handle(action)

    def get_route_search(self, query):
        query = query or {}

        def action():
            routes = self.route_service.search_routes(
                keyword=query.get("keyword", ""),
                city_id=query.get("city_id"),
                theme_id=query.get("theme_id"),
                limit=query.get("limit", 20),
                offset=query.get("offset", 0),
            )
            route_ids = [route["route_id"] for route in routes]
            return {
                "routes": routes,
                "route_poi_summaries": self.route_service.list_route_poi_summaries(route_ids),
            }

        return self._handle(action)

    def get_routes_by_poi(self, poi_id, query):
        query = query or {}
        return self._handle(
            lambda: self._page(
                self.route_service.list_routes_by_poi(poi_id, limit=query.get("limit", 12)),
                limit=query.get("limit", 12),
                offset=0,
            )
        )

    def get_route_detail(self, route_id, query):
        query = query or {}

        def action():
            route = self.route_service.get_route_detail_base(
                route_id,
                user_id=query.get("user_id"),
                ip_address=query.get("ip_address"),
                record_view=query.get("record_view", True),
            )
            return {
                "route": route,
                "pois": self.route_service.get_route_pois(route_id),
                "is_collected": self.collection_service.is_collected(
                    query.get("user_id"),
                    route_id,
                ) if query.get("user_id") is not None else False,
            }

        return self._handle(action)

    def get_route_reviews(self, route_id, query):
        query = query or {}
        return self._handle(
            lambda: self._page(
                self.review_service.list_route_reviews(
                    route_id,
                    limit=query.get("limit"),
                    offset=query.get("offset", 0),
                ),
                limit=query.get("limit"),
                offset=query.get("offset", 0),
            )
        )

    def put_route_collection(self, route_id, payload):
        payload = payload or {}

        def action():
            user_id = payload.get("user_id")
            if payload.get("collected", True):
                affected = self.collection_service.collect_route(user_id, route_id)
            else:
                affected = self.collection_service.cancel_collection(user_id, route_id)
            return {
                "route_id": route_id,
                "user_id": user_id,
                "collected": bool(payload.get("collected", True)),
                "affected": affected,
            }

        return self._handle(action)

    def post_route_review(self, route_id, payload):
        payload = payload or {}
        return self._handle(
            lambda: self.review_service.submit_review(
                payload.get("user_id"),
                route_id,
                payload.get("rating"),
                payload.get("comment"),
            ),
            status=201,
        )

    def get_profile_bootstrap(self, query):
        query = query or {}

        def action():
            user_id = query.get("user_id")
            collections = self.collection_service.list_user_collections(user_id)
            created_routes = self.route_service.list_created_routes(
                user_id,
                published_only=query.get("published_only", False),
            )
            collection_route_ids = [route["route_id"] for route in collections]
            created_route_ids = [route["route_id"] for route in created_routes]
            return {
                "collections": collections,
                "collection_route_pois": self.route_service.list_route_pois_for_routes(collection_route_ids),
                "created_routes": created_routes,
                "created_route_pois": self.route_service.list_route_pois_for_routes(created_route_ids),
            }

        return self._handle(action)

    def get_publish_bootstrap(self, query):
        query = query or {}

        def action():
            city_id = query.get("city_id")
            return {
                "cities": self.city_service.list_all_cities(),
                "themes": self.theme_service.list_themes(),
                "pois": list(self.poi_service.search_pois(city_id=city_id) or []),
            }

        return self._handle(action)

    def get_city_pois(self, query):
        query = query or {}
        return self._handle(
            lambda: self._page(
                list(self.poi_service.search_pois(city_id=query.get("city_id")) or []),
                limit=None,
                offset=0,
            )
        )

    def post_ensure_poi(self, payload):
        payload = payload or {}
        return self._handle(
            lambda: {
                "poi_id": self.poi_service.ensure_poi(payload.get("city_id"), payload.get("poi_data")),
            },
            status=201,
        )

    def post_route_create(self, payload):
        payload = payload or {}
        return self._handle(
            lambda: {
                "route_id": self.route_service.create_route(
                    payload.get("current_user"),
                    payload.get("route_data"),
                    payload.get("poi_items") or [],
                )
            },
            status=201,
        )

    def get_pending_routes(self, current_user):
        return self._handle(lambda: self.route_service.list_pending_routes(current_user))

    def post_route_audit(self, route_id, payload):
        payload = payload or {}
        return self._handle(
            lambda: self.route_service.audit_route(
                payload.get("current_user"),
                route_id,
                approved=payload.get("approved", False),
            )
        )

    def _handle(self, action, status=200):
        request_id = self._request_id()
        try:
            return self._ok(action(), request_id=request_id, status=status)
        except PermissionError as exc:
            return self._error("FORBIDDEN", str(exc), request_id=request_id, status=403)
        except ValueError as exc:
            return self._error("BAD_REQUEST", str(exc), request_id=request_id, status=400)
        except Exception as exc:
            return self._error("INTERNAL_ERROR", str(exc), request_id=request_id, status=500)

    def _ok(self, data, request_id, status=200):
        return {
            "code": 0,
            "status": status,
            "message": "OK",
            "data": data,
            "request_id": request_id,
        }

    def _error(self, error_code, message, request_id, status=400, details=None):
        return {
            "code": 1,
            "status": status,
            "message": message,
            "error_code": error_code,
            "details": details or {},
            "data": None,
            "request_id": request_id,
        }

    def _page(self, items, limit, offset):
        count = len(items)
        return {
            "items": items,
            "page": {
                "limit": limit,
                "offset": offset,
                "count": count,
                "has_more": bool(limit and count >= limit),
            },
        }

    def _request_id(self):
        return f"local-{uuid.uuid4().hex[:12]}"


_API_CLIENT = None


def get_api_client():
    global _API_CLIENT
    if _API_CLIENT is None:
        _API_CLIENT = LocalApiClient()
    return _API_CLIENT
