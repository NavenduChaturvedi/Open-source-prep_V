# Week 4 revision — Practical Python

## Collections
| Type | Ordered? | Mutable? | Typical use |
|---|---|---|---|
| list | Yes | Yes | Sequence of changing items |
| tuple | Yes | No | Fixed sequence / record |
| set | No positional order guarantee | Yes | Unique values and membership |
| dict | Insertion ordered | Yes | Key-value lookup |

## Function habits
- Keep one clear responsibility per function.
- Prefer arguments and return values over global state.
- Avoid mutable default parameters.
- Use keyword arguments when they improve clarity.
- Use `sorted()` for a new sorted list; `.sort()` mutates a list.

## Useful iteration
```python
for index, item in enumerate(items, start=1):
    ...

for left, right in zip(left_items, right_items):
    ...

filtered = [item for item in items if condition(item)]
unique = {item["priority"] for item in tasks}
mapping = {item["id"]: item for item in tasks}
```

## Exceptions
```python
try:
    value = int(raw)
except ValueError:
    print("Please enter a valid integer.")
else:
    print("Parsed:", value)
```
Catch the narrow exception you expect. Do not hide bugs with blanket exception handlers.

## Modules
```python
if __name__ == "__main__":
    main()
```
Use modules to separate responsibilities. Avoid wildcard imports.

## Files and JSON
```python
from pathlib import Path
import json

path = Path.home() / ".taskforge" / "tasks.json"
path.parent.mkdir(parents=True, exist_ok=True)

with path.open("w", encoding="utf-8") as file:
    json.dump(tasks, file, indent=2)

with path.open("r", encoding="utf-8") as file:
    tasks = json.load(file)
```
- `json.load(file)` reads from a file object.
- `json.loads(text)` parses a string.
- `json.dump(value, file)` writes to a file object.
- `json.dumps(value)` returns JSON text.

## CSV
Use `csv.DictWriter` / `csv.DictReader`, not `split(",")`. Open CSV output with `newline=""` and an explicit encoding.

## Iterators and generators
- Iterable: can provide an iterator.
- Iterator: yields next values.
- Generator: iterator commonly created with `yield`.
- Generators are lazy and usually single-pass.

## Type hints
Hints document expected types and support static analysis. They are not automatic runtime validation.

## TaskForge checklist
- [ ] `add`
- [ ] `list`
- [ ] `done`
- [ ] `export`
- [ ] JSON persistence
- [ ] input validation
- [ ] useful errors
- [ ] README and examples
- [ ] no secrets or generated files committed
