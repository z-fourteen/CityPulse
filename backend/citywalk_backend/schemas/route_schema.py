from pydantic import BaseModel


class RouteSummaryDTO(BaseModel):
    route_id: int
    route_name: str
    city_name: str
    theme_name: str
    popularity_score: float

