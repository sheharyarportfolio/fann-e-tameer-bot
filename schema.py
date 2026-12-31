from pydantic import BaseModel, Field


class Item(BaseModel):
    name: str
    quantity: int = Field(ge=1, le=20)


class Order(BaseModel):
    items: list[Item]
    not_on_menu: list[str]


class ArchitectureProject(BaseModel):
    title: str
    location: str
    architect: str
    description: str
    key_features: list[str] = Field(default_factory=list)
    project_type: str = Field(default="architecture")
