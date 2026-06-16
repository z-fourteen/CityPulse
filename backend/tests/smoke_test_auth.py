from citywalk_backend.db.connection import get_connection
from citywalk_backend.services.auth_service import AuthService


def assert_raises(error_type, func, name):
    try:
        func()
    except error_type:
        return
    raise AssertionError(f"{name} did not raise {error_type.__name__}")


def main():
    auth = AuthService()
    alice = auth.login("alice", "citypulse123")
    if alice["username"] != "alice":
        raise AssertionError("alice login failed")
    if "avatar_url" not in alice:
        raise AssertionError("alice login should return avatar_url")

    assert_raises(ValueError, lambda: auth.login("alice", "wrong-password"), "wrong password")

    connection = get_connection()

    try:
        invalid_phone_numbers = [
            "12345",
            "12900009999",
            "199abc99999",
            "23800009999",
        ]
        for invalid_phone in invalid_phone_numbers:
            assert_raises(
                ValueError,
                lambda invalid_phone=invalid_phone: auth.register(
                    f"auth_bad_phone_{invalid_phone}",
                    "citypulse123",
                    invalid_phone,
                ),
                f"invalid phone {invalid_phone}",
            )

        registered = auth.register("auth_test_user", "citypulse123", "13900009999")
        if registered["role"] != "user":
            raise AssertionError("registered user role should be user")
        if registered["avatar_url"] is not None:
            raise AssertionError("registered user avatar_url should default to None")

        logged_in = auth.login("auth_test_user", "citypulse123")
        if logged_in["username"] != "auth_test_user":
            raise AssertionError("registered user login failed")
        if "avatar_url" not in logged_in:
            raise AssertionError("registered user login should return avatar_url")
    finally:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM `User` WHERE `username` = %s", ("auth_test_user",))
            connection.commit()
        connection.close()

    print("Auth smoke test passed.")
    print("Demo login: alice / citypulse123")


if __name__ == "__main__":
    main()
