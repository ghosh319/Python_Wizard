"""
materials_advanced.py
======================

LEVEL 2 — intricate Data Model features beyond Chapter 1's basics.

Every section here is a DIFFERENT "socket" in Python's Data Model.
Chapter 1 taught you two: __len__/__getitem__ (sequences) and
__add__/__mul__ (numeric types). This file adds five more:

    1. The DESCRIPTOR protocol   (__get__ / __set__ / __set_name__)
       -> governs what happens the instant you write `obj.attr = value`
    2. The ABSTRACT BASE CLASS protocol (abc.ABC, @abstractmethod)
       -> a contract that FORCES subclasses to implement certain methods
    3. Rich comparison via @total_ordering
       -> deriving 4 operators (<=, >, >=, ==) from just 2 (< and ==)
    4. The true ITERATOR protocol (__iter__ returns self, __next__ raises
       StopIteration) -> the real mechanism `for` loops use, not the
       __getitem__ fallback you saw in FrenchDeck
    5. The CONTEXT MANAGER protocol (__enter__ / __exit__)
       -> what powers `with` blocks: guaranteed setup/teardown
    6. typing.Protocol -> "structural typing": duck typing made explicit
       and checkable, without requiring inheritance

Read every "THINK ABOUT IT" comment and answer it in your head BEFORE
reading the explanation that follows it. That's where the real learning
happens — not from reading code, but from predicting it correctly.
"""

from __future__ import annotations

import math
import random
import itertools
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, FrozenInstanceError
from enum import Enum, auto
from functools import total_ordering, cached_property
from typing import Iterator, List, Protocol, runtime_checkable


# ===========================================================================
# SECTION 1 — THE DESCRIPTOR PROTOCOL
# ===========================================================================
# A descriptor is an object that hijacks attribute access for a specific
# named attribute on OTHER classes. It's a deeper socket than __getitem__:
# __getitem__ intercepts obj[x]; a descriptor intercepts obj.x itself.
#
# ANALOGY: think of a descriptor like a bouncer standing at ONE specific
# door of a building (one specific attribute name). Every time someone
# tries to walk through THAT door — read (__get__) or write (__set__) —
# the bouncer checks ID first. Other doors (other attributes) are
# unguarded and work normally.

class PositiveFloat:
    """
    A descriptor that only allows an attribute to hold a positive float.
    Attach this to ANY class, on ANY attribute name, and that attribute
    is now automatically validated on every assignment.

    THINK ABOUT IT: why does __set_name__ exist? Because when you write
        density = PositiveFloat()
    inside a class body, the descriptor object itself has no idea it's
    being assigned to something called "density" — Python calls
    __set_name__(owner_class, "density") automatically right after class
    creation, purely so the descriptor can remember its own name and use
    it for a private backing-attribute and for error messages.
    """

    def __set_name__(self, owner: type, name: str) -> None:
        self.public_name = name
        self.private_name = f"_{name}"

    def __get__(self, instance: object, owner: type):
        if instance is None:
            # Accessed on the CLASS itself (Material.density), not an
            # instance -- return the descriptor for introspection, same
            # convention Python's own `property` follows.
            return self
        return getattr(instance, self.private_name)

    def __set__(self, instance: object, value) -> None:
        value = float(value)
        if value <= 0:
            raise ValueError(
                f"{self.public_name} must be positive, got {value!r}"
            )
        setattr(instance, self.private_name, value)


# ===========================================================================
# SECTION 2 — Enum (modern, self-documenting constants)
# ===========================================================================

class LoadType(Enum):
    TENSILE = auto()
    COMPRESSIVE = auto()
    SHEAR = auto()
    FATIGUE = auto()

    def __str__(self) -> str:
        return self.name.lower()


# ===========================================================================
# SECTION 3 — Frozen dataclasses with validation
# ===========================================================================
# A frozen dataclass raises FrozenInstanceError on any attempted mutation
# AFTER __init__ completes. That creates a puzzle: how do you VALIDATE
# and possibly ADJUST fields in __post_init__ if you're not even allowed
# to assign to self.whatever inside that same class?
#
# THINK ABOUT IT: try running `point.strain = 5` on a frozen instance
# below, and predict the exception BEFORE you run it.

