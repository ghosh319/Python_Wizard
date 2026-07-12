# 01_materials_basic.py — Notes

**Source:** Fluent Python, Chapter 1 — "The Python Data Model"
**Companion example in the book:** `FrenchDeck` (playing cards)
**My domain:** material property analysis (tensile tests, stiffness, ranking)

## Core idea of this file

Python's built-ins (`len()`, `for`, `+`, `in`, `random.choice`, `random.shuffle`,
`sorted()`) are not special-cased for your objects. They work with ANY object
that implements the correctly-named **dunder methods**. This is the "electrical
socket" analogy: the dunder method is the plug shape; the built-in function is
the socket. Implement the plug once, get every matching socket in the house
for free.

## Concepts covered, and where

| Concept | Class / function | What it unlocks |
|---|---|---|
| `collections.namedtuple` | `StressStrainPoint` | Self-documenting, lightweight, immutable data point (`.strain`, `.stress` instead of `[0]`, `[1]`) |
| Operator overloading | `Vector3D.__add__`, `__mul__`, `__matmul__`, `__abs__`, `__bool__` | `v1 + v2`, `v * 2`, `v1 @ v2` (dot product), `abs(v)`, `bool(v)` |
| `__iter__` for a fixed-size object | `Vector3D.__iter__` | Unpacking: `x, y, z = v` |
| `__format__` | `Vector3D.__format__` | `f"{v:.2f}"` — delegates format spec per component |
| Sequence protocol via composition | `MaterialSample.__len__`, `__getitem__` | `len(sample)`, `sample[0]`, slicing |
| `__getitem__` branching on `slice` vs `int` | `MaterialSample.__getitem__` | Slicing returns a *new* `MaterialSample`, not a raw list |
| FrenchDeck-style collection | `MaterialDatabase.__len__`, `__getitem__`, `__setitem__` | `len(db)`, `db[0]`, `db[:3]`, and (via `__setitem__`) `random.shuffle(db)` |
| **Deliberately missing** `__iter__` on `MaterialDatabase` | — | Forces `for` loops and `in` to use the **fallback protocol**: repeated `__getitem__(0)`, `(1)`, `(2)`... until `IndexError` |
| Cartesian product via nested comprehension | `MaterialDatabase.__init__` | `materials × temperatures`, same pattern as `ranks × suits` in `FrenchDeck` |
| `key=` ranking function | `stiffness_to_weight_rank` | Same pattern as the book's `spades_high(card)` — collapse multiple properties into one sortable number |

## Things I need to be able to explain from memory

- [ ] Why does `len(x)` call `x.__len__()` but isn't itself a method?
- [ ] Why does `random.shuffle()` need `__setitem__`, not just `__getitem__`?
- [ ] What's the difference between the `__getitem__` fallback and a *real* iterator? (see file 02 / 03 for the real iterator contrast)
- [ ] Why did `MaterialSample.__getitem__` need to check `isinstance(position, slice)`?

## Bugs I hit and fixed here

- Typo `_getitem__` (one leading underscore) instead of `__getitem__` (two) —
  Python silently treats it as an unrelated ordinary method. No error until
  something tries to index the object. `TypeError: object is not subscriptable`
  is the tell.

## Related conversation topics
- Function vs. method
- f-strings
- `collections.namedtuple` deep dive
- `for` loop fallback via `__getitem__`
