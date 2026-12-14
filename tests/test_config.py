from dataclasses import FrozenInstanceError, fields

import pytest

from health.config import FOLLOWER_CONFIG, LEADER_CONFIG, MotorConfig

CONFIGS = [
    pytest.param(LEADER_CONFIG, id="leader"),
    pytest.param(FOLLOWER_CONFIG, id="follower"),
]
MOTOR_IDS = range(1, 7)
ATTRIBUTES = [field.name for field in fields(MotorConfig)]


@pytest.mark.parametrize("config", CONFIGS)
class TestMotorInventory:
    def test_expected_motor_ids(self, config):
        assert set(config) == set(MOTOR_IDS)

    def test_keys_match_motor_ids(self, config):
        for motor_id, motor in config.items():
            assert motor_id == motor.motor_id

    def test_unique_joint_names(self, config):
        joint_names = [motor.joint_name for motor in config.values()]
        assert len(joint_names) == len(set(joint_names))

    def test_positive_gear_reductions(self, config):
        for motor in config.values():
            assert motor.gear_reduction > 0


@pytest.mark.parametrize("config", CONFIGS)
class TestMotorConfig:
    @pytest.mark.parametrize("motor_id", MOTOR_IDS)
    @pytest.mark.parametrize("attribute", ATTRIBUTES)
    def test_attributes_are_immutable(self, config, motor_id, attribute):
        motor = config[motor_id]
        with pytest.raises(FrozenInstanceError):
            setattr(motor, attribute, "mutated_value")
