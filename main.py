from enum import StrEnum

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, model_validator

app = FastAPI()


class Category(StrEnum):
    tea = "tea"
    snacks = "snacks"
    desserts = "desserts"
    appetizers = "appetizers"
    drinks = "drinks"


class MenuItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    # Optional: may be missing (or null). The default makes it not required.
    description: str | None = Field(default=None, max_length=1000)
    price: float = Field(gt=0)  # TODO Phase 2: switch to Decimal / Numeric(10, 2)
    category: Category
    # Plain bool with a default: only two states, and "available" is the sensible start.
    is_available: bool = True


class MenuItem(MenuItemCreate):
    id: int


class MenuItemPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=1000)
    price: float | None = Field(default=None, gt=0)
    category: Category | None = None
    is_available: bool | None = None

    @model_validator(mode="after")
    def reject_null_for_required_fields(self):
        # exclude_unset counts an explicit null as "set", so {"name": null}
        # would sail through. Only description may legitimately be cleared.
        for field_name in ("name", "price", "category", "is_available"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


items: dict[int, MenuItem] = {}
next_id = 1


def get_item_or_404(item_id: int) -> MenuItem:
    item = items.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item Not Found")
    return item


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/menu", response_model=MenuItem, status_code=status.HTTP_201_CREATED)
def create_item(payload: MenuItemCreate):
    global next_id  # lets this function update the module-level counter
    item = MenuItem(id=next_id, **payload.model_dump())
    items[next_id] = item
    next_id += 1
    return item


@app.get("/menu", response_model=list[MenuItem])
def list_menu(
    category: Category | None = None,
    max_price: float | None = None,
    available_only: bool = False,
):
    # Args not in the path become query params: /menu?category=tea&max_price=5
    result = list(items.values())
    if category is not None:
        result = [i for i in result if i.category == category]
    if max_price is not None:
        result = [i for i in result if i.price <= max_price]
    if available_only:
        result = [i for i in result if i.is_available]
    return result


@app.get("/menu/{item_id}", response_model=MenuItem)
def get_item(item_id: int):
    return get_item_or_404(item_id)


@app.put("/menu/{item_id}", response_model=MenuItem)
def update_item(item_id: int, payload: MenuItemCreate):
    get_item_or_404(item_id)
    updated_item = MenuItem(id=item_id, **payload.model_dump())
    items[item_id] = updated_item
    return updated_item


@app.patch("/menu/{item_id}", response_model=MenuItem)
def partial_update_item(item_id: int, payload: MenuItemPatch):
    existing_item = get_item_or_404(item_id)
    # Merge, then build a fresh MenuItem so every rule is re-checked.
    merged = existing_item.model_dump() | payload.model_dump(exclude_unset=True)
    updated_item = MenuItem(**merged)
    items[item_id] = updated_item
    return updated_item


@app.delete("/menu/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int):
    get_item_or_404(item_id)
    del items[item_id]