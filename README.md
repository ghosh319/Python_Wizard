# Fluent Python Journey

My personal, code-first study log working through *Fluent Python* (Ramalho).
Each chapter gets a folder. Each folder holds paired files:

- `NN_topic.py` — runnable code applying that session's concepts to a
  real domain (material property analysis — tensile tests, stiffness,
  fatigue life, safety margins) instead of the book's own examples.
- `NN_topic.md` — notes: what each concept is, where it's used in the
  code, bugs I hit and how I fixed them, and a checklist of things I
  should be able to explain from memory without looking anything up.

The `.py` files are meant to be run (`python3 filename.py`) — most end
with a `main()` that walks through every concept out loud via print
statements. The `.md` files are meant to be *reread*, not just written
once — that's the actual point of this repo.

## How to use this repo when I come back to it later

1. Open the `.md` file for the topic first, NOT the code. Try to answer
   every item in "Things I need to be able to explain from memory"
   before looking at the code again.
2. Only then open the `.py` file to check myself / fill gaps.
3. If something doesn't click, that's a signal to start a new learning
   session on that specific topic — not to just reread silently.

## Progress

### Chapter 1 — The Python Data Model

| File | Status | Core concepts |
|---|---|---|
| [`01_materials_basic.py`](chapter-01-data-model/01_materials_basic.py) | ✅ Done | `namedtuple`, operator overloading, sequence protocol (`__len__`/`__getitem__`/`__setitem__`), `__getitem__` fallback iteration, Cartesian-product comprehensions, `key=` ranking functions |
| [`02_materials_advanced.py`](chapter-01-data-model/02_materials_advanced.py) | ✅ Done | Descriptors, `abc.ABC`/`@abstractmethod`, frozen dataclasses, `@total_ordering`, `cached_property`, real iterator protocol (`__next__`/`StopIteration`), context managers (`__enter__`/`__exit__`), `typing.Protocol`, `itertools.product` |
| [`03_abc_demo.py`](chapter-01-data-model/03_abc_demo.py) | ✅ Done | Isolated ABC/abstractmethod demo, `super().__init__()` and why skipping it is a silent bug magnet |

### Chapter 2 — An Array of Sequences
*(not started)*

### Chapter 3 — Dictionaries and Sets
*(not started)*

## Key recurring analogies (don't reinvent these each time — reuse them)

- **The electrical socket**: a dunder method is a plug shape; a built-in
  function (`len()`, `for`, `+`) is the socket. Implement the plug once,
  every matching socket in the house works, for free.
- **The `__getitem__` fallback vs. a real iterator**: fallback is a
  delivery driver knocking on every house number in order until one
  refuses; a real iterator (`__iter__`/`__next__`) is handing that driver
  a printed itinerary — no guessing required.
- **`ABC` + `@abstractmethod`**: a signed employment contract, not a job
  description. You can't be "hired" (instantiated) until you prove you
  can do the mandatory task.
- **Descriptors**: a bouncer stationed at ONE specific door (attribute
  name) on a building, checking ID on every entry (`__set__`) and exit
  (`__get__`), regardless of which building (class) that door is
  installed on.

## Setup

```bash
git clone <this-repo-url>
cd fluent-python-journey
python3 chapter-01-data-model/01_materials_basic.py
```

No external dependencies — everything here uses only the Python standard
library, on purpose, to keep the focus on language fundamentals rather
than library APIs.
