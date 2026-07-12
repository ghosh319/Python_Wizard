"""
abc_demo.py
===========

A focused, standalone demonstration of abc.ABC + @abstractmethod,
using try/except to show exactly what happens when the "contract"
is broken -- and when it's fulfilled.

Domain: sensors that must be able to report a reading. Every sensor
TYPE (temperature, pressure) measures something physically different,
so there's no sensible default implementation to inherit -- each
subclass MUST provide its own.
"""

from abc import ABC, abstractmethod


class Sensor(ABC):
    """
    Abstract base class -- a CONTRACT, not a suggestion.
    Cannot be instantiated directly, and no subclass can be
    instantiated either unless it implements read_value().
    """

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def read_value(self) -> float:
        """Every concrete sensor MUST implement this."""
        raise NotImplementedError

    def describe(self) -> str:
        # A NORMAL (non-abstract) method -- inherited as-is, no
        # subclass is forced to override this one.
        return f"{self.name} currently reads {self.read_value():.2f}"


class TemperatureSensor(Sensor):
    def __init__(self, name: str, celsius: float) -> None:
        super().__init__(name)
        self.celsius = celsius

    def read_value(self) -> float:
        return self.celsius


class PressureSensor(Sensor):
    def __init__(self, name: str, kilopascals: float) -> None:
        super().__init__(name)
        self.kilopascals = kilopascals

    def read_value(self) -> float:
        return self.kilopascals


class BrokenSensor(Sensor):
    """
    Deliberately INCOMPLETE subclass -- forgot to implement
    read_value(). This is the whole point of the demo: prove that
    Python refuses to let this be instantiated.
    """
    def __init__(self, name: str) -> None:
        super().__init__(name)
    # read_value() is missing on purpose!


def main() -> None:
    print("=" * 60)
    print("1) Trying to instantiate the ABSTRACT base class directly")
    print("=" * 60)
    try:
        generic = Sensor("Generic Sensor")
    except TypeError as e:
        print(f"Blocked, as expected: {e}")

    print("\n" + "=" * 60)
    print("2) Trying to instantiate a subclass that DIDN'T finish the contract")
    print("=" * 60)
    try:
        broken = BrokenSensor("Incomplete Sensor")
    except TypeError as e:
        print(f"Blocked, as expected: {e}")

    print("\n" + "=" * 60)
    print("3) Instantiating subclasses that DID fulfill the contract")
    print("=" * 60)
    sensors = [
        TemperatureSensor("Engine Bay Temp", celsius=87.5),
        PressureSensor("Fuel Line Pressure", kilopascals=310.2),
    ]
    for s in sensors:
        print(s.describe())   # describe() is inherited unchanged from Sensor

    print("\n" + "=" * 60)
    print("4) Proof: isinstance() still recognizes the ABC relationship")
    print("=" * 60)
    for s in sensors:
        print(f"{s.name}: isinstance(_, Sensor) = {isinstance(s, Sensor)}")


if __name__ == "__main__":
    main()
