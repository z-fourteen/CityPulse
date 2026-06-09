from pydantic import BaseModel


class POISummaryDTO(BaseModel):
    poi_id: int
    poi_name: str
    city_name: str
    category_name: str

