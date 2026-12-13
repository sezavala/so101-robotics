import pytest
from datetime import datetime
from health.diagnostics import DiagnosticResult, ServoHealth, ResultStatus

def make_diagnostic(result_status: ResultStatus) -> DiagnosticResult:
    """Helper function to create a DiagnosticResult with the given status."""
    return DiagnosticResult(
        result=result_status,
        reason=result_status.value,
        timestamp=datetime.now(),
        value=None,
        unit=None
    )

@pytest.mark.parametrize(
    "comm_result, volt_result, temp_result, pos_result, expected_status",
    [
        (ResultStatus.PASS, ResultStatus.PASS, ResultStatus.PASS, ResultStatus.PASS, ResultStatus.PASS),
        (ResultStatus.FAIL, ResultStatus.UNKNOWN, ResultStatus.UNKNOWN, ResultStatus.UNKNOWN, ResultStatus.FAIL),
        (ResultStatus.PASS, ResultStatus.UNKNOWN, ResultStatus.PASS, ResultStatus.PASS, ResultStatus.UNKNOWN),
        (ResultStatus.PASS, ResultStatus.PASS, ResultStatus.FAIL, ResultStatus.PASS, ResultStatus.FAIL),
        (ResultStatus.PASS, ResultStatus.PASS, ResultStatus.PASS, ResultStatus.UNKNOWN, ResultStatus.UNKNOWN)
    ]
)
def test_overall_status(comm_result, volt_result, temp_result, pos_result, expected_status):
    comm = make_diagnostic(comm_result)
    volt = make_diagnostic(volt_result)
    temp = make_diagnostic(temp_result)
    pos = make_diagnostic(pos_result)
    servo = ServoHealth(motor_id=1, joint_name="motor 1", communication=comm, voltage=volt, temperature=temp, position=pos)
    assert servo.overall_status == expected_status