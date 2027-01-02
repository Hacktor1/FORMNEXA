"""Private metadata only. Never accept arbitrary JSON, paths, or uploaded blobs."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class StudioPiece(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    shape: Literal["block", "round"]
    width: float = Field(ge=0.1, le=2000)
    depth: float = Field(ge=0.1, le=2000)
    height: float = Field(ge=0.1, le=2000)
    x: float = Field(ge=-2000, le=2000)
    y: float = Field(ge=-2000, le=2000)
    z: float = Field(ge=-2000, le=2000)
    turn: float = Field(ge=-360, le=360)


class Assembly(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    version: int = Field(ge=1, le=1)
    parts: list[StudioPiece] = Field(min_length=1, max_length=8)


class StudioUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    project_id: int = Field(ge=1, le=2**63-1)
    revision: int = Field(ge=0, lt=2**31-1)
    assembly: Assembly | None
