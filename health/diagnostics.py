"""Diagnostic reports that can be built and inspected without hardware access."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from health.config import MotorConfig


class ResultStatus(Enum):
    """Use UNKNOWN when the available evidence cannot establish success or failure."""

    PASS = "PASS"
    FAIL = "FAIL"
    UNKNOWN = "UNKNOWN"


@dataclass
class DiagnosticResult:
    """Record one check and the evidence behind its status.

    Use None for an unavailable measurement so a real zero remains meaningful.
    Keep the unit when known, even if the check produced no reading.
    """

    result: ResultStatus
    value: float | None
    unit: str | None
    reason: str
    timestamp: datetime


@dataclass
class ServoHealth:
    """Group the four required checks for one motor in a single report."""

    motor_id: int
    joint_name: str
    communication: DiagnosticResult
    voltage: DiagnosticResult
    temperature: DiagnosticResult
    position: DiagnosticResult

    @property
    def overall_status(self) -> ResultStatus:
        """Compute the current status from the recorded checks."""
        statuses = (self.communication.result, self.voltage.result, self.temperature.result, self.position.result)
        # A timeout can leave every measurement UNKNOWN. Preserve the communication failure.
        if ResultStatus.FAIL in statuses:
            return ResultStatus.FAIL
        elif ResultStatus.UNKNOWN in statuses:
            return ResultStatus.UNKNOWN
        else:
            return ResultStatus.PASS


@dataclass
class RobotHealth:
    """Collect results for one diagnostic run, keyed by motor ID.

    A missing servo entry means no result has been recorded for that motor.
    Record an attempted check that timed out as a communication failure.

    The report timestamp marks creation. Each check carries its own timestamp.
    """
    expected_motors: dict[int, MotorConfig] = field(default_factory=dict)
    servos: dict[int, ServoHealth] = field(default_factory=dict)
    serial_port_diagnostic: DiagnosticResult = field(default_factory=lambda: DiagnosticResult(
        result=ResultStatus.UNKNOWN,
        reason="Serial port diagnostic not performed",
        timestamp=datetime.now(),
        value=None,
        unit=None
    ))
    timestamp: datetime = field(default_factory=datetime.now)
