from dataclasses import replace
from datetime import UTC, datetime

import pytest

from hardware.models import ConnectionState, CommunicationError, Measurement, MotorObservation


class TestMeasurement:
    @pytest.mark.parametrize(
        "value, unit, error, latency_ms",
        [
            pytest.param(10.2, "V", None, 0.18, id="voltage-reading"),
            pytest.param(0.0, "V", None, 0.0, id="zero-value-and-latency"),
            pytest.param(2.0, "V", None, None, id="missing-latency"),
            pytest.param(
                None, "V", CommunicationError.NOT_ATTEMPTED, None, id="skipped-with-unit"
            ),
            pytest.param(
                None, "°C", CommunicationError.TIMEOUT, None, id="timeout-without-value"
            ),
        ],
    )
    def test_preserves_valid_inputs(self, value, unit, error, latency_ms):
        measurement = Measurement(value=value, unit=unit, error=error, latency_ms=latency_ms)

        assert measurement.value == value
        assert measurement.unit == unit
        assert measurement.error is error
        assert measurement.latency_ms == latency_ms

    @pytest.mark.parametrize(
        "value, error",
        [
            pytest.param(0.0, CommunicationError.TIMEOUT, id="zero-is-still-a-value"),
            pytest.param(0.0, CommunicationError.NOT_ATTEMPTED, id="skipped-with-zero"),
            pytest.param(
                1.2, CommunicationError.UNSUPPORTED_MEASUREMENT, id="nonzero-value"
            ),
        ],
    )
    def test_rejects_value_with_error(self, value, error):
        with pytest.raises(ValueError):
            Measurement(value=value, unit="V", error=error, latency_ms=None)

    @pytest.mark.parametrize("latency_ms", [0.0, 2.0])
    def test_skipped_measurement_rejects_latency(self, latency_ms):
        with pytest.raises(ValueError, match="latency"):
            Measurement(
                value=None,
                unit="V",
                error=CommunicationError.NOT_ATTEMPTED,
                latency_ms=latency_ms,
            )

    def test_rejects_negative_latency(self):
        with pytest.raises(ValueError):
            Measurement(value=1.0, unit="V", error=None, latency_ms=-2.98)


class TestMotorObservation:
    @pytest.fixture
    def observation(self):
        return MotorObservation(
            motor_id=1,
            connection_state=ConnectionState.CONNECTED,
            communication_error=None,
            timestamp=datetime(2026, 1, 1, tzinfo=UTC),
            duration_ms=1.0,
            voltage=Measurement(10.2, "V", None, 0.18),
            temperature=Measurement(30.0, "°C", None, 0.2),
            position=Measurement(0.0, None, None, None),
        )

    def test_rejects_negative_id(self, observation):
        with pytest.raises(ValueError, match="Motor IDs"):
            replace(observation, motor_id=-3)

    def test_rejects_excess_latency(self, observation):
        with pytest.raises(ValueError, match="latencies"):
            replace(observation, duration_ms=0.19)

    def test_preserves_partial_read(self, observation):
        lost = CommunicationError.CONNECTION_LOST
        partial = replace(
            observation,
            connection_state=ConnectionState.DISCONNECTED,
            communication_error=lost,
            position=Measurement(None, None, lost, None),
        )
        assert partial.voltage == observation.voltage
        assert partial.temperature == observation.temperature
        assert partial.position.value is None

    @pytest.fixture
    def disconnected(self, observation):
        empty = Measurement(None, None, None, None)
        return replace(
            observation,
            connection_state=ConnectionState.DISCONNECTED,
            communication_error=CommunicationError.NOT_CONNECTED,
            duration_ms=None,
            voltage=empty,
            temperature=empty,
            position=empty,
        )

    def test_rejects_contradictory_state(self, disconnected):
        with pytest.raises(ValueError, match="NOT_CONNECTED"):
            replace(disconnected, connection_state=ConnectionState.CONNECTED)

    def test_rejects_duration_without_connection(self, disconnected):
        with pytest.raises(ValueError, match="duration"):
            replace(disconnected, duration_ms=0.0)

    @pytest.mark.parametrize("value, latency", [(0.0, None), (None, 0.0)])
    def test_rejects_data_without_connection(self, disconnected, value, latency):
        reading = Measurement(value, "V", None, latency)
        with pytest.raises(ValueError, match="value or latency"):
            replace(disconnected, voltage=reading)
