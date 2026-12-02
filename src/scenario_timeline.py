from dataclasses import dataclass


def validate_step(step):

    if type(step) is not int:
        raise TypeError(
            "Step must be an integer."
        )

    if step < 0:
        raise ValueError(
            "Step must be nonnegative."
        )

    return step


@dataclass(frozen=True)
class ScenarioFrame:

    step: int
    intensity: float

    def __post_init__(self):

        import math

        validate_step(self.step)

        intensity = float(self.intensity)

        if not math.isfinite(intensity):
            raise ValueError(
                "Intensity must be finite."
            )

        if not 0.0 <= intensity <= 1.0:
            raise ValueError(
                "Intensity must be in [0, 1]."
            )

        object.__setattr__(
            self,
            "intensity",
            intensity,
        )


class ScenarioTimeline:

    def __init__(self, intensities):

        intensities = tuple(intensities)

        if not intensities:
            raise ValueError(
                "Timeline cannot be empty."
            )

        self._frames = tuple(
            ScenarioFrame(
                step=step,
                intensity=intensity,
            )
            for step, intensity in enumerate(
                intensities
            )
        )

    @property
    def number_of_steps(self):

        return len(self._frames)

    @property
    def last_step(self):

        return len(self._frames) - 1

    def frame_at(self, step):

        validate_step(step)

        if step > self.last_step:
            raise IndexError(
                "Step is outside the timeline."
            )

        return self._frames[step]

    def frames(self):

        return self._frames

    def to_records(self):

        return [
            {
                "step": frame.step,
                "intensity": frame.intensity,
            }
            for frame in self._frames
        ]


def main():

    timeline = ScenarioTimeline(
        intensities=[
            0.1,
            0.3,
            0.5,
            0.7,
            0.9,
            0.6,
            0.2,
        ]
    )

    print("=" * 60)
    print("SYNTHETIC SCENARIO TIMELINE")
    print("=" * 60)

    print(
        "Number of steps:",
        timeline.number_of_steps,
    )

    print(
        "Last step:",
        timeline.last_step,
    )

    print("\nStep | Synthetic intensity")
    print("-" * 35)

    for frame in timeline.frames():

        print(
            f"{frame.step:4d} | "
            f"{frame.intensity:.6f}"
        )

    assert timeline.number_of_steps == 7

    assert timeline.frame_at(4).intensity == 0.9

    assert timeline.frame_at(6).intensity == 0.2

    print("\nScenario timeline: PASSED")


if __name__ == "__main__":
    main()