from datetime import date
from enum import Enum

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    model_validator
)


class Action(str, Enum):

    CORRECT_AND_RESUBMIT = "CORRECT_AND_RESUBMIT"
    APPEAL = "APPEAL"
    WRITE_OFF_REQUEST = "WRITE_OFF_REQUEST"
    NO_ACTION = "NO_ACTION"


class Status(str, Enum):

    READY = "READY"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class LLMRecommendation(BaseModel):

    model_config = ConfigDict(extra="forbid")

    action: Action | None = Field(
        description="Recommended action, or null if uncertain"
    )

    reason: str = Field(
        min_length=1,
        description="One or two actionable sentences"
    )

    citations: list[str] = Field(
        description="References to retrieved evidence"
    )


class TriageResult(BaseModel):

    model_config = ConfigDict(extra="forbid")

    line_id: str = Field(min_length=1)

    action: Action | None

    deadline: date | None

    status: Status

    reason: str = Field(min_length=1)

    citations: list[str]

    @model_validator(mode="after")
    def validate_business_constraints(self):

        if self.status == Status.NEEDS_REVIEW:

            if self.action is not None or self.deadline is not None:
                raise ValueError(
                    "NEEDS_REVIEW requires null action and deadline"
                )

            return self

        if self.action is None:
            raise ValueError(
                "A valid recommendation requires an action"
            )

        if self.status == Status.PENDING_APPROVAL:

            if self.action != Action.WRITE_OFF_REQUEST:
                raise ValueError(
                    "Only write-off requests can require approval"
                )

        if self.action in {
            Action.APPEAL,
            Action.CORRECT_AND_RESUBMIT
        }:

            if self.deadline is None:
                raise ValueError(
                    "Appeals and corrections require a deadline"
                )

        if self.action in {
            Action.NO_ACTION,
            Action.WRITE_OFF_REQUEST
        }:

            if self.deadline is not None:
                raise ValueError(
                    "This action must not have a deadline"
                )

        return self


class TriageRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    line_id: str = Field(min_length=1)


if __name__ == "__main__":

    from pydantic import ValidationError

    result = TriageResult(
        line_id="TEST-001",
        action="APPEAL",
        deadline="2026-12-19",
        status="READY",
        reason="Appeal with supporting clinical documentation.",
        citations=[
            "kb/carc_rarc_reference.md#carc-50"
        ]
    )

    print("Valid response:")
    print(result.model_dump_json(indent=2))

    print("\nInvalid approval test:")

    try:

        TriageResult(
            line_id="TEST-002",
            action="WRITE_OFF_REQUEST",
            deadline=None,
            status="APPROVED",
            reason="Invalid approval attempt.",
            citations=[]
        )

    except ValidationError:
        print("Unauthorized approval rejected successfully.")

    print("\nMissing deadline test:")

    try:

        TriageResult(
            line_id="TEST-003",
            action="APPEAL",
            deadline=None,
            status="READY",
            reason="Appeal the denial.",
            citations=[]
        )

    except ValidationError:
        print("Missing appeal deadline rejected successfully.")


        