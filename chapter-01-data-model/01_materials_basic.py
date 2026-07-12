"""
materials.py
============

An intermediate-difficulty exercise applying Fluent Python, Chapter 1
("The Python Data Model") to a real domain: material property analysis
for mechanical/structural engineering.

WHY THIS FILE EXISTS
---------------------
Chapter 1 teaches that Python's "magic" (for-loops, len(), +, in, sorting,
random.choice, random.shuffle) is not actually magic — it is a *protocol*.
If your class implements the correctly-named dunder methods, it gets to
plug into that machinery for free, exactly like a two-prong plug fitting
any two-prong socket in the house.

This file re-implements every core idea from Chapter 1, but instead of
playing cards, we model:

    - StressStrainPoint  -> collections.namedtuple            (Card)
    - Vector3D           -> operator overloading (__add__, __mul__, ...)
    - MaterialSample      -> sequence protocol (__len__, __getitem__)
    - MaterialDatabase    -> FrenchDeck-style collection (Cartesian product
                              construction, __setitem__ for shuffling)

Read the comments marked "THINK ABOUT IT:" — they are deliberate checkpoints
where you should pause and reason out the answer *before* reading on.
"""

from __future__ import annotations

import collections
import math
import random
from typing import Iterator, List, Union

# ---------------------------------------------------------------------------
# SECTION 1 — collections.namedtuple
# ---------------------------------------------------------------------------
# Just like Card = namedtuple('Card', ['rank', 'suit']), we need a tiny,
# immutable, self-documenting data point: one (strain, stress) reading from
# a tensile test. strain is dimensionless (elongation / original length),
# stress is in megapascals (MPa).

StressStrainPoint = collections.namedtuple("StressStrainPoint", ["strain", "stress"])

# THINK ABOUT IT: why namedtuple instead of a plain tuple (strain, stress)?
# Answer: point.stress is self-documenting. point[1] is not. Six months from
# now, "point[1]" tells you nothing; "point.stress" tells you everything.


# ---------------------------------------------------------------------------
# SECTION 2 — Emulating Numeric Types (operator overloading)
# ---------------------------------------------------------------------------
# A 3D stress/force vector: (x, y, z) components in MPa or Newtons.
# This directly extends the book's 2D Vector example to 3 dimensions,
# and adds a few operators the book doesn't cover, to push you further.

class Vector3D:
    """
    A 3-dimensional vector used to represent stress states or force
    vectors acting on a material sample.

    Implements the numeric Data Model plugs:
        __add__   ->  v1 + v2
        __sub__   ->  v1 - v2
        __mul__   ->  v * scalar          (scaling a stress state)
        __rmul__  ->  scalar * v          (so multiplication works both ways)
        __matmul__->  v1 @ v2             (dot product, Python 3.5+ operator)
        __abs__   ->  abs(v)              (Euclidean magnitude)
        __bool__  ->  bool(v)             (False only for the zero vector)
        __eq__    ->  v1 == v2
        __iter__  ->  x, y, z = v         (unpacking!)
        __format__->  f"{v:.2f}"          (delegates format spec per component)
    """

    __slots__ = ("x", "y", "z")  # memory optimization: no per-instance __dict__

    def __init__(self, x: float, y: float, z: float = 0.0) -> None:
        self.x = float(x)
        self.y = float(y)
        self.z = float(z)

    def __repr__(self) -> str:
        return f"Vector3D({self.x!r}, {self.y!r}, {self.z!r})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Vector3D):
            return NotImplemented
        return (self.x, self.y, self.z) == (other.x, other.y, other.z)

    def __add__(self, other: "Vector3D") -> "Vector3D":
        if not isinstance(other, Vector3D):
            return NotImplemented
        return Vector3D(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other: "Vector3D") -> "Vector3D":
        if not isinstance(other, Vector3D):
            return NotImplemented
        return Vector3D(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar: Union[int, float]) -> "Vector3D":
        # THINK ABOUT IT: why check isinstance(scalar, (int, float)) here but
        # isinstance(other, Vector3D) above? Because "*" means something
        # different depending on the right-hand operand's type — scaling
        # vs. (elsewhere) a dot product. The Data Model lets one operator
        # symbol behave differently based on which dunder method fires.
        if not isinstance(scalar, (int, float)):
            return NotImplemented
        return Vector3D(self.x * scalar, self.y * scalar, self.z * scalar)

    def __rmul__(self, scalar: Union[int, float]) -> "Vector3D":
        # Enables `2.5 * v` in addition to `v * 2.5`. Python tries
        # scalar.__mul__(v) first; float has no idea how to multiply by a
        # Vector3D, so it returns NotImplemented, and Python then falls
        # back to v.__rmul__(scalar). This fallback chain is itself part
        # of the Data Model.
        return self.__mul__(scalar)

    def __matmul__(self, other: "Vector3D") -> float:
        """Dot product via the @ operator: sigma1 @ sigma2."""
        if not isinstance(other, Vector3D):
            return NotImplemented
        return self.x * other.x + self.y * other.y + self.z * other.z

    def __abs__(self) -> float:
        """Euclidean magnitude: |v| = sqrt(x^2 + y^2 + z^2)."""
        return math.sqrt(self.x**2 + self.y**2 + self.z**2)

    def __bool__(self) -> bool:
        """A vector is 'truthy' unless it's the zero vector (no load)."""
        return bool(abs(self))

    def __iter__(self) -> Iterator[float]:
        """
        Enables: x, y, z = my_vector
        and:     list(my_vector) -> [x, y, z]

        THINK ABOUT IT: this is a *real* __iter__ (unlike FrenchDeck, which
        relied on the __getitem__ fallback). Because Vector3D has only 3
        fixed components, a generator that yields them directly is simpler
        and more explicit than faking indexable positions.
        """
        yield self.x
        yield self.y
        yield self.z

    def __format__(self, spec: str) -> str:
        """
        Enables f"{v:.2f}" -> "(12.00, -3.50, 0.00)"
        by delegating the format spec to each component individually.
        """
        return f"({self.x:{spec}}, {self.y:{spec}}, {self.z:{spec}})"


