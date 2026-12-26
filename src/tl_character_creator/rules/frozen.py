"""The base of the app's data models."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class FrozenModel(BaseModel):
    """A data model: immutable once made, and strict about its fields (a misspelt
    field in a data or save file fails to load rather than being ignored)."""

    model_config = ConfigDict(frozen=True, extra="forbid")
