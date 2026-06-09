from pathlib import Path
import sys


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.repositories.collection_repository import CollectionRepository
from app.repositories.poi_repository import POIRepository
from app.repositories.review_repository import ReviewRepository
from app.repositories.route_repository import RouteRepository
from app.repositories.stats_repository import StatsRepository
from app.repositories.user_repository import UserRepository


def assert_non_empty(value, name):
    if not value:
        raise AssertionError(f"{name} returned no data")
    return value


def main():
    routes = RouteRepository()
    pois = POIRepository()
    users = UserRepository()
    reviews = ReviewRepository()
    collections = CollectionRepository()
    stats = StatsRepository()

    route_list = assert_non_empty(routes.list_published(sort_by="hot"), "routes.list_published")
    first_route_id = route_list[0]["route_id"]
    route_detail = assert_non_empty(routes.get_detail(first_route_id), "routes.get_detail")
    route_pois = assert_non_empty(routes.list_route_pois(first_route_id), "routes.list_route_pois")

    poi_list = assert_non_empty(pois.search(city_id=1), "pois.search")
    poi_detail = assert_non_empty(pois.get_detail(poi_list[0]["poi_id"]), "pois.get_detail")
    category_pois = assert_non_empty(pois.list_by_category(1), "pois.list_by_category")

    user = assert_non_empty(users.get_by_username("alice"), "users.get_by_username")
    route_reviews = assert_non_empty(reviews.list_by_route(first_route_id), "reviews.list_by_route")
    user_collections = assert_non_empty(collections.list_by_user(user["user_id"]), "collections.list_by_user")

    top_routes = assert_non_empty(stats.top_routes(3), "stats.top_routes")
    top_pois = assert_non_empty(stats.top_pois(3), "stats.top_pois")

    print("Repository smoke test passed.")
    print(f"Published routes: {len(route_list)}")
    print(f"First route: {route_detail['route_name']}")
    print(f"Route POIs: {len(route_pois)}")
    print(f"First POI detail: {poi_detail['poi_name']}")
    print(f"Category POIs: {len(category_pois)}")
    print(f"Reviews: {len(route_reviews)}")
    print(f"User collections: {len(user_collections)}")
    print(f"Top routes: {len(top_routes)}")
    print(f"Top POIs: {len(top_pois)}")


if __name__ == "__main__":
    main()
