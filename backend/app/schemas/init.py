from pydantic import BaseModel


class UTD24InitResponse(BaseModel):
    inserted: int
    updated: int
    total: int