@dataclass(frozen=True, order=True)
class StressStrainPoint:
    """
    One (strain, stress) reading. frozen=True makes it immutable (like a
    namedtuple). order=True auto-generates __lt__, __le__, __gt__, __ge__
    by comparing fields IN THE ORDER THEY'RE DECLARED -- so points sort
    by strain first, then stress as a tiebreaker.
    """
    strain: float
    stress: float

    def __post_init__(self) -> None:
        # We cannot write `self.strain = ...` here -- the class is frozen,
        # and __post_init__ runs AFTER __init__ already froze the instance.
        # object.__setattr__ bypasses the freeze by talking to the base
        # `object` class's raw attribute-setting machinery directly,
        # skipping our own dataclass's __setattr__ override entirely.
        if self.strain < 0:
            raise ValueError(f"strain cannot be negative, got {self.strain}")
        object.__setattr__(self, "stress", round(self.stress, 4))


# ===========================================================================
# SECTION 4 — Vector3D: dataclass + hand-written operator overloading
# ===========================================================================
# dataclass(frozen=True, slots=True) auto-generates __init__, __repr__,
# and __eq__ for us -- we ONLY hand-write the arithmetic dunders that
# dataclass has no way to guess (it doesn't know "+" should mean
# component-wise addition for YOUR class).

@dataclass(frozen=True, slots=True)
class Vector3D:
    x: float
    y: float
    z: float = 0.0

    def __add__(self, other: "Vector3D") -> "Vector3D":
        return Vector3D(self.x + other.x, self.y + other.y, self.z + other.z)

    def __mul__(self, scalar: float) -> "Vector3D":
        return Vector3D(self.x * scalar, self.y * scalar, self.z * scalar)

    __rmul__ = __mul__  # THINK ABOUT IT: why does this one-liner work for
    # __rmul__ but NOT for __sub__? Because addition and scalar
    # multiplication are commutative (a*b == b*a), so reusing the same
    # function for "reflected" multiplication is mathematically valid.
    # Subtraction is NOT commutative (a-b != b-a), so __rsub__ would need
    # its own, reversed implementation.

    def __abs__(self) -> float:
        return math.sqrt(self.x**2 + self.y**2 + self.z**2)

    def __iter__(self) -> Iterator[float]:
        yield self.x
        yield self.y
        yield self.z


# ===========================================================================
# SECTION 5 — Abstract Base Class: a CONTRACT, not just a convention
# ===========================================================================
# Recall the underscore convention: `_cards` means "please don't touch"
# but Python enforces NOTHING. abc.ABC is the opposite extreme: Python
# ACTIVELY REFUSES to let you instantiate a subclass that hasn't
# implemented every @abstractmethod. This is enforcement, not etiquette.
#
# ANALOGY: a regular base class is a suggested job description. An ABC
# with @abstractmethod is an employment contract with a clause that says
# "you literally cannot be hired (instantiated) until you can prove you
# can perform this specific task."

