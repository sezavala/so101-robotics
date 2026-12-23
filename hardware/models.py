"""Hardware observations that can be inspected without device access."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class ConnectionState(Enum):
    CONNECTED = "CONNECTED"
    DISCONNECTED = "DISCONNECTED"


class CommunicationError(Enum):
    NOT_CONNECTED = "NOT_CONNECTED"
    CONNECTION_LOST = "CONNECTION_LOST"
    NOT_ATTEMPTED = "NOT_ATTEMPTED"
    TIMEOUT = "TIMEOUT"
    INVALID_RESPONSE = "INVALID_RESPONSE"
    UNSUPPORTED_MEASUREMENT = "UNSUPPORTED_MEASUREMENT"


@dataclass(frozen=True)
class Measurement:
    value: float | None
    unit: str | None
    error: CommunicationError | None
    latency_ms: float | None

    def __post_init__(self):
        if self.error is not None and self.value is not None:
            raise ValueError("Value cannot be established with a communication error.")
        if self.error is CommunicationError.NOT_ATTEMPTED and self.latency_ms is not None:
            raise ValueError("A skipped measurement cannot have latency")
        if self.latency_ms is not None and self.latency_ms < 0.0:
            raise ValueError("Latency cannot be a negative float")


@dataclass(frozen=True)
class MotorObservation:
    motor_id: int
    connection_state: ConnectionState
    communication_error: CommunicationError | None
    timestamp: datetime
    duration_ms: float | None
    voltage: Measurement
    temperature: Measurement
    position: Measurement

    def __post_init__(self):
        measurements = (self.voltage, self.temperature, self.position)

        if self.motor_id < 0:
            raise ValueError("Motor IDs cannot be negative")
        if self.duration_ms is not None and self.duration_ms < 0.0:
            raise ValueError("Durations cannot be negative")
        if self.timestamp.utcoffset() is None:
            raise ValueError("Timestamps must be timezone aware")

        # A lost connection can leave partial readings. NOT_CONNECTED means no read began.
        if self.communication_error is CommunicationError.NOT_CONNECTED:
            if self.connection_state is not ConnectionState.DISCONNECTED:
                raise ValueError("NOT_CONNECTED requires a disconnected adapter")
            if self.duration_ms is not None:
                raise ValueError("An unattempted read cannot have a duration")
            for measurement in measurements:
                if measurement.value is not None or measurement.latency_ms is not None:
                    raise ValueError("An unattempted read cannot have a value or latency")

        if self.duration_ms is not None:
            for measurement in measurements:
                latency = measurement.latency_ms
                if latency is not None and latency > self.duration_ms:
                    raise ValueError("Individual latencies cannot exceed operation duration")
