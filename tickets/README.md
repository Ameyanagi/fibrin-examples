# Catch a Blood error in Python

Try to book −3 tickets. The Blood function rejects the quantity and the caller catches a normal Python exception. Use `str(error)` for a message and `error.code` for the integer the person entered. This demo validates a count locally. It makes no reservations.

## Run the example

Install [Blood and Fibrin’s native build prerequisites](https://github.com/Ameyanagi/fibrin#try-it), including Clang, Git and the Python development headers. From this folder, use CPython 3.11 or later.

```sh
blood toolchain install 0.0.30
python3 -m venv .venv
. .venv/bin/activate
python -m pip install 'git+https://github.com/Ameyanagi/fibrin.git@c7ad42be9f0d6470f4f130660f2df46cb0394c52'
fibrin verify --engine both --bindings
fibrin develop
python book.py
```

The first verification may fetch the test dependency pinned in [package.lock](package.lock). It exercises the [Blood property](src/tickets_tests.blood) on the native and VM engines. Fibrin then calls `count` directly in Blood and through the wheel on the same generated inputs. It checks the return value, exception, message and `code`, and prints a replay command for a mismatch. Finally it runs the [Python assertions](tests/test_tickets.py) against the wheel.

Running [book.py](book.py) prints two lines.

```text
Count cannot be negative
-3
```

## Follow the value

```rust
/// @py(exception="ValueError")
pub struct InputError { message: str, code: i64 }

pub fn count(n: i64) -> i64 fails { InputError } {
    if n < 0 {
        fail InputError { message: "Count cannot be negative", code: n }
    }
    n
}
```

```python
import tickets

try:
    tickets.count(-3)
except tickets.InputError as error:
    print(error)
    print(error.code)
```

1. [tickets.blood](src/tickets.blood) declares `InputError` with `@py(exception="ValueError")`. The `fails` clause names this type. When `n` is negative, `fail` puts the message and `n` in the error.
2. [pyproject.toml](pyproject.toml) sets `rich-errors = true` under `[tool.fibrin]`. Fibrin includes public scalar fields on the Python exception. Here `code` is the rejected quantity because the function explicitly assigns `code: n`. This field name has no special meaning to Fibrin.
3. Catch `tickets.InputError` to handle this exact case. A broader `except ValueError` also catches it. If you disable rich errors and rebuild, the class and message remain available and the extra `code` field stays in Blood.

Try changing `-3` to `3`. The function returns `3`. The example prints nothing on success because both print statements live in the exception handler. Run `python -c 'import tickets; print(tickets.count(3))'` to see that return value.

Use `help(tickets.count)` to inspect the generated API. The [Fibrin error guide](https://github.com/Ameyanagi/fibrin/blob/main/docs/errors.md) also covers `Result`, excluding private fields and preserving exceptions from callbacks.
