
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class RobotCommand:
    object_id: str
    control_method: str
    action: str = "retrieve"
    confidence: float | None = None
    confirmed: bool = False

    def confirm(self):
        self.confirmed = True

    def to_dict(self):
        return {
            "object_id": self.object_id,
            "action": self.action,
            "control_method": self.control_method,
            "confidence": self.confidence,
            "confirmed": self.confirmed,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }


if __name__ == "__main__":
    command = RobotCommand(
        object_id="bottle",
        control_method="mock_p300",
        confidence=0.95
    )

    print("Before confirmation:")
    print(command.to_dict())

    command.confirm()

    print("\nAfter confirmation:")
    print(command.to_dict())
