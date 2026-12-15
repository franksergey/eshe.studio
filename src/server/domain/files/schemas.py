import uuid
from enum import StrEnum
from typing import Annotated, Any, NewType, Protocol, TypeIs

from pydantic import AwareDatetime, BaseModel, Field, model_validator

from server.domain.types import get_known_fields, is_dict

ObjectKey = NewType("ObjectKey", uuid.UUID)
ImageID = NewType("ImageID", int)


class ImageContentType(StrEnum):
    IMAGE_JPEG = "image/jpeg"
    IMAGE_PNG = "image/png"
    IMAGE_WEBP = "image/webp"
    IMAGE_GIF = "image/gif"
    IMAGE_SVG = "image/svg+xml"


class ContentType(StrEnum):
    IMAGE_JPEG = "image/jpeg"
    IMAGE_PNG = "image/png"
    IMAGE_WEBP = "image/webp"
    IMAGE_GIF = "image/gif"
    IMAGE_SVG = "image/svg+xml"


class ObjectInfo(BaseModel):
    id: ObjectKey

    size: int
    sha256: str
    etag: str

    original_filename: Annotated[str, Field(max_length=1024)] | None
    content_type: ContentType | None

    created_at: AwareDatetime
    updated_at: AwareDatetime


class ImageRef(BaseModel):
    id: ImageID
    object_id: ObjectKey

    size: tuple[int, int]
    quality: int

    @model_validator(mode="before")
    @classmethod
    def _validate_size(cls, v: object) -> object:
        class WidthHeightAttrs(Protocol):
            width: Any
            height: Any

        def has_width_height(value: object) -> TypeIs[WidthHeightAttrs]:
            return hasattr(value, "width") and hasattr(value, "height")

        if not is_dict(v):
            # NOTE: Internal codepath
            if has_width_height(v):
                v_dict = get_known_fields(v, cls)
                v_dict["size"] = (v.width, v.height)
                return v_dict

        elif "width" in v and "height" in v:
            # NOTE: API-user codepath
            v["size"] = (v.pop("width"), v.pop("height"))

        return v
