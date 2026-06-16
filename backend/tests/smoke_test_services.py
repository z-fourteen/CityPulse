from citywalk_backend.services.auth_service import AuthService
from citywalk_backend.services.collection_service import CollectionService
from citywalk_backend.services.poi_service import POIService
from citywalk_backend.services.review_service import ReviewService
from citywalk_backend.services.route_service import RouteService
from citywalk_backend.services.stats_service import StatsService
from client.widgets.explore_utils import normalize_heat_percent


def assert_non_empty(value, name):
    if not value:
        raise AssertionError(f"{name} returned no data")
    return value


def assert_raises(error_type, func, name):
    try:
        func()
    except error_type:
        return
    raise AssertionError(f"{name} did not raise {error_type.__name__}")


def main():
    auth_service = AuthService()
    route_service = RouteService()
    poi_service = POIService()
    review_service = ReviewService()
    collection_service = CollectionService()
    stats_service = StatsService()

    routes = assert_non_empty(route_service.list_routes(sort_by="hot"), "route_service.list_routes")
    route_id = routes[0]["route_id"]
    route_detail = route_service.get_route_detail(route_id, record_view=False)

    assert_non_empty(route_detail["route"], "route detail route")
    assert_non_empty(route_detail["pois"], "route detail pois")
    assert_non_empty(route_detail["reviews"], "route detail reviews")

    pois = assert_non_empty(poi_service.search_pois(city_id=1), "poi_service.search_pois")
    poi_detail = assert_non_empty(poi_service.get_poi_detail(pois[0]["poi_id"]), "poi_service.get_poi_detail")
    category_pois = assert_non_empty(poi_service.list_pois_by_category(1), "poi_service.list_pois_by_category")

    reviews = assert_non_empty(review_service.list_route_reviews(route_id), "review_service.list_route_reviews")
    collections = assert_non_empty(collection_service.list_user_collections(1), "collection_service.list_user_collections")
    if not collection_service.is_collected(1, collections[0]["route_id"]):
        raise AssertionError("collection_service.is_collected returned False for an existing collection")
    top_routes = assert_non_empty(stats_service.get_top_routes(3), "stats_service.get_top_routes")
    top_pois = assert_non_empty(stats_service.get_top_pois(3), "stats_service.get_top_pois")

    assert_raises(ValueError, lambda: route_service.list_routes(sort_by="unknown"), "invalid sort")
    assert_raises(ValueError, lambda: auth_service.login("alice", "__wrong_password__"), "invalid login")
    assert_raises(ValueError, lambda: review_service.submit_review(1, route_id, 6, "bad rating"), "invalid rating")
    if normalize_heat_percent(0, 0) != 0:
        raise AssertionError("heat normalization should return 0 when max_score is 0")
    if normalize_heat_percent(5, 0) != 0:
        raise AssertionError("heat normalization should not divide by zero when all scores are 0")

    print("Service smoke test passed.")
    print(f"Routes: {len(routes)}")
    print(f"Route detail POIs: {len(route_detail['pois'])}")
    print(f"POI detail: {poi_detail['poi_name']}")
    print(f"Category POIs: {len(category_pois)}")
    print(f"Reviews: {len(reviews)}")
    print(f"Collections: {len(collections)}")
    print("Collection status check: ok")
    print(f"Top routes: {len(top_routes)}")
    print(f"Top POIs: {len(top_pois)}")


if __name__ == "__main__":
    main()