# ---------------------------------------------------------------------------
# SECTION 3 — Sequence Protocol via Composition (the FrenchDeck pattern)
# ---------------------------------------------------------------------------

class MaterialSample:
    """
    Represents one tensile-test curve: an ordered sequence of
    StressStrainPoint readings, from unloaded (0, 0) to fracture.

    Like FrenchDeck, this class implements __len__ and __getitem__ and
    delegates all real work to an internal list (self._points) — this is
    COMPOSITION: "has a list" rather than "is a list" (inheriting from
    list would drag in dozens of methods we don't want to promise, like
    .append() being called by outside code on what should behave as an
    immutable test record).

    DELIBERATE DESIGN CHOICE: this class does NOT implement __iter__.
    That means `for point in sample:` relies entirely on the __getitem__
    fallback described in Chapter 1 — Python will call sample[0],
    sample[1], sample[2], ... until it hits an IndexError.
    """

    def __init__(self, points: List[StressStrainPoint]) -> None:
        if len(points) < 2:
            raise ValueError("A material sample needs at least 2 data points")
        self._points = sorted(points, key=lambda p: p.strain)

    def __len__(self) -> int:
        return len(self._points)

    def __getitem__(self, position):
        """
        THINK ABOUT IT: unlike FrenchDeck's __getitem__, this one branches
        on the TYPE of `position`. Why? Because self._points[position] for
        a slice returns a plain list, but we want slicing a MaterialSample
        to return *another* MaterialSample (so .young_modulus etc. still
        work on the result). This is a very common intermediate-level
        pattern: detect slice vs. int, and re-wrap accordingly.
        """
        result = self._points[position]
        if isinstance(position, slice):
            return MaterialSample(result)
        return result

    def __repr__(self) -> str:
        return f"MaterialSample({len(self)} points, UTS={self.ultimate_strength:.1f} MPa)"

    @property
    def ultimate_strength(self) -> float:
        """Ultimate Tensile Strength (UTS): the maximum stress reached."""
        # max() with a key function — same pattern as sorted(deck, key=spades_high)
        return max(self._points, key=lambda p: p.stress).stress

    @property
    def young_modulus(self) -> float:
        """
        Young's modulus E = stress / strain, computed from the slope of
        the initial (linear-elastic) portion of the curve:

            E = (stress_1 - stress_0) / (strain_1 - strain_0)

        This is the material's stiffness: how much stress it takes to
        produce a given strain, in the elastic region before yielding.
        """
        p0, p1 = self._points[0], self._points[1]
        delta_strain = p1.strain - p0.strain
        if delta_strain == 0:
            raise ZeroDivisionError("Degenerate curve: no strain between first two points")
        return (p1.stress - p0.stress) / delta_strain

    def stress_vector(self) -> Vector3D:
        """
        Collapse this sample's key properties into a Vector3D:
        (young_modulus scaled down, ultimate_strength, len as a proxy
        for data resolution). This lets us reuse all the Vector3D
        machinery (magnitude, dot product) to compare samples.
        """
        return Vector3D(self.young_modulus / 1000, self.ultimate_strength, float(len(self)))


