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
        statuses = (
            self.communication.result,
            self.voltage.result,
            self.temperature.result,
            self.position.result,
        )
        # A timeout can leave every measurement UNKNOWN. Preserve the communication failure.
        if ResultStatus.FAIL in statuses:
            return ResultStatus.FAIL
        if ResultStatus.UNKNOWN in statuses:
            return ResultStatus.UNKNOWN
        return ResultStatus.PASS


def _unchecked_serial_port() -> DiagnosticResult:
    return DiagnosticResult(
        result=ResultStatus.UNKNOWN,
        reason="Serial port diagnostic not performed",
        timestamp=datetime.now(),
        value=None,
        unit=None,
    )


@dataclass
class RobotHealth:
    """Collect results for one diagnostic run, keyed by motor ID.

    A missing servo entry means no result has been recorded for that motor.
    Record an attempted check that timed out as a communication failure.

    The report timestamp marks creation. Each check carries its own timestamp.
    """

    expected_motors: dict[int, MotorConfig] = field(default_factory=dict)
    servos: dict[int, ServoHealth] = field(default_factory=dict)
    serial_port_diagnostic: DiagnosticResult = field(default_factory=_unchecked_serial_port)
    timestamp: datetime = field(default_factory=datetime.now)

    @property
    def overall_status(self) -> ResultStatus:
        """Give confirmed failures priority over incomplete checks."""
        port_status = self.serial_port_diagnostic.result
        if port_status is ResultStatus.FAIL:
            return ResultStatus.FAIL

        unexpected_ids = self.servos.keys() - self.expected_motors.keys()
        if unexpected_ids:
            return ResultStatus.FAIL

        # Keep checking after an unknown result in case a later motor failed.
        servo_status = ResultStatus.PASS
        for servo in self.servos.values():
            status = servo.overall_status
            if status is ResultStatus.FAIL:
                return ResultStatus.FAIL
            if status is ResultStatus.UNKNOWN:
                servo_status = ResultStatus.UNKNOWN

        missing_ids = self.expected_motors.keys() - self.servos.keys()
        if not self.expected_motors or missing_ids or port_status is ResultStatus.UNKNOWN:
            return ResultStatus.UNKNOWN

        return servo_status
