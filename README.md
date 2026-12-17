# SO-101 Robotics

A Python project for diagnosing and monitoring SO-101 leader and follower arms.
The first milestone is a read-only health checker that can explain which checks
failed and which still need data.

**Current status:** The library evaluates reports in memory. It includes expected
motor configurations for both arms and a hardware-free test suite. It does not
yet open a serial port, poll motors, or provide a CLI or dashboard.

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
| [health/config.py](health/config.py) | Motor IDs, joint names, models, and gear reductions for each arm |
| [health/diagnostics.py](health/diagnostics.py) | Diagnostic records and status calculations for servos and robots |
| [tests/test_config.py](tests/test_config.py) | Inventory checks and motor configuration immutability |
| [tests/test_diagnostics.py](tests/test_diagnostics.py) | All 81 servo status combinations, report initialization, and uniform robot status cases |

## Roadmap

1. Expand robot-level tests to cover mixed outcomes, incomplete inventories, and serial failures.
2. Add a read-only hardware adapter and a one-shot diagnostic CLI.
3. Record timestamped telemetry and visualize it in a monitoring dashboard.
4. Test joint mapping and command limits with a simulated follower before supervised physical integration.
5. Collect episodes for dataset validation and robot learning experiments.

Passing synthetic tests establishes software behavior only. It does not verify
hardware compatibility, calibration, or readiness for motion.
