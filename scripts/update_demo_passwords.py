from citywalk_backend.core.security import hash_password
from citywalk_backend.db.connection import get_cursor


DEMO_PASSWORD = "citypulse123"
DEMO_USERS = ("alice", "bob_editor", "admin")


def main():
    password_hash = hash_password(DEMO_PASSWORD)
    placeholders = ", ".join(["%s"] * len(DEMO_USERS))
    sql = f"""
        UPDATE `User`
        SET `password` = %s
        WHERE `username` IN ({placeholders})
    """
    with get_cursor(commit=True) as cursor:
        cursor.execute(sql, (password_hash, *DEMO_USERS))
        print(f"Updated demo passwords for {cursor.rowcount} users.")
        print(f"Demo password: {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
