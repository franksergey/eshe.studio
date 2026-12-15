import logging
from collections.abc import Sequence
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Any, Literal, Protocol, TypeIs

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    ValidationInfo,
    field_validator,
    model_validator,
)

from server.domain.files.schemas import ImageRef
from server.domain.users.schemas import UserID

logger = logging.getLogger(__name__)


def _is_dict(value: object) -> TypeIs[dict[Any, Any]]:
    return isinstance(value, dict)


def _is_sequence(value: object) -> TypeIs[Sequence[Any]]:
    return isinstance(value, Sequence)


def _get_known_fields(value: object, model: type[BaseModel]) -> dict[str, Any]:
    return {
        name: getattr(value, name)
        for name in model.model_fields
        if hasattr(value, name)
    }


# ========================
# Aggregate Root: Projects
# ========================


type ProjectID = int


class ProjectBase(BaseModel):
    """Базовая модель проекта."""

    name: Annotated[str, Field(min_length=1, max_length=256)]

    model_config = ConfigDict(from_attributes=True, serialize_by_alias=True)


class ProjectPure(ProjectBase):
    """Изолированная модель проекта."""

    id: ProjectID


class Project(ProjectPure):
    """Проект с таблицей комплектации."""

    categories: Annotated[list[Group], Field(max_length=64)]


# ==========================
# Intermediate entity: Group
# ==========================


class ItemType(StrEnum):
    ITEM = "item"
    GROUP = "group"


type GroupID = int


class GroupBase(BaseModel):
    """Базовая модель группы карточек."""

    name: Annotated[str, Field(min_length=1, max_length=256)]

    model_config = ConfigDict(
        use_enum_values=True, from_attributes=True, serialize_by_alias=True
    )


class GroupPure(GroupBase):
    """Модель для группы без внешних связей."""

    id: GroupID


class GroupOnlyItems(GroupPure):
    """Группа с внешней связью групп и карточек."""

    items: list[Item] | list[Group]

    @property
    def has_items(self) -> bool:
        if not self.items:
            return False

        return isinstance(self.items[0], Item)

    @property
    def has_groups(self) -> bool:
        if not self.items:
            return False

        return isinstance(self.items[0], Group)

    @model_validator(mode="before")
    @classmethod
    def _validate_items(cls, v: object) -> object:
        class SubgroupsAttr(Protocol):
            subgroups: Any

        def has_subgroups(value: object) -> TypeIs[SubgroupsAttr]:
            return hasattr(value, "subgroups")

        if not _is_dict(v):
            # NOTE: Internal codepath
            if has_subgroups(v):
                v_dict = _get_known_fields(v, cls)
                v_dict["items"] = [*v_dict["items"], *v.subgroups]
                return v_dict

        elif "items" in v and "subgroups" in v:
            # NOTE: API-user codepath
            items = v["items"]

            if not isinstance(items, Sequence):
                msg = "'items' must be a list of items or groups."
                raise ValueError(msg)

            v = v.copy()
            v["items"] = [*items, *v["subgroups"]]
            del v["subgroups"]

        return v


class Group(GroupOnlyItems):
    """Группа карточек в таблице комплектации.

    Самый верхний уровень групп – это "категории" товаров.
    """

    item_type: Literal[ItemType.GROUP] = ItemType.GROUP


# ===============
# Tree leaf: Item
# ===============

type ItemID = int


class ItemStatus(StrEnum):
    APPROVED = "approved"
    PAID = "paid"


class CurrencyCode(StrEnum):
    def get_symbol(self) -> str:
        return CURRENCY_SYMBOLS_TABLE[self]

    RUB = "RUB"
    USD = "USD"
    EUR = "EUR"


CURRENCY_SYMBOLS_TABLE: dict[CurrencyCode, str] = {
    CurrencyCode.RUB: "&#x20bd;",
    CurrencyCode.USD: "&dollar;",
    CurrencyCode.EUR: "&euro;",
}