# ---------------------------------------------------------------------------
# SECTION 4 — A composite domain object (Material)
# ---------------------------------------------------------------------------

class Material:
    """
    A named engineering material: e.g., "6061-T6 Aluminum".

    Composes a MaterialSample (its tested stress-strain behavior) and a
    Vector3D of allowable stress limits (tensile, compressive, shear).
    """

    def __init__(
        self,
        name: str,
        category: str,
        density_kg_m3: float,
        sample: MaterialSample,
        allowable_stress: Vector3D,
    ) -> None:
        self.name = name
        self.category = category
        self.density_kg_m3 = density_kg_m3
        self.sample = sample
        self.allowable_stress = allowable_stress

    def __repr__(self) -> str:
        return f"Material({self.name!r}, {self.category!r}, {self.density_kg_m3:.0f} kg/m^3)"

    def __eq__(self, other: object) -> bool:
        # THINK ABOUT IT: two materials are "the same" if name AND category
        # match, regardless of which specific test sample or density value
        # they carry. This is a *design decision*, not something Python
        # forces on you — __eq__ lets you define what "equal" even means.
        if not isinstance(other, Material):
            return NotImplemented
        return (self.name, self.category) == (other.name, other.category)

    def __hash__(self) -> int:
        # Because we defined __eq__, Python disables the default __hash__
        # unless we provide one ourselves. Hash must agree with __eq__:
        # equal objects MUST produce equal hashes, or dicts/sets break.
        return hash((self.name, self.category))

    @property
    def stiffness(self) -> float:
        """Young's modulus, delegated straight from the sample (composition)."""
        return self.sample.young_modulus

    @property
    def strength_to_weight(self) -> float:
        """
        Specific strength: ultimate_strength / density.
        Higher is better for aerospace-style "strong but light" design.
        """
        return self.sample.ultimate_strength / self.density_kg_m3

    def safety_margin(self, applied_stress: Vector3D) -> float:
        """
        Ratio of allowable stress magnitude to applied stress magnitude.
        > 1.0 means the material can safely withstand the load.

        THINK ABOUT IT: this uses abs() twice — once on self.allowable_stress
        and once on applied_stress. Neither is a "real" number; abs() is
        working here purely because __abs__ was implemented on Vector3D.
        This is the Data Model letting a built-in function generalize
        far beyond its "obvious" numeric use case.
        """
        applied_magnitude = abs(applied_stress)
        if applied_magnitude == 0:
            return math.inf  # no load applied -> infinite safety margin
        return abs(self.allowable_stress) / applied_magnitude


# ---------------------------------------------------------------------------
# SECTION 5 — FrenchDeck-style Collection (MaterialDatabase)
# ---------------------------------------------------------------------------

TestCondition = collections.namedtuple("TestCondition", ["temperature_C", "load_type"])


