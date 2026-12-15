from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from .schemas import (
    Group,
    GroupBase,
    GroupID,
    GroupPure,
    Item,
    ItemBase,
    ItemPure,
    Project,
    ProjectBase,
    ProjectID,
    ProjectPure,
)

# ========================
# Aggregate Root: Projects
# ========================


class ProjectCreate(ProjectBase, BaseModel):
    """Модель для создания проекта."""


class ProjectPut(ProjectBase, BaseModel):
    """Модель для полной замены объекта проекта."""


class ProjectUpdate(BaseModel):
    """Модель для частичного обновления объекта проекта."""

    name: Annotated[str, Field(min_length=1, max_length=256)] = ""

    model_config = ConfigDict(from_attributes=True, serialize_by_alias=True)


class AdminProjectPure(ProjectPure, BaseModel):
    created_at: AwareDatetime
    updated_at: AwareDatetime


class AdminProject(AdminProjectPure, Project):
    pass


# ==========================
# Intermediate entity: Group
# ==========================


class GroupCreate(GroupBase, BaseModel):
    """Модель для создания новой группы."""

    project_id: ProjectID

    group_id: GroupID | None = None


class GroupPut(GroupCreate, BaseModel):
    """Модель для полного обновления группы."""


class AdminGroupPure(GroupPure, BaseModel):
    created_at: AwareDatetime
    updated_at: AwareDatetime


class AdminGroup(AdminGroupPure, Group):
    pass


# ===============
# Tree leaf: Item
# ===============


class ItemCreate(ItemBase, BaseModel):
    """Модель для создания карточки."""

    group_id: GroupID


class ItemPut(ItemCreate, BaseModel):
    """Модель для полного обновления карточки."""


class AdminItemPure(ItemPure, BaseModel):
    created_at: AwareDatetime
    updated_at: AwareDatetime


class AdminItem(AdminItemPure, Item):
    pass
