from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

UiMode = Literal["browse", "forge", "navigate", "compose"]
CommandKind = Literal[
    "generate.3d_asset",
    "capabilities.get",
    "tasks.get",
    "tasks.list",
    "assets.get",
    "assets.list",
]
TaskStatus = Literal["queued", "running", "succeeded", "failed"]
OutputFormat = Literal["glb", "obj"]
Quality = Literal["draft", "standard", "high"]
EngineName = Literal["stub", "trellis-mac"]


class CommandEnvelope(BaseModel):
    api_version: Literal["v1"] = "v1"
    command_id: str = Field(default_factory=lambda: str(uuid4()))
    actor: str = "unknown"
    kind: CommandKind
    mode: UiMode = "forge"
    payload: dict[str, Any] = Field(default_factory=dict)
    provenance: dict[str, Any] = Field(default_factory=dict)
    options: dict[str, Any] = Field(default_factory=dict)


class GeneratePayload(BaseModel):
    image_path: str
    output_format: OutputFormat = "glb"
    quality: Quality = "standard"
    queue: bool = True
    mint_card: bool = True
    pipeline_type: str = "512"
    texture_size: int = 1024
    seed: Optional[int] = None
    no_texture: bool = False
    engine: Optional[EngineName] = None

    @field_validator("image_path")
    @classmethod
    def image_path_not_empty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("image_path is required")
        return value

    @field_validator("pipeline_type")
    @classmethod
    def pipeline_type_known(cls, value: str) -> str:
        allowed = {"512", "1024", "1024_cascade"}
        if value not in allowed:
            raise ValueError(f"pipeline_type must be one of {sorted(allowed)}")
        return value

    @field_validator("texture_size")
    @classmethod
    def texture_size_known(cls, value: int) -> int:
        allowed = {512, 1024, 2048}
        if value not in allowed:
            raise ValueError(f"texture_size must be one of {sorted(allowed)}")
        return value


class TaskRecord(BaseModel):
    task_id: str
    command_id: str
    status: TaskStatus
    stage: str
    progress: float
    request: dict[str, Any]
    result: Optional[dict[str, Any]] = None
    error: Optional[str] = None
    created_at: str
    updated_at: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None


class AssetRecord(BaseModel):
    asset_id: str
    task_id: str
    kind: str
    path: str
    format: str
    sha256: str
    bytes: int
    created_at: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class EventRecord(BaseModel):
    event_id: str
    task_id: Optional[str] = None
    type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: str


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()
