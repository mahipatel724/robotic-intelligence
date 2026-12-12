
import random

from core.commands import RobotCommand
from core.telemetry import Telemetry

from data.database import (
    initialize_database,
    create_experiment,
    save_trial
)


OBJECTS = ["bottle", "remote", "medication"]

METHODS = ["button", "mock_p300"]

STAGES = [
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

FAILURE_RATES = {
    "bottle": 0.08,
    "remote": 0.15,
    "medication": 0.20
}


def generate_trials(
    name,
    objects,
    methods,
    trials_per_condition=50,
    seed=42
):

    if not name.strip():
        raise ValueError("Experiment name is required.")

    if not objects or not methods:
        raise ValueError("Select objects and methods.")

    if trials_per_condition < 1:
        raise ValueError("Trial count must be positive.")

    if not set(objects).issubset(OBJECTS):
        raise ValueError("Unknown object.")

    if not set(methods).issubset(METHODS):
        raise ValueError("Unknown control method.")

    initialize_database()

    rng = random.Random(seed)

    description = (
        f"Objects: {', '.join(objects)}; "
        f"Methods: {', '.join(methods)}; "
        f"Trials per condition: {trials_per_condition}"
    )

    experiment_id = create_experiment(
        name.strip(),
        description,
        seed
    )

    total = 0

    for obj in objects:

        for method in methods:

            for _ in range(trials_per_condition):

                confidence = (
                    rng.uniform(0.70, 0.99)
                    if method == "mock_p300"
                    else None
                )

                command = RobotCommand(
                    object_id=obj,
                    control_method=method,
                    confidence=confidence
                )

                command.confirm()

                telemetry = Telemetry()

                success = (
                    rng.random() >= FAILURE_RATES[obj]
                )

                failure_index = (
                    None if success
                    else rng.choice([2, 3, 4, 5, 7])
                )

                for index, stage in enumerate(STAGES):

                    duration = rng.uniform(0.1, 0.4)

                    if index == failure_index:

                        telemetry.record(
                            stage,
                            "failure",
                            duration
                        )

                        break

                    telemetry.record(
                        stage,
                        "success",
                        duration
                    )

                save_trial(
                    command,
                    success,
                    telemetry,
                    experiment_id=experiment_id,
                    data_source="synthetic"
                )

                total += 1

    return experiment_id, total