class Material(ABC):
    """
    Abstract base for all material types. Every concrete subclass MUST
    implement fatigue_life() -- there is no sensible default, because
    ductile metals and brittle ceramics fail via completely different
    physical mechanisms.
    """

    density: float = PositiveFloat()  # THE DESCRIPTOR FROM SECTION 1, reused!
    # THINK ABOUT IT: because `density` is defined ONCE here on the base
    # class, EVERY subclass (DuctileMetal, BrittleCeramic, anything else)
    # automatically inherits validated, positive-only density -- without
    # rewriting a single line of validation logic. This is the payoff of
    # descriptors: reusable, attribute-level behavior across a whole
    # class hierarchy.

    def __init__(self, name: str, density: float, sample: "MaterialSample") -> None:
        self.name = name
        self.density = density  # <- fires PositiveFloat.__set__ automatically
        self.sample = sample

    @abstractmethod
    def fatigue_life(self, stress_amplitude: float) -> float:
        """
        Return the estimated number of load cycles before fatigue failure
        at the given stress amplitude (MPa). MUST be implemented by every
        concrete subclass -- there is no meaningful generic formula.
        """
        raise NotImplementedError

    @cached_property
    def stiffness(self) -> float:
        """
        Young's modulus, computed once and CACHED. cached_property stores
        the result directly in the instance's __dict__ under the same
        name after first access, so subsequent lookups skip the function
        entirely and just find the cached value like a normal attribute.

        THINK ABOUT IT: cached_property requires the instance to have a
        __dict__ (or explicit slots entry for the cache). This is WHY
        Material does NOT use __slots__, while Vector3D and
        StressStrainPoint (which never cache anything) safely do.
        """
        p0, p1 = self.sample[0], self.sample[1]
        return (p1.stress - p0.stress) / (p1.strain - p0.strain)

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.name!r}, density={self.density:.0f})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Material):
            return NotImplemented
        return self.stiffness == other.stiffness

    def __lt__(self, other: "Material") -> bool:
        if not isinstance(other, Material):
            return NotImplemented
        return self.stiffness < other.stiffness

    # THINK ABOUT IT: we defined __eq__ and __lt__ by hand, only 2 of the
    # 6 comparison dunders (__eq__, __ne__, __lt__, __le__, __gt__, __ge__).
    # @total_ordering (applied below, on each concrete subclass) fills in
    # __le__, __gt__, __ge__ automatically using ONLY those two -- e.g.
    # it derives (a <= b) as (a < b or a == b). This is composition of
    # BEHAVIOR, not composition of data: we're reusing logic, not objects.


@total_ordering
@dataclass(eq=False, repr=False)
# eq=False: stop dataclass from generating its OWN __eq__ that would
# silently override the hand-written, stiffness-based one on Material.
# THINK ABOUT IT: if we left eq=True (the dataclass default) here, this
# subclass's auto-generated __eq__ (comparing ALL fields) would shadow
# Material's stiffness-based __eq__ via normal method resolution order --
# a subtle, easy-to-miss bug when mixing dataclasses with inheritance.
#
# repr=False: for the SAME reason -- dataclass's auto __repr__ would print
# every field verbatim, including the MaterialSample object's raw memory
# address (it has no __repr__ of its own), which is ugly and useless.
# Disabling it lets Material's hand-written __repr__ (name + density only)
# take over instead.
class DuctileMetal(Material):
    """
    Ductile metals (steel, aluminum, titanium) fail via classic
    Basquin's Law fatigue: N = (stress_amplitude / fatigue_strength_coef) ** (1/b)

    THINK ABOUT IT: notice `sample` is declared BEFORE `density` here, even
    though `density` seems like it should come second logically. This is
    the fix for the bug above: `density` is inherited from Material's
    class body as a PositiveFloat() descriptor instance, so
    getattr(cls, 'density', MISSING) finds that descriptor and treats it
    as a default value -- meaning density must come AFTER every field
    that has no real default (name, sample), or dataclass raises
    "non-default argument follows default argument". Field order in a
    dataclass is not just cosmetic; it's load-bearing when inheritance
    and descriptors interact like this.
    """
    name: str
    sample: "MaterialSample"
    density: float
    fatigue_strength_coefficient: float = 920.0  # MPa, material constant
    basquin_exponent: float = -0.12              # b, material constant

    def __post_init__(self) -> None:
        # dataclass __init__ already ran and set self.name/.density/.sample
        # via plain attribute assignment -- but self.density is declared
        # on the BASE class as a PositiveFloat descriptor, so even THIS
        # dataclass-generated assignment triggers validation. Descriptors
        # apply regardless of which __init__ performs the assignment.
        Material.__init__(self, self.name, self.density, self.sample)

    def fatigue_life(self, stress_amplitude: float) -> float:
        ratio = stress_amplitude / self.fatigue_strength_coefficient
        return ratio ** (1 / self.basquin_exponent)


