
import time


class Telemetry:
    def __init__(self):
        self.events = []

    def record(self, stage, status, duration):
        event = {
            "stage": stage,
            "status": status,
            "duration_seconds": round(duration, 4),
            "timestamp": time.time()
        }

        self.events.append(event)

    def get_events(self):
        return self.events

    def total_duration(self):
        return sum(
            event["duration_seconds"]
            for event in self.events
        )


if __name__ == "__main__":
    telemetry = Telemetry()

    telemetry.record("Pregrasp", "success", 0.31)
    telemetry.record("Close gripper", "success", 0.42)
    telemetry.record("Lift", "success", 0.35)

    print("Recorded events:")

    for event in telemetry.get_events():
        print(event)

    print("Total duration:", telemetry.total_duration())
