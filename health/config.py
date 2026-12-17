"""Expected motor inventories for the SO-101 leader and follower."""

from dataclasses import dataclass

@dataclass(frozen=True)
class MotorConfig:
    """Describe one expected motor. A gear reduction of 191 means 191:1."""

    motor_id: int
    joint_name: str
    model: str
    gear_reduction: int


LEADER_CONFIG: dict[int, MotorConfig] = {
    1: MotorConfig(1, "shoulder_pan", "sts3215", 191),
    2: MotorConfig(2, "shoulder_lift", "sts3215", 345),
    3: MotorConfig(3, "elbow_flex", "sts3215", 191),
    4: MotorConfig(4, "wrist_flex", "sts3215", 147),
    5: MotorConfig(5, "wrist_roll", "sts3215", 147),
    6: MotorConfig(6, "gripper", "sts3215", 147),
}

FOLLOWER_CONFIG: dict[int, MotorConfig] = {
    1: MotorConfig(1, "shoulder_pan", "sts3215", 345),
    2: MotorConfig(2, "shoulder_lift", "sts3215", 345),
    3: MotorConfig(3, "elbow_flex", "sts3215", 345),
    4: MotorConfig(4, "wrist_flex", "sts3215", 345),
    5: MotorConfig(5, "wrist_roll", "sts3215", 345),
    6: MotorConfig(6, "gripper", "sts3215", 345),
}