@total_ordering
@dataclass(eq=False, repr=False)
class BrittleCeramic(Material):
    """
    Brittle ceramics don't yield gracefully -- they fail abruptly once a
    critical flaw propagates. We model fatigue life via a much steeper
    power law (small exponent = life collapses fast as stress rises).
    """
    name: str
    sample: "MaterialSample"
    density: float
    fracture_toughness: float = 4.0   # MPa*sqrt(m), material constant

    def __post_init__(self) -> None:
        Material.__init__(self, self.name, self.density, self.sample)

    def fatigue_life(self, stress_amplitude: float) -> float:
        # Brittle materials: steep falloff, no "endurance limit" plateau.
        return (self.fracture_toughness / stress_amplitude) ** 8 * 1e6


# ===========================================================================
# SECTION 6 — MaterialSample: unchanged sequence protocol, now cached
# ===========================================================================

class MaterialSample:
    """Same FrenchDeck-style sequence protocol as before (Chapter 1)."""

    def __init__(self, points: List[StressStrainPoint]) -> None:
        self._points = sorted(points)  # works because StressStrainPoint has order=True!
        # THINK ABOUT IT: sorted() needs SOME way to compare two points.
        # We never wrote a key= function here. sorted() is silently using
        # the __lt__ that @dataclass(order=True) auto-generated back in
        # Section 3. Zero extra code, full sortability.

    def __len__(self) -> int:
        return len(self._points)

    def __getitem__(self, position):
        result = self._points[position]
        return MaterialSample(result) if isinstance(position, slice) else result


# ===========================================================================
# SECTION 7 — A TRUE ITERATOR (not the __getitem__ fallback)
# ===========================================================================
# FrenchDeck's `for` loop worked via FALLBACK: Python tried __iter__,
# found none, and repeatedly called __getitem__(0), __getitem__(1), ...
# until IndexError. That's a trick Python performs FOR you.
#
# A "real" iterator implements the protocol EXPLICITLY:
#   - __iter__(self) returns an iterator (often just `self`)
#   - __next__(self) returns the next value, or raises StopIteration
#     when exhausted
#
# ANALOGY: the __getitem__ fallback is like a delivery driver who doesn't
# have your address, so they just try every house number on the street
# in order until one refuses the package. A true iterator is like YOU
# handing the driver a printed itinerary -- no guessing, no reliance on
# sequential integer positions existing at all.

class TemperatureSweep:
    """
    Lazily generates a sequence of test temperatures from start to stop
    (inclusive) in fixed steps, WITHOUT ever building the full list in
    memory. This matters when the sweep is huge -- imagine sweeping from
    -200C to 2000C in 0.01-degree increments; storing that list would be
    wasteful, but iterating it lazily costs almost nothing.
    """

    def __init__(self, start: float, stop: float, step: float) -> None:
        self.start = start
        self.stop = stop
        self.step = step

    def __iter__(self) -> "TemperatureSweep":
        # Returning a FRESH iterator state each time __iter__ is called
        # would be more robust, but returning self is the classic simple
        # form -- it means this object can only be iterated ONCE per
        # "session" before its internal counter needs resetting.
        self._current = self.start
        return self

    def __next__(self) -> float:
        if self._current > self.stop:
            raise StopIteration  # THE required signal: "no more values"
        value = self._current
        self._current += self.step
        return value


# ===========================================================================
# SECTION 8 — CONTEXT MANAGER: guaranteed setup / teardown
# ===========================================================================
# `with` blocks guarantee that __exit__ runs even if an exception is
# raised inside the block -- this is NOT achievable with a plain
# try/finally hidden inside a regular method call, because the caller
# controls when the block ends, not the object itself.
#
# ANALOGY: think of a physical testing lab. __enter__ is "swipe your
# badge, the machine powers on, the safety interlock engages."
# __exit__ is "the safety interlock ALWAYS disengages and the machine
# ALWAYS powers down when you leave the room -- whether you finished
# your test normally OR the sample just violently fractured."

class OverloadError(Exception):
    """Raised when an applied stress exceeds a material's allowable limit."""


