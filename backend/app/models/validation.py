from pydantic import BaseModel, computed_field


class ValidationCheck(BaseModel):
    name: str
    passed: bool
    details: str
    severity: str = "error"  # "error" or "warning"


class ValidationReport(BaseModel):
    checks: list[ValidationCheck] = []
    suggestions: list[str] = []

    @computed_field
    @property
    def passed(self) -> bool:
        return all(c.passed for c in self.checks if c.severity == "error")
