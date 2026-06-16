from pydantic import BaseModel


class UserDTO(BaseModel):
    user_id: int
    username: str
    avatar_url: str | None = None
    role: str

