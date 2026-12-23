# SO-101 Robotics

A Python project for diagnosing and monitoring SO-101 leader and follower arms.
The first milestone is a read-only health checker that can explain which checks
failed and which still need data.

## Current status

The library models individual motor reads and computes servo and arm health
from recorded diagnostic results. The two layers are tested separately.
Converting observations into reports and reading physical motors are next.

| Capability | Evidence |
| --- | --- |
| Controller identification | Both USB serial identifiers stayed stable in a manual Linux reconnect test, even as the device numbers swapped. |
| Hardware observations | Immutable records represent successful, failed, and skipped readings. |
| Diagnostic reports | In-memory rules prioritize confirmed failures over missing information. |
| Live readings | Servo responses, joint mapping, and readings from assembled arms remain unverified. |

## Run the tests

From the repository root, use Python 3.12 and pytest. The current code uses
only the Python standard library at runtime. No robot, ROS installation, or
LeRobot package is needed for these tests.

If you already have a Conda environment for this project, activate it and skip
the environment creation step.

```bash
conda create -n lerobot python=3.12 -y
conda activate lerobot
python -m pip install pytest==9.2.0
python -m pytest -q
```

If an unrelated plugin such as ROS 2's launch testing plugin fails during
collection, disable third-party plugin discovery for this run.

```bash
python -m pytest --disable-plugin-autoload -q
```

## Inspect a partial read

This synthetic example models a connection lost during a temperature request.
Voltage arrived earlier in the same attempt. The position request never started.
The example runs without a controller.

```python
from datetime import UTC, datetime

from hardware.models import (
    CommunicationError,
    ConnectionState,
    Measurement,
    MotorObservation,
)

lost = CommunicationError.CONNECTION_LOST
skipped = CommunicationError.NOT_ATTEMPTED

observation = MotorObservation(
    motor_id=3,
    connection_state=ConnectionState.DISCONNECTED,
    communication_error=lost,
    timestamp=datetime(2026, 12, 22, 12, 0, tzinfo=UTC),
    duration_ms=5.0,
    voltage=Measurement(11.9, "V", None, 2.0),
    temperature=Measurement(None, "°C", lost, None),
    position=Measurement(None, None, skipped, None),
)

print(observation.voltage.value)       # 11.9
print(observation.temperature.error.value)  # CONNECTION_LOST
print(observation.position.error.value)     # NOT_ATTEMPTED
```

### Recording conventions for the adapter

- Record the observation start in UTC. Use a monotonic clock for elapsed time.
- Keep response latency in `Measurement.latency_ms` and total time spent on
  the motor read in `MotorObservation.duration_ms`. A timeout contributes to
  duration even when no response latency exists.
- Preserve only values acquired during this attempt. Never copy a previous
  reading into a gap. A skipped measurement can retain its unit.
- If disconnected before the attempt, record `NOT_CONNECTED` with no readings
  or timing. Reconnection must be explicit.

## Try a synthetic report

Run this example in Python from the repository root. It shows how a report
changes as evidence arrives. Reading `overall_status` only evaluates stored data.

```python
from datetime import datetime

from health.config import LEADER_CONFIG
from health.diagnostics import DiagnosticResult, ResultStatus, RobotHealth

report = RobotHealth(expected_motors=LEADER_CONFIG)
print(report.overall_status.value)  # UNKNOWN

report.serial_port_diagnostic = DiagnosticResult(
    result=ResultStatus.FAIL,
    value=None,
    unit=None,
    reason="Simulated serial port unavailable",
    timestamp=datetime.now(),
)
print(report.overall_status.value)  # FAIL
```

Use `FOLLOWER_CONFIG` from the same module to evaluate a follower report.
These configurations describe the expected inventory. A physical arm's IDs,
joint assignments, and electrical requirements must be verified separately.

## How status is determined

Each servo report combines communication, voltage, temperature, and position.
The robot report combines those servo outcomes with the serial port check and
compares the reported motor IDs with the expected IDs.

| Priority | Status | When it applies |
| --- | --- | --- |
| 1 | `FAIL` | A required check failed or an unexpected motor ID was reported. |
| 2 | `UNKNOWN` | No failure is known, but a check is unresolved, an expected motor has no report, or the expected inventory is empty. |
| 3 | `PASS` | The nonempty inventory matches and every required check passed. |

An unchecked motor has no report yet. A motor that timed out during a check
has a failed communication result, even if its measurements remain unknown.
Use `None` for a missing measurement so a real zero stays distinguishable.

## Project map

| File | Responsibility |
| --- | --- |
| [hardware/models.py](hardware/models.py) | Connection state, communication errors, individual measurements, and motor observations |
| [health/config.py](health/config.py) | Motor IDs, joint names, models, and gear reductions for each arm |
| [health/diagnostics.py](health/diagnostics.py) | Diagnostic records and status calculations for servos and robots |
| [tests/test_config.py](tests/test_config.py) | Inventory checks and motor configuration immutability |
| [tests/test_diagnostics.py](tests/test_diagnostics.py) | All 81 servo status combinations, report initialization, and uniform robot status cases |
| [tests/test_hardware_models.py](tests/test_hardware_models.py) | Validation of missing values, timing, disconnections, and partial reads |

## Next milestone: read one joint

Start with a simulated leader position read. Test a valid value of zero, a
timeout, and a disconnected adapter before using the physical arm. A successful
physical check should identify the controller and motor, capture a fresh raw
position with documented units and timing, and close without changing motor
state. Keep raw readings separate from calibrated joint angles.

Before powered checks, confirm each arm's hardware variants, wiring, supply
ratings, and polarity. Review the entire connection lifecycle for writes.
In [LeRobot 0.7.1](https://github.com/huggingface/lerobot/blob/v0.7.1/src/lerobot/motors/motors_bus.py),
the default bus disconnect attempts to disable torque. A read-only adapter
must explicitly avoid this side effect.

## Roadmap

1. Extend reads to both arms and supported measurements. Add a diagnostic CLI
   and regression tests for mixed statuses, missing IDs, and communication faults.
2. Verify joint mapping and limits, then calibrate and test supervised teleoperation.
3. Record timestamped joint telemetry with session metadata, units, and missing
   data markers. Export a reproducible sample for Data Doctor.
4. Build a monitoring dashboard and collect demonstrations for robot learning.

Passing synthetic tests establishes software behavior only. It does not verify
hardware compatibility, calibration, or readiness for motion.
