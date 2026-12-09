from pydantic import BaseModel, ConfigDict, Field, field_validator


class OrganizedNotes(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    summary: str
    key_points: list[str] = Field(min_length=1, max_length=5)

    @field_validator("summary")
    @classmethod
    def summary_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Summary must not be blank.")
        return value

    @field_validator("key_points")
    @classmethod
    def key_points_must_not_be_blank(cls, value: list[str]) -> list[str]:
        if any(not point.strip() for point in value):
            raise ValueError("Key points must not be blank.")
        return value
