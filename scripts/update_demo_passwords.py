from citywalk_backend.core.security import hash_password
from citywalk_backend.db.connection import get_cursor


DEMO_PASSWORD = "citypulse123"
DEMO_USERS = ("alice", "bob_editor", "admin")


def main():
    sql = """
        UPDATE `User`
        SET `password` = %s
        WHERE `username` = %s
    """
    with get_cursor(commit=True) as cursor:
        updated = 0
        for username in DEMO_USERS:
            cursor.execute(sql, (hash_password(DEMO_PASSWORD), username))
            updated += cursor.rowcount
        print(f"Updated demo passwords for {updated} users.")
        print(f"Demo password: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