class MaterialDatabase:
    """
    A collection of Material objects, built the same way FrenchDeck builds
    its 52 cards: a nested list comprehension over the Cartesian product of
    base materials x test conditions.

    Each base material gets re-tested (conceptually) at several
    temperatures and load types, producing a derated Material object per
    combination — exactly like (rank, suit) produced a Card per combination.

    DELIBERATE DESIGN CHOICES (mirroring FrenchDeck exactly):
        - __len__ and __getitem__ are implemented.
        - __setitem__ is implemented, which is what makes random.shuffle()
          possible (shuffle must WRITE swapped values back into positions).
        - __contains__ and __iter__ are DELIBERATELY OMITTED. `in` and
          `for` both fall back to repeatedly calling __getitem__, relying
          on Material.__eq__ to test for matches, and on IndexError to
          know when to stop.
    """

    # Base materials: (name, category, density, base_young_modulus_MPa, base_UTS_MPa)
    _BASE_MATERIALS = [
        ("6061-T6 Aluminum", "aluminum alloy", 2700, 68_900, 310),
        ("A36 Structural Steel", "carbon steel", 7850, 200_000, 400),
        ("Ti-6Al-4V", "titanium alloy", 4430, 113_800, 950),
        ("CFRP Composite", "composite", 1600, 135_000, 1500),
    ]

    _TEST_CONDITIONS = [
        TestCondition(20, "tensile"),   # room temperature
        TestCondition(100, "tensile"),  # elevated temperature
        TestCondition(-20, "tensile"),  # cold environment
    ]

    def __init__(self) -> None:
        # THINK ABOUT IT: compare this comprehension to FrenchDeck's
        #     [Card(rank, suit) for suit in self.suits for rank in self.ranks]
        # Same structure: outer loop over one dimension, inner loop over
        # the other, building one object per combination. This is the
        # Cartesian product pattern from set-builder notation:
        #     { f(m, c) : m in materials, c in conditions }
        self._materials = [
            self._build_material(base, condition)
            for base in self._BASE_MATERIALS
            for condition in self._TEST_CONDITIONS
        ]

    @staticmethod
    def _build_material(base: tuple, condition: TestCondition) -> Material:
        """
        Derate stiffness and strength based on temperature, using a
        simplified linear model:

            derated = base_value * (1 - k * (T - 20) / 100)

        where k is a derating coefficient (2% loss per 10 C above room
        temperature is a common rough rule of thumb for metals).
        """
        name, category, density, base_E, base_uts = base
        k = 0.02
        derating_factor = 1 - k * (condition.temperature_C - 20) / 10
        derating_factor = max(0.5, derating_factor)  # floor: never below 50%

        derated_E = base_E * derating_factor
        derated_uts = base_uts * derating_factor

        # Build a tiny synthetic 2-point elastic curve consistent with the
        # derated modulus: stress = E * strain, up to yield.
        yield_strain = derated_uts / derated_E
        sample = MaterialSample([
            StressStrainPoint(0.0, 0.0),
            StressStrainPoint(yield_strain, derated_uts),
        ])

        allowable = Vector3D(
            x=derated_uts * 0.6,   # tensile allowable (60% of UTS, typical safety factor)
            y=derated_uts * 0.6,   # compressive allowable (assume symmetric)
            z=derated_uts * 0.35,  # shear allowable (~0.35-0.6x tensile per max-shear theory)
        )

        display_name = f"{name} @ {condition.temperature_C}C ({condition.load_type})"
        return Material(display_name, category, density, sample, allowable)

    def __len__(self) -> int:
        return len(self._materials)

    def __getitem__(self, position):
        return self._materials[position]

    def __setitem__(self, position, value) -> None:
        # This one method is ALL that random.shuffle() needs on top of
        # __len__ and __getitem__ to be able to rearrange this database.
        self._materials[position] = value

    def __repr__(self) -> str:
        return f"MaterialDatabase({len(self)} entries)"


# ---------------------------------------------------------------------------
# SECTION 6 — Ranking functions (the "spades_high" pattern)
# ---------------------------------------------------------------------------

def stiffness_to_weight_rank(material: Material) -> float:
    """
    A single-number ranking combining stiffness and strength-to-weight,
    for use as sorted()'s key= argument — exactly like spades_high(card)
    let you sort a FrenchDeck.

    THINK ABOUT IT: spades_high combined rank and suit into one number via
        rank_value * len(suit_values) + suit_value
    Here we combine two *continuous* engineering quantities instead of two
    discrete categories, so instead of a positional-encoding multiply, we
    use a weighted sum. Same underlying idea: reduce multiple dimensions
    of "goodness" into one sortable scalar.
    """
    normalized_stiffness = material.stiffness / 1000  # GPa-ish scale
    return 0.5 * normalized_stiffness + 0.5 * material.strength_to_weight


def classify_by_category(db: MaterialDatabase) -> dict:
    """
    Groups materials by category using a dict comprehension over a set,
    combined with a list comprehension per group — a direct extension of
    the set-builder-notation list comprehensions from Chapter 1:

        { category : [ m for m in db if m.category == category ]
                      for category in {m.category for m in db} }
    """
    categories = {m.category for m in db}  # set comprehension: unique categories
    return {
        category: [m for m in db if m.category == category]
        for category in categories
    }


def find_lightest_safe_material(db: MaterialDatabase, applied_stress: Vector3D) -> Material:
    """
    Among all materials with a safety margin > 1.5, return the one with
    the lowest density (lightest). Uses `in`-free filtering (a generator
    expression) plus min() with a key function.
    """
    candidates = (m for m in db if m.safety_margin(applied_stress) > 1.5)
    return min(candidates, key=lambda m: m.density_kg_m3)


