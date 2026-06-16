import re

from pymysql.err import IntegrityError

from citywalk_backend.core.security import has_role, hash_password, verify_password
from citywalk_backend.repositories.user_repository import UserRepository


MAINLAND_CHINA_MOBILE_PATTERN = re.compile(r"^1[3-9]\d{9}$")


class AuthService:
    """User authentication, registration, and role checking service."""

    def __init__(self, user_repository=None):
        self.user_repository = user_repository or UserRepository()

    def login(self, username, password):
        user = self.user_repository.get_by_username(username.strip())
        if not user or not verify_password(password, user["password"]):
            raise ValueError("Invalid username or password.")

        self.user_repository.update_last_login(user["user_id"])
        return {
            "user_id": user["user_id"],
            "username": user["username"],
            "avatar_url": user.get("avatar_url"),
            "role": user["role"],
        }

    def register(self, username, password, phone_number):
        username = username.strip()
        phone_number = phone_number.strip()

        if not username:
            raise ValueError("Username is required.")
        if not phone_number:
            raise ValueError("Phone number is required.")
        if not MAINLAND_CHINA_MOBILE_PATTERN.fullmatch(phone_number):
            raise ValueError("Phone number must be a valid mainland China mobile number.")
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters.")

        try:
            user_id = self.user_repository.create(
                username=username,
                password=hash_password(password),
                phone_number=phone_number,
                role="user",
            )
        except IntegrityError as exc:
            raise ValueError("Username or phone number already exists.") from exc

        return {
            "user_id": user_id,
            "username": username,
            "avatar_url": None,
            "role": "user",
        }

    def require_role(self, user_role, required_role):
        if not has_role(user_role, required_role):
            raise PermissionError(f"Role '{required_role}' is required.")
        return True

    def update_avatar(self, user_id, avatar_url):
        if not user_id:
            raise ValueError("User id is required.")
        if not avatar_url:
            raise ValueError("Avatar path is required.")
        affected = self.user_repository.update_avatar(user_id, avatar_url)
        if affected == 0:
            raise ValueError("User not found.")
        return avatar_url
