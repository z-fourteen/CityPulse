from citywalk_backend.core.security import has_role
from citywalk_backend.repositories.user_repository import UserRepository


class AuthService:
    """User authentication and role checking service."""

    def __init__(self, user_repository=None):
        self.user_repository = user_repository or UserRepository()

    def login(self, username, password):
        user = self.user_repository.get_by_username(username)
        if not user or user["password"] != password:
            raise ValueError("Invalid username or password.")

        self.user_repository.update_last_login(user["user_id"])
        return {
            "user_id": user["user_id"],
            "username": user["username"],
            "role": user["role"],
        }

    def require_role(self, user_role, required_role):
        if not has_role(user_role, required_role):
            raise PermissionError(f"Role '{required_role}' is required.")
        return True

