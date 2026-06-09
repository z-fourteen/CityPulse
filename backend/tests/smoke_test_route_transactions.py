from contextlib import contextmanager
from pathlib import Path
import sys


BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.connection import get_connection
from app.services import route_service as route_service_module
from app.services.route_service import RouteService


def main():
    connection = get_connection()
    original_transaction = route_service_module.transaction

    @contextmanager
    def rollback_transaction():
        with connection.cursor() as cursor:
            yield cursor

    route_service_module.transaction = rollback_transaction

    editor_user = {"user_id": 2, "username": "bob_editor", "role": "editor"}
    admin_user = {"user_id": 3, "username": "admin", "role": "admin"}

    route_data = {
        "route_name": "事务测试环线",
        "theme_id": 2,
        "city_id": 1,
        "description": "用于验证事务创建的测试路线。",
        "cover_image_url": "/image/routes/transaction-test.jpg",
        "status": "draft",
        "total_distance": 2.4,
        "estimated_duration": 80,
        "detail_description": "这条路线会在测试结束后回滚。",
        "cultural_background": "用于验证服务层事务边界。",
        "tips": "无需展示给真实用户。",
    }
    poi_items = [
        {"poi_id": 1, "segment_distance": 0, "estimated_time": 0, "note": "起点"},
        {"poi_id": 2, "segment_distance": 1.1, "estimated_time": 25, "note": "中途点"},
        {"poi_id": 1, "segment_distance": 1.3, "estimated_time": 30, "note": "终点回到起点"},
    ]

    try:
        service = RouteService()
        route_id = service.create_route(editor_user, route_data, poi_items)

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

        if created_route["status"] != "draft":
            raise AssertionError("Created route status should be draft.")
        if [row["poi_id"] for row in created_pois] != [1, 2, 1]:
            raise AssertionError("Route_POI should allow duplicated POI in one route.")

        service.submit_route_for_audit(editor_user, route_id)
        service.audit_route(admin_user, route_id, approved=True)

        with connection.cursor() as cursor:
            cursor.execute("SELECT `status` FROM `Route` WHERE `route_id` = %s", (route_id,))
            audited_route = cursor.fetchone()

        if audited_route["status"] != "published":
            raise AssertionError("Audited route status should be published.")

        print("Route transaction smoke test passed.")
        print(f"Temporary route id: {route_id}")
        print("Duplicated POI sequence: [1, 2, 1]")
        print("Audit transition: draft -> pending -> published")
        print("Rolling back temporary writes.")
    finally:
        connection.rollback()
        connection.close()
        route_service_module.transaction = original_transaction


if __name__ == "__main__":
    main()
