"""Prior-knowledge demo (Chapter 3): generators & `yield`.

Generators are the foundation of coroutines (`async`/`await`) and
of FastAPI's `yield` dependencies (setup/teardown), see example 4.

Run: python yield_demo.py

Core idea: `yield` turns a function into a generator.
Instead of returning all values at once in a list,
the generator delivers the values one at a time, on demand.
"""


# 1) Classic comparison: list vs. generator
def numbers_as_list(n):
    result = []
    for i in range(n):
        result.append(i * i)
    return result  # builds the complete list in memory


def numbers_as_generator(n):
    for i in range(n):
        yield i * i  # delivers one value, pauses, waits for the next next()


# 2) Lazy evaluation: only compute when someone asks
def countdown(start):
    print(f"Generator starts at {start}")
    while start > 0:
        yield start
        start -= 1
    print("Generator done.")


# 3) Practical: read a file line by line without loading all of it
def read_large_file(pfad):
    with open(pfad, encoding="utf-8") as f:
        for zeile in f:
            yield zeile.rstrip("\n")


# 4) Typical FastAPI: yield in a dependency for setup/teardown
def db_session():
    session = {"id": 1, "open": True}        # setup
    print("Session opened")
    try:
        yield session                         # the request runs here
    finally:
        session["open"] = False               # teardown ALWAYS runs
        print("Session closed")


if __name__ == "__main__":
    print("--- List vs. generator ---")
    print("List:     ", numbers_as_list(5))
    print("Generator:", numbers_as_generator(5))          # <generator object ...>
    print("Values:   ", list(numbers_as_generator(5)))    # only computed here

    print("\n--- Countdown (lazy) ---")
    for x in countdown(3):
        print("  ->", x)

    print("\n--- DB session pattern (yield in dependency) ---")
    gen = db_session()
    session = next(gen)            # setup phase up to the yield
    print("using session:", session)
    try:  # noqa: SIM105 — explicit, so the StopIteration mechanism stays visible
        next(gen)                  # continue -> triggers finally
    except StopIteration:
        pass
