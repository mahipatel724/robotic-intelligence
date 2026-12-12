
from core.commands import RobotCommand
from core.telemetry import Telemetry
from data.database import initialize_database, save_trial
import time
import random


class MockExecutor:

    def __init__(self):
        self.stages = [
            "Home",
            "Open gripper",
            "Pregrasp",
            "Grasp position",
            "Close gripper",
            "Lift",
            "Delivery approach",
            "Release position",
            "Open gripper",
            "Retreat",
            "Home"
        ]

        self.telemetry = Telemetry()

    def execute(self, command, fail_at=None):

        self.telemetry = Telemetry()

        if not command.confirmed:
            print("Error: Command not confirmed.")
            return False

        print(f"Retrieving: {command.object_id}")

        for stage in self.stages:

            start = time.perf_counter()

            time.sleep(random.uniform(0.1, 0.4))

            duration = time.perf_counter() - start

            if stage == fail_at:
                self.telemetry.record(
                    stage, "failure", duration
                )
                print(f"FAILED: {stage}")
                return False

            self.telemetry.record(
                stage, "success", duration
            )

            print(f"Completed: {stage}")

        print("Mock retrieval completed!")
        return True


if __name__ == "__main__":

    command = RobotCommand(
        object_id="bottle",
        control_method="mock_p300",
        confidence=0.95
    )

    command.confirm()

    executor = MockExecutor()

    success = executor.execute(command)

    print("\n--- TRIAL RESULTS ---")
    print("Success:", success)
    print("Total duration:", executor.telemetry.total_duration())

    print("\n--- TELEMETRY ---")

    for event in executor.telemetry.get_events():
        print(event)

    initialize_database()

    trial_id = save_trial(
        command, success, executor.telemetry
    )

    print(f"Trial {trial_id} saved to database!")
