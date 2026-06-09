from pydantic import BaseModel


class UserDTO(BaseModel):
    user_id: int
    username: str
    role: str

