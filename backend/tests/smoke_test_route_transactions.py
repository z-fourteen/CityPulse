from contextlib import contextmanager
from citywalk_backend.db.connection import get_connection
from citywalk_backend.services import route_service as route_service_module
from citywalk_backend.services.route_service import RouteService


def main():
    connection = get_connection()
    original_transaction = route_service_module.transaction

    @contextmanager
    def rollback_transaction():
        with connection.cursor() as cursor:
            yield cursor

    route_service_module.transaction = rollback_transaction

    owner_user = {"user_id": 2, "username": "bob_editor", "role": "user"}
    other_user = {"user_id": 1, "username": "alice", "role": "user"}
    admin_user = {"user_id": 3, "username": "admin", "role": "admin"}

    route_data = {
        "route_name": "transaction test loop",
        "theme_id": 2,
        "city_id": 1,
        "description": "A temporary route for transaction smoke test.",
        "cover_image_url": "/image/routes/transaction-test.jpg",
        "status": "draft",
        "total_distance": 2.4,
        "estimated_duration": 80,
        "detail_description": "This route will be rolled back after the test.",
        "cultural_background": "Used to verify service transaction boundaries.",
        "tips": "Not shown to real users.",
    }
    poi_items = [
        {"poi_id": 1, "segment_distance": 0, "estimated_time": 0, "note": "start"},
        {"poi_id": 2, "segment_distance": 1.1, "estimated_time": 25, "note": "middle"},
        {"poi_id": 1, "segment_distance": 1.3, "estimated_time": 30, "note": "back to start"},
    ]

    try:
        service = RouteService()
        route_id = service.create_route(owner_user, route_data, poi_items)

        with connection.cursor() as cursor:
            cursor.execute("SELECT `status` FROM `Route` WHERE `route_id` = %s", (route_id,))
            created_route = cursor.fetchone()
            cursor.execute(
                """
                SELECT `poi_id`, `sequence_order`
                FROM `Route_POI`
                WHERE `route_id` = %s
                ORDER BY `sequence_order`
                """,
                (route_id,),
            )
            created_pois = cursor.fetchall()

        if created_route["status"] != "pending":
            raise AssertionError("Created route status should be pending.")
        if [row["poi_id"] for row in created_pois] != [1, 2, 1]:
            raise AssertionError("Route_POI should allow duplicated POI in one route.")

        try:
            service.edit_route(other_user, route_id, route_data, poi_items)
        except PermissionError:
            pass
        else:
            raise AssertionError("Non-owner user should not be allowed to edit another user's route.")

        service.edit_route(owner_user, route_id, route_data, poi_items)
        service.audit_route(admin_user, route_id, approved=True)

        with connection.cursor() as cursor:
            cursor.execute("SELECT `status` FROM `Route` WHERE `route_id` = %s", (route_id,))
            audited_route = cursor.fetchone()

        if audited_route["status"] != "published":
            raise AssertionError("Audited route status should be published.")

        print("Route transaction smoke test passed.")
        print(f"Temporary route id: {route_id}")
        print("Duplicated POI sequence: [1, 2, 1]")
        print("Ownership check: non-owner edit rejected, owner edit allowed")
        print("Audit transition: pending -> published")
        print("Rolling back temporary writes.")
    finally:
        connection.rollback()
        connection.close()
        route_service_module.transaction = original_transaction


if __name__ == "__main__":
    main()