# ---------------------------------------------------------------------------
# SECTION 7 — Demonstration
# ---------------------------------------------------------------------------

def main() -> None:
    db = MaterialDatabase()

    print("=" * 70)
    print(f"Database built: {db!r}")
    print("=" * 70)

    # len() -> plugs into __len__
    print(f"\nTotal material/condition entries: {len(db)}")

    # Indexing -> plugs into __getitem__
    print(f"First entry:  {db[0]!r}")
    print(f"Last entry:   {db[-1]!r}")

    # Slicing -> also __getitem__, Python builds the slice object for you
    print(f"\nFirst 3 entries (slice):")
    for m in db[:3]:
        print(f"  {m!r}")

    # for-loop -> NO __iter__ on MaterialDatabase, so this silently falls
    # back to repeated __getitem__ calls (0, 1, 2, ...) until IndexError.
    print(f"\nAll categories present (via full iteration + set comprehension):")
    print(sorted({m.category for m in db}))

    # `in` -> also relies on __getitem__ fallback + Material.__eq__
    probe = Material("Ti-6Al-4V @ 20C (tensile)", "titanium alloy", 4430,
                      MaterialSample([StressStrainPoint(0, 0), StressStrainPoint(1, 1)]),
                      Vector3D(0, 0, 0))
    print(f"\nIs a Ti-6Al-4V(20C) entry present? {probe in db}")
    # THINK ABOUT IT: `probe` has a deliberately fake sample/allowable_stress.
    # This still returns True. Why? Because Material.__eq__ only compares
    # (name, category) -- exactly the design decision we made earlier.

    # sorted() with a key function -> the "spades_high" pattern
    print("\nMaterials ranked by stiffness-to-weight score (best first):")
    ranked = sorted(db, key=stiffness_to_weight_rank, reverse=True)
    for m in ranked[:3]:
        print(f"  {stiffness_to_weight_rank(m):6.2f}  {m.name}")

    # random.choice() -> needs only __len__ + __getitem__
    print(f"\nRandom sample pick: {random.choice(db).name}")

    # random.shuffle() -> needs __len__ + __getitem__ + __setitem__
    before = [m.name for m in db[:2]]
    random.shuffle(db)
    after = [m.name for m in db[:2]]
    print(f"\nBefore shuffle, first 2: {before}")
    print(f"After shuffle,  first 2: {after}")

    # Vector3D arithmetic
    print("\n--- Vector3D operator overloading demo ---")
    applied = Vector3D(120, 45, 30)      # applied stress state, MPa
    reserve = Vector3D(80, 20, 10)       # additional reserve capacity, MPa
    combined = applied + reserve
    scaled = applied * 1.5
    dotted = applied @ reserve
    print(f"applied            = {applied:.1f}")
    print(f"reserve            = {reserve:.1f}")
    print(f"applied + reserve  = {combined:.1f}")
    print(f"applied * 1.5      = {scaled:.1f}")
    print(f"|applied|          = {abs(applied):.2f} MPa  (von-Mises-style magnitude)")
    print(f"applied @ reserve  = {dotted:.2f}   (dot product)")
    print(f"bool(applied)      = {bool(applied)}")
    print(f"bool(Vector3D(0,0,0)) = {bool(Vector3D(0, 0, 0))}")

    # __iter__ unpacking
    x, y, z = applied
    print(f"\nUnpacked applied vector: x={x}, y={y}, z={z}")

    # Safety margin check using composed objects
    print("\n--- Safety margin check ---")
    sample_material = db[0]
    margin = sample_material.safety_margin(applied)
    verdict = "SAFE" if margin > 1.0 else "UNSAFE"
    print(f"{sample_material.name}: safety margin = {margin:.2f} -> {verdict}")

    # Find lightest safe material for this load
    lightest = find_lightest_safe_material(db, applied)
    print(f"\nLightest material with safety margin > 1.5 for this load:")
    print(f"  {lightest.name} ({lightest.density_kg_m3:.0f} kg/m^3)")

    # Category grouping
    print("\n--- Materials grouped by category ---")
    groups = classify_by_category(db)
    for category, materials in groups.items():
        print(f"  {category}: {len(materials)} entries")


if __name__ == "__main__":
    main()
