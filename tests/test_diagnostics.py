from datetime import datetime
from itertools import product

import pytest

from health.config import FOLLOWER_CONFIG, LEADER_CONFIG
from health.diagnostics import DiagnosticResult, ResultStatus, RobotHealth, ServoHealth

# Rank outcomes independently of the branches in ServoHealth.overall_status.
SEVERITY = {
    ResultStatus.PASS: 0,
    ResultStatus.UNKNOWN: 1,
    ResultStatus.FAIL: 2,
}

CONFIGS = [
    pytest.param(LEADER_CONFIG, id="leader"),
    pytest.param(FOLLOWER_CONFIG, id="follower"),
]


def make_diagnostic(status: ResultStatus) -> DiagnosticResult:
    """Build a synthetic result for tests that only depend on status."""
    return DiagnosticResult(
        result=status,
        reason=status.value,
        timestamp=datetime(2026, 1, 1),
        value=None,
        unit=None,
    )


def make_servo(motor_id: int, desired_result: ResultStatus) -> ServoHealth:
    """Build a servo with a predictable overall status for robot-level tests."""
    # Each row follows the order communication, voltage, temperature, position.
    passed = ResultStatus.PASS
    unknown = ResultStatus.UNKNOWN
    result_map = {
        ResultStatus.FAIL: (unknown, ResultStatus.FAIL, unknown, passed),
        ResultStatus.UNKNOWN: (unknown, passed, passed, passed),
        ResultStatus.PASS: (passed, passed, passed, passed),
    }

    comm, volt, temp, pos = result_map[desired_result]

    return ServoHealth(
        motor_id=motor_id,
        joint_name="test_joint",
        communication=make_diagnostic(comm),
        voltage=make_diagnostic(volt),
        temperature=make_diagnostic(temp),
        position=make_diagnostic(pos),
    )


class TestServoHealth:
    @pytest.mark.parametrize(
        "communication, voltage, temperature, position",
        list(product(ResultStatus, repeat=4)),
    )
    def test_overall_status(self, communication, voltage, temperature, position):
        statuses = [communication, voltage, temperature, position]
        expected = max(statuses, key=SEVERITY.get)

        servo = ServoHealth(
            motor_id=1,
            joint_name="motor 1",
            communication=make_diagnostic(communication),
            voltage=make_diagnostic(voltage),
            temperature=make_diagnostic(temperature),
            position=make_diagnostic(position),
        )

        assert servo.overall_status == expected


@pytest.mark.parametrize("config", CONFIGS)
class TestRobotHealth:
    @pytest.fixture
    def robot(self, config):
        return RobotHealth(expected_motors=config)

    def test_motor_config(self, robot, config):
        assert robot.expected_motors is config

    def test_servos_start_empty(self, robot):
        assert robot.servos == {}

    def test_serial_port_status(self, robot):
        assert robot.serial_port_diagnostic.result is ResultStatus.UNKNOWN

    def test_timestamp_is_set_at_creation(self, config):
        before = datetime.now()
        robot = RobotHealth(expected_motors=config)
        after = datetime.now()

        assert before <= robot.timestamp <= after

    def test_reports_have_independent_defaults(self, robot, config):
        second_robot = RobotHealth(expected_motors=config)

        assert robot.servos is not second_robot.servos
        assert robot.serial_port_diagnostic is not second_robot.serial_port_diagnostic

    @pytest.mark.parametrize("desired_result", list(ResultStatus))
    def test_overall_status(self, robot, config, desired_result):
        robot.serial_port_diagnostic.result = ResultStatus.PASS

        for motor_id in config:
            robot.servos[motor_id] = make_servo(motor_id, desired_result)

        assert robot.overall_status == desired_result
