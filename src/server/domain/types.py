from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, TypeIs

if TYPE_CHECKING:
    from pydantic import BaseModel


def is_dict(value: object) -> TypeIs[dict[Any, Any]]:
    return isinstance(value, dict)


def is_sequence(value: object) -> TypeIs[Sequence[Any]]:
    return isinstance(value, Sequence)


def get_known_fields(value: object, model: type[BaseModel]) -> dict[str, Any]:
    return {
        name: getattr(value, name)
        for name in model.model_fields
        if hasattr(value, name)
    }