class TestRig:
    """A context manager simulating a physical testing rig session."""

    def __init__(self, material: Material, allowable_stress: float) -> None:
        self.material = material
        self.allowable_stress = allowable_stress
        self.log: List[str] = []

    def __enter__(self) -> "TestRig":
        self.log.append(f"[RIG] Powering on for {self.material.name}")
        return self  # THINK ABOUT IT: whatever __enter__ returns becomes
        # the value bound by `as` in `with TestRig(...) as rig:` -- it does
        # NOT have to return self, though that's the common convention.

    def apply_stress(self, stress_amplitude: float) -> float:
        if stress_amplitude > self.allowable_stress:
            raise OverloadError(
                f"{stress_amplitude} MPa exceeds allowable "
                f"{self.allowable_stress} MPa for {self.material.name}"
            )
        cycles = self.material.fatigue_life(stress_amplitude)
        self.log.append(f"[RIG] Applied {stress_amplitude} MPa -> {cycles:.0f} cycles to failure")
        return cycles

    def __exit__(self, exc_type, exc_value, traceback) -> bool:
        # exc_type is None if the `with` block exited normally.
        if exc_type is OverloadError:
            self.log.append(f"[RIG] SAFETY SHUTDOWN: {exc_value}")
            self.log.append("[RIG] Powering off (post-failure)")
            return True   # THINK ABOUT IT: returning True here SWALLOWS
            # the exception -- code after the `with` block continues
            # running normally, as if nothing went wrong. Returning False
            # (or None) would let the OverloadError propagate outward.
            # This is a deliberate design choice: "an overload is an
            # expected, handled outcome of a stress test, not a bug."
        self.log.append("[RIG] Powering off (normal completion)")
        return False  # any OTHER exception type still propagates normally


# ===========================================================================
# SECTION 9 — typing.Protocol: duck typing, formalized and checkable
# ===========================================================================
# A Protocol describes a SHAPE (which methods/attributes must exist) with
# NO inheritance requirement. Any object with matching methods "fits,"
# exactly like our electrical-socket analogy from Chapter 1 -- except now
# the "plug shape" isn't a magic dunder name, it's ANY method signature
# YOU define, and isinstance() can check the fit at runtime.

@runtime_checkable
class SupportsFatigueAnalysis(Protocol):
    density: float
    def fatigue_life(self, stress_amplitude: float) -> float: ...


# ===========================================================================
# SECTION 10 — Building the database via itertools.product
# ===========================================================================

def build_material_database() -> List[Material]:
    """
    Builds concrete Material instances across a Cartesian product of
    base specs x temperatures -- same underlying idea as FrenchDeck's
    ranks x suits, but using itertools.product (the stdlib's explicit
    tool for this) instead of a nested list comprehension.
    """
    ductile_specs = [
        ("6061-T6 Aluminum", 2700.0),
        ("A36 Structural Steel", 7850.0),
    ]
    brittle_specs = [
        ("Silicon Carbide", 3210.0),
        ("Alumina Ceramic", 3950.0),
    ]
    temperatures = [20, 100, 300]

    materials: List[Material] = []

    for (name, density), temp in itertools.product(ductile_specs, temperatures):
        derate = max(0.5, 1 - 0.0015 * (temp - 20))
        sample = MaterialSample([
            StressStrainPoint(0.0, 0.0),
            StressStrainPoint(0.003, 200_000 * 0.003 * derate),
        ])
        materials.append(DuctileMetal(name=f"{name} @ {temp}C", sample=sample, density=density))

    for (name, density), temp in itertools.product(brittle_specs, temperatures):
        derate = max(0.5, 1 - 0.0008 * (temp - 20))
        sample = MaterialSample([
            StressStrainPoint(0.0, 0.0),
            StressStrainPoint(0.0008, 380_000 * 0.0008 * derate),
        ])
        materials.append(BrittleCeramic(name=f"{name} @ {temp}C", sample=sample, density=density))

    return materials


# ===========================================================================
# SECTION 11 — Demonstration
# ===========================================================================

