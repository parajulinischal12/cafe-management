"""Manage a cafe menu through a small FastAPI CRUD API."""

from enum import StrEnum

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, model_validator

app = FastAPI()


class Category(StrEnum):
    """Define allowed menu categories while keeping values JSON-friendly."""

    # StrEnum makes each category both a string and a validated enum value.
    tea = "tea"
    snacks = "snacks"
    desserts = "desserts"
    appetizers = "appetizers"
    drinks = "drinks"


class MenuItemCreate(BaseModel):
    """Describe the required fields when creating a menu item.

    Use this schema for POST requests that provide the complete new item.
    """

    # Field constraints make invalid input produce FastAPI validation errors.
    name: str = Field(min_length=1, max_length=100)
    # This field may be omitted or null; None is the default value.
    description: str | None = Field(default=None, max_length=1000)
    price: float = Field(gt=0)  # TODO Phase 2: switch to Decimal / Numeric(10, 2)
    category: Category
    # Availability has a sensible default and is not required to create an item.
    is_available: bool = True


class MenuItem(MenuItemCreate):
    """Represent a complete menu item, including its server-assigned ID."""

    # The ID identifies one stored item and is added only by the API.
    id: int


class MenuItemPatch(BaseModel):
    """Allow callers to send only the fields that should change.

    Use this schema for PATCH requests instead of MenuItemCreate.
    """

    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=1000)
    price: float | None = Field(default=None, gt=0)
    category: Category | None = None
    is_available: bool | None = None

    @model_validator(mode="after")
    def reject_null_for_required_fields(self):
        """Reject null values for fields that cannot become absent or empty."""

        # model_fields_set identifies fields explicitly supplied by the caller.
        # Description is excluded because it is designed to support clearing.
        for field_name in ("name", "price", "category", "is_available"):
            if (
                field_name in self.model_fields_set
                and getattr(self, field_name) is None
            ):
                raise ValueError(f"{field_name} cannot be null")
        return self


# This in-memory dictionary is the API's temporary menu data store.
items: dict[int, MenuItem] = {}
# The counter supplies a unique ID whenever a new item is created.
next_id = 1


def get_item_or_404(item_id: int) -> MenuItem:
    """Look up an item and return a 404 response when it does not exist.

    Use this helper before operations that require an existing menu item.
    """

    # HTTPException converts lookup failures into an HTTP 404 response.
    item = items.get(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item Not Found")
    return item


@app.get("/health")
def health():
    """Return a simple success response for health checks.

    Use this route to verify that the API process is running.
    """

    return {"status": "ok"}


@app.post("/menu", response_model=MenuItem, status_code=status.HTTP_201_CREATED)
def create_item(payload: MenuItemCreate):
    """Create a new item and return it with a 201 Created status.

    Send the complete MenuItemCreate data in the request body.
    """

    # global permits this route to update the module-level ID counter.
    global next_id
    # model_dump converts the Pydantic payload into constructor keyword values.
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
    """List menu items, with optional category, price, and availability filters.

    Parameters not in the path become query values. For example:
    /menu?category=tea&max_price=5&available_only=true
    """

    # Starting with all values keeps each filtering condition independent.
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
    """Return one menu item identified by a path parameter.

    Use this route to fetch an item; missing IDs raise a 404 response.
    """

    return get_item_or_404(item_id)


@app.put("/menu/{item_id}", response_model=MenuItem)
def update_item(item_id: int, payload: MenuItemCreate):
    """Replace an existing item using the full create schema.

    Prefer PUT when the caller provides every required field and replaces the item.
    """

    get_item_or_404(item_id)
    # model_dump produces a dictionary matching MenuItem's constructor fields.
    updated_item = MenuItem(id=item_id, **payload.model_dump())
    items[item_id] = updated_item
    return updated_item


@app.patch("/menu/{item_id}", response_model=MenuItem)
def partial_update_item(item_id: int, payload: MenuItemPatch):
    """Update only the fields supplied in a PATCH request.

    Use PATCH for partial changes; omitted fields preserve their current values.
    """

    existing_item = get_item_or_404(item_id)
    # exclude_unset ignores omitted fields, while | merges over existing data.
    # Building a new model revalidates the complete resulting item.
    merged = existing_item.model_dump() | payload.model_dump(exclude_unset=True)
    updated_item = MenuItem(**merged)
    items[item_id] = updated_item
    return updated_item


@app.delete("/menu/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: int):
    """Delete an existing item and return a 204 No Content status.

    This route has no response body because the deletion is complete.
    """

    get_item_or_404(item_id)
    del items[item_id]