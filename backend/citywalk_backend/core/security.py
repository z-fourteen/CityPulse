def has_role(user_role: str, required_role: str) -> bool:
    role_rank = {"user": 1, "editor": 2, "admin": 3}
    return role_rank.get(user_role, 0) >= role_rank.get(required_role, 0)