class MoneyType(BaseModel):
    amount: Annotated[Decimal, Field(ge=Decimal(0))]
    currency: CurrencyCode

    @staticmethod
    def format_decimal(d: Decimal, sep: str = "&nbsp;") -> str:
        integral = d.to_integral_value()

        s = f"{integral:,f}" if d == integral else f"{d.normalize():,f}"
        return s.replace(",", sep)

    @property
    def html_formatted(self) -> str:
        return (
            f"{self.format_decimal(self.amount)}&nbsp;"
            f"{self.currency.get_symbol()}"
        )


class ItemBase(BaseModel):
    """Базовая модель для карточки."""

    name: Annotated[str, Field(min_length=1, max_length=1024)]
    count: int = Field(default=1, ge=1, le=256)
    price: MoneyType | None = None

    @model_validator(mode="before")
    @classmethod
    def _validate_price(cls, v: object) -> object:
        class PriceCurrencyAttr(Protocol):
            price_currency: Any

        def has_price_currency(value: object) -> TypeIs[PriceCurrencyAttr]:
            return hasattr(value, "price_currency")

        def construct_price(amount: Any, currency: Any) -> MoneyType | None:  # noqa: ANN401
            if amount is None and currency is None:
                return None

            if amount is None or currency is None:
                msg = (
                    "Both 'price' and 'price_currency' "
                    "must be provided together."
                )
                raise ValueError(msg)

            return MoneyType(amount=amount, currency=currency)

        if not _is_dict(v):
            # NOTE: Internal codepath
            if has_price_currency(v):
                v_dict = _get_known_fields(v, cls)
                v_dict["price"] = construct_price(
                    v_dict["price"], v.price_currency
                )
                return v_dict

        elif "price" in v and "price_currency" in v:
            # NOTE: API-user codepath
            price = v["price"]
            price_currency = v["price_currency"]

            if (price is None) != (price_currency is None):
                msg = (
                    "Both 'price' and 'price_currency' "
                    "must be provided together."
                )
                raise ValueError(msg)

            v = v.copy()
            v["price"] = construct_price(price, price_currency)
            del v["price_currency"]

        return v

    link: HttpUrl | None = None
    tags: list[str] = Field(default_factory=list[str], max_length=16)

    @model_validator(mode="before")
    @classmethod
    def _validate_tags(cls, v: object) -> object:

        if not _is_dict(v):
            # NOTE: Internal codepath
            v_dict = _get_known_fields(v, cls)
            v_dict["tags"] = [str(tag) for tag in v_dict["tags"]]
            return v_dict

        if "tags" in v:
            # NOTE: API-user codepath
            tags = v["tags"]

            if not _is_sequence(tags):
                msg = "'tags' must be a list of strings."
                raise ValueError(msg)

            v = v.copy()
            v["tags"] = [str(tag) for tag in tags]

        return v

    status: ItemStatus | None = None

    model_config = ConfigDict(
        use_enum_values=True, from_attributes=True, serialize_by_alias=True
    )


class ItemPure(ItemBase):
    """Модель карточки без внешних связей."""

    id: ItemID


class Item(ItemPure):
    """Вариант предмета в таблице комплектации (карточка)."""

    item_type: Literal[ItemType.ITEM] = ItemType.ITEM

    image: HttpUrl | None

    @field_validator("image", mode="before")
    @classmethod
    def _validate_image(cls, v: object, info: ValidationInfo) -> object:
        # NOTE: None of the pure models require the context with get_image_url
        # Only those enclosing the Item model do
        if not (info.context and "get_image_url" in info.context):
            return v

        if v is None:
            return None

        image = ImageRef.model_validate(v)
        return info.context["get_image_url"](image)


class ItemOnlyComments(BaseModel):
    id: ItemID
    comments: list[Comment]


type CommentID = int


class CommentBase(BaseModel):
    """Базовая модель комментария."""

    text: Annotated[str, Field(min_length=1, max_length=4096)]


class CommentCreate(CommentBase):
    """Модель создания комментария."""


class Comment(CommentBase):
    """Комментарий к элементу комплектации."""

    id: CommentID
    user_id: UserID | None
    author_name: str

    created_at: AwareDatetime


class CommentsBulkRead(BaseModel):
    items: list[ItemOnlyComments]
    item_ids_not_found: list[ItemID]


ItemBase.model_rebuild()