def main() -> None:
    print("=" * 72)
    print("SECTION 1 & 5 — Descriptor validation (via the ABC's shared field)")
    print("=" * 72)
    sample = MaterialSample([StressStrainPoint(0.0, 0.0), StressStrainPoint(0.002, 400.0)])
    steel = DuctileMetal(name="Test Steel", sample=sample, density=7850.0)
    print(f"steel.density = {steel.density}")
    try:
        steel.density = -5   # fires PositiveFloat.__set__ -> should raise
    except ValueError as e:
        print(f"Correctly rejected invalid density: {e}")

    print("\n" + "=" * 72)
    print("SECTION 3 — Frozen dataclass immutability")
    print("=" * 72)
    p = StressStrainPoint(0.001, 150.0)
    print(f"point = {p}")
    try:
        p.strain = 0.005
    except FrozenInstanceError as e:
        print(f"Correctly rejected mutation of frozen point: {e}")

    print("\n" + "=" * 72)
    print("SECTION 5 — ABC enforcement: try instantiating Material directly")
    print("=" * 72)
    try:
        Material("Impossible", 1000.0, sample)
    except TypeError as e:
        print(f"Correctly refused to instantiate abstract class: {e}")

    print("\n" + "=" * 72)
    print("SECTION 3 & 5 — total_ordering + cached_property")
    print("=" * 72)
    db = build_material_database()
    print(f"Built {len(db)} materials.")
    ranked = sorted(db)  # uses __lt__ DIRECTLY -- no key= needed anymore!
    print("Sorted by stiffness (ascending), cheapest 3:")
    for m in ranked[:3]:
        print(f"  stiffness={m.stiffness:10.1f} MPa  {m!r}")
    print(f"steel == steel (same stiffness)? {ranked[0] == ranked[0]}")
    print(f"ranked[0] <= ranked[1]? {ranked[0] <= ranked[1]}  "
          f"(derived automatically by @total_ordering from __lt__/__eq__)")

    print("\n" + "=" * 72)
    print("SECTION 7 — True iterator protocol (TemperatureSweep)")
    print("=" * 72)
    sweep = TemperatureSweep(start=-20, stop=20, step=10)
    print("Manual protocol walk-through:")
    it = iter(sweep)         # calls __iter__
    while True:
        try:
            temp = next(it)  # calls __next__
            print(f"  next temperature: {temp}")
        except StopIteration:
            print("  StopIteration raised -- sweep exhausted.")
            break
    print("Same sweep, used the normal way:")
    print("  ", list(TemperatureSweep(0, 40, 20)))

    print("\n" + "=" * 72)
    print("SECTION 8 — Context manager: handled vs. unhandled failure")
    print("=" * 72)
    with TestRig(steel, allowable_stress=300.0) as rig:
        cycles = rig.apply_stress(150.0)
    print("\n".join(rig.log))
    print(f"(execution continues normally: {cycles:.0f} cycles)")

    print("\n--- now deliberately trigger an overload ---")
    with TestRig(steel, allowable_stress=300.0) as rig2:
        rig2.apply_stress(500.0)   # exceeds allowable -> OverloadError
        print("This line never runs.")
    print("\n".join(rig2.log))
    print("(execution reaches here because __exit__ returned True)")

    print("\n" + "=" * 72)
    print("SECTION 9 — Protocol: structural typing check")
    print("=" * 72)
    print(f"isinstance(steel, SupportsFatigueAnalysis) = "
          f"{isinstance(steel, SupportsFatigueAnalysis)}")

    class UnrelatedGadget:
        density = 1.0
        def fatigue_life(self, stress_amplitude: float) -> float:
            return 42.0

    gadget = UnrelatedGadget()
    print(f"UnrelatedGadget inherits from Material? "
          f"{issubclass(UnrelatedGadget, Material)}")
    print(f"But isinstance(gadget, SupportsFatigueAnalysis) = "
          f"{isinstance(gadget, SupportsFatigueAnalysis)}")
    print("(structural typing: it 'fits the socket' with zero inheritance)")

    print("\n" + "=" * 72)
    print("SECTION 6 — Vector3D dataclass + manual operator overloading")
    print("=" * 72)
    v1 = Vector3D(3, 4, 0)
    v2 = Vector3D(1, 1, 1)
    print(f"v1 + v2 = {v1 + v2}")
    print(f"v1 * 2  = {v1 * 2}")
    print(f"2 * v1  = {2 * v1}   (uses __rmul__ = __mul__ trick)")
    print(f"abs(v1) = {abs(v1)}")
    print(f"list(v1) = {list(v1)}  (via __iter__)")


if __name__ == "__main__":
    main()
