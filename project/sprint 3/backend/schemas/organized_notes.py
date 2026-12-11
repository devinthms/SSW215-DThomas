from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class OrganizedNotes(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    summary: str
    key_points: list[str] = Field(min_length=1, max_length=5)
    questions: list[str] = Field(default_factory=list)
    follow_up_items: list[str] = Field(default_factory=list)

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

    @field_validator("questions", "follow_up_items")
    @classmethod
    def items_must_not_be_blank(cls, value: list[str]) -> list[str]:
        if any(not item.strip() for item in value):
            raise ValueError("Items must not be blank.")
        return value

    @model_validator(mode="after")
    def key_points_must_not_exceed_summary(self) -> "OrganizedNotes":
        summary_word_count = len(self.summary.split())
        if any(len(point.split()) > summary_word_count for point in self.key_points):
            raise ValueError("Key points must be no longer than the summary.")
        return self
