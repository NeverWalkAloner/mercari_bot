from pydantic import BaseModel


class Product(BaseModel):
    name: str
    price: float
    condition: str = "Unknown"
    url: str
