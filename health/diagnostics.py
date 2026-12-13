from dataclasses import dataclass
from datetime import datetime
from enum import Enum

class ResultStatus(Enum):
    """Enumeration of possible diagnostic result statuses."""
    PASS = "PASS"
    FAIL = "FAIL"
    UNKNOWN = "UNKNOWN"


@dataclass
class DiagnosticResult:
    """Represents the result of a diagnostic check."""
    result: ResultStatus
    value: float | None
    unit: str | None
    reason: str
    timestamp: datetime

@dataclass 
class ServoHealth:
    """Represents the health status of a servo."""
    motor_id: int
    joint_name: str
    communication: DiagnosticResult
    voltage: DiagnosticResult
    temperature: DiagnosticResult
    position: DiagnosticResult

    @property
    def overall_status(self) -> ResultStatus:
        """Determines the overall health status of the servo based on individual diagnostic results."""
        statuses = (self.communication.result, self.voltage.result, self.temperature.result, self.position.result)
        if ResultStatus.FAIL in statuses:
            return ResultStatus.FAIL
        elif ResultStatus.UNKNOWN in statuses:
            return ResultStatus.UNKNOWN
        else:
            return ResultStatus.PASS