# 03_abc_demo.py — Notes

**Purpose:** isolated, minimal demo of `abc.ABC` + `@abstractmethod`,
stripped out of the materials domain so the CONCEPT is easier to see
without engineering formulas in the way.

## What it proves, step by step

1. `Sensor(ABC)` cannot be instantiated directly — `TypeError`, even with
   zero missing methods on your own end; inheriting from `ABC` alone blocks
   direct instantiation.
2. `BrokenSensor` (a subclass that forgot to implement `read_value()`) is
   *also* blocked — same `TypeError`, naming the specific missing method.
   Doing other work correctly (`__init__`) doesn't matter if even one
   `@abstractmethod` is left unfulfilled.
3. `TemperatureSensor` / `PressureSensor` — contract fulfilled, both
   implement `read_value()` with completely different logic. `describe()`
   (a NORMAL, non-abstract method) is inherited unchanged by both — proof
   that only `@abstractmethod`-marked methods are mandatory.
4. `isinstance(s, Sensor)` still returns `True` — the inheritance
   relationship is fully real and checkable, even though `Sensor` itself
   can never be directly constructed.

## Key correction from this session

`from abc import abc, abstractmethod` is WRONG — Python is case-sensitive.
It's `from abc import ABC, abstractmethod`. `abc` (lowercase) is the module;
`ABC` (uppercase) is the specific class inside it.

## `super().__init__(...)` — why not just duplicate `self.name = name`?

Covered in depth in this session. Short version:

- Duplicating `self.name = name` in every subclass works ONLY until the
  parent's `__init__` gains new behavior (validation, extra fields, a
  timestamp, etc.) — then every subclass that skipped `super()` silently
  falls out of sync. No error, just missing behavior.
- `super().__init__(name)` delegates to the parent's setup logic in ONE
  place. Every subclass automatically stays in sync with future changes.
- This is the DRY principle (Don't Repeat Yourself) applied to constructors.

## Things I need to be able to explain from memory

- [ ] Why does `Sensor("Generic")` fail with the SAME error shape as
      `BrokenSensor("Incomplete")`? What do both violations have in common?
- [ ] What's the difference between `@abstractmethod` blocking instantiation
      vs. a bare `raise NotImplementedError` with no `@abstractmethod`
      decorator at all? (Timing of when the mistake is caught.)
- [ ] Walk through the `super()` call chain diagram from memory.

## Related conversation topics
- ABC vs. plain `raise NotImplementedError` (enforcement timing comparison table)
- Mapped 1:1 back to `Material`/`DuctileMetal`/`BrittleCeramic` in file 02
