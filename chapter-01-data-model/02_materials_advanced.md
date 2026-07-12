# 02_materials_advanced.py — Notes

**Extends:** 01_materials_basic.py
**Level:** intermediate/advanced — goes beyond Chapter 1 into descriptors, ABCs,
dataclasses, real iterators, context managers, and structural typing (Protocol).

## Why this file exists

Chapter 1 only shows two "sockets": sequences (`__len__`/`__getitem__`) and
numeric types (`__add__`/`__mul__`). This file explores five more, each a
genuinely different part of the Data Model.

## Concepts covered, and where

| # | Concept | Class / function | Analogy |
|---|---|---|---|
| 1 | **Descriptor protocol** (`__get__`, `__set__`, `__set_name__`) | `PositiveFloat` | A bouncer at ONE specific door (attribute name), checking every entry/exit |
| 2 | **Abstract Base Class** (`abc.ABC`, `@abstractmethod`) | `Material(ABC)`, `fatigue_life()` | A signed employment contract, not a job description — can't be "hired" (instantiated) without proving the skill |
| 3 | **Frozen dataclass + validation** | `StressStrainPoint`, `__post_init__`, `object.__setattr__` | Sealed in glass; even the class itself needs a special trick to write before sealing |
| 4 | **`@total_ordering`** | `DuctileMetal`, `BrittleCeramic` | Derive 4 comparison operators from just 2 (`__eq__`, `__lt__`) |
| 5 | **`cached_property`** | `Material.stiffness` | Forge the expensive tool once, put it on a shelf, hand over the same one every time after |
| 6 | **Real iterator protocol** (`__iter__` returns self, `__next__` raises `StopIteration`) | `TemperatureSweep` | A printed itinerary handed to a driver, vs. the fallback's "knock on every door" guessing |
| 7 | **Context manager** (`__enter__`/`__exit__`) | `TestRig`, `OverloadError` | A lab's safety interlock — ALWAYS disengages on exit, success or failure |
| 8 | **`typing.Protocol` + `runtime_checkable`** | `SupportsFatigueAnalysis` | A socket shape that doesn't care what brand made the plug — pure structural typing, zero inheritance required |
| 9 | **`itertools.product`** | `build_material_database()` | Cartesian product, same math as `ranks × suits`, but lazy (generator-based) and from the stdlib instead of hand-nested loops |

## The real bug I hit while writing this (keep this — it's the best lesson in the file)

```
TypeError: non-default argument 'sample' follows default argument
```

**Root cause:** `dataclasses` decides if a field "has a default" by calling
`getattr(cls, field_name, MISSING)`. Since `density` was inherited from
`Material` (where it's a class attribute holding the `PositiveFloat()`
descriptor instance), Python's attribute lookup found it via the MRO —
`dataclass` mistook the **descriptor object itself** for a default value.

**Fix:** reorder fields so `density` (which "looks defaulted" due to
inheritance) comes *after* the genuinely non-default fields (`name`, `sample`).

**Lesson:** field order in a dataclass is load-bearing, not cosmetic, the
moment descriptors and inheritance interact.

## Second thing I had to fix: repr collision

`@dataclass` auto-generates `__repr__` by default, which was drowning out
`Material`'s hand-written, clean `__repr__` (and printing raw memory
addresses for the `MaterialSample` field). Fixed with `@dataclass(repr=False)`
alongside `eq=False` — both needed for the same underlying reason: don't let
the dataclass-generated dunders silently shadow hand-written ones on the base
class.

## Things I need to be able to explain from memory

- [ ] Why does `__set_name__` exist on a descriptor — what problem does it solve?
- [ ] Why can't `__post_init__` use `self.strain = ...` directly on a frozen dataclass? What does `object.__setattr__` bypass?
- [ ] What's the difference between `eq=False` and `order=False` on `@dataclass`, and why did I need `eq=False` specifically here?
- [ ] Why does returning `True` from `__exit__` swallow the exception? What would `False`/`None` do instead?
- [ ] Structural typing (`Protocol`) vs. nominal typing (`isinstance` + inheritance) — when would I reach for each?

## Related conversation topics
- Descriptors deep dive (still owed — flagged for a future session)
- `@decorator` syntax itself, what it fundamentally is
- Metaclasses (mentioned as the layer above ABC — not yet covered)
