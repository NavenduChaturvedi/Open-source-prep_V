# Day 4 — Logging that helps

## Today’s target
Use structured severity levels to understand what the application is doing without turning the terminal into a wall of noise.

## Lecture (45 min)

### 1. `print()` is not a logging strategy
`print()` is useful for user-facing CLI output. Logging is for diagnostic events that help a developer or operator understand program behaviour.

Python's standard `logging` module provides levels:
- `DEBUG`: detailed diagnostic information;
- `INFO`: normal significant events;
- `WARNING`: unexpected situation, but execution can continue;
- `ERROR`: an operation failed;
- `CRITICAL`: severe failure that may prevent continued operation.

Choose levels based on meaning, not drama.

### 2. Basic setup
A small application can configure logging near its entry point:

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)
```

In a module:

```python
import logging
logger = logging.getLogger(__name__)

def load_tasks(path):
    logger.debug("Loading tasks from %s", path)
    ...
```

Use parameterised logging (`logger.info("Loaded %d tasks", count)`) rather than eagerly formatting strings.

### 3. Log events, not every line
Useful TaskForge events:
- loading task data;
- successfully exporting a file;
- failing to parse stored JSON;
- rejecting an operation because an ID does not exist.

Unhelpful logging:
- logging every variable on every function call;
- logging the full contents of a user's task file;
- logging the same exception at every layer;
- using ERROR for normal invalid user input.

### 4. Exceptions and logging
If a layer can handle an exception and provide a useful response, it should do so. If an exception is unexpected and needs a traceback, `logger.exception("Could not load task store")` logs the current exception with traceback.

Avoid catching `Exception` everywhere. Catch the specific exceptions you can handle.

### 5. Keep user output separate
The CLI should still display concise, understandable messages. Logs are not a substitute for a helpful message to the user. For example:
- user-facing: `Could not read tasks.json. The file was left unchanged.`
- diagnostic log: exception details and the operation that failed.

## Guided practice (20 min)

1. Add a module-level logger to the persistence layer.
2. Log a DEBUG message when loading begins and INFO when a load succeeds.
3. Log a warning or error when malformed JSON prevents loading, at the layer that has enough context.
4. Keep normal CLI output readable.
5. Use pytest's `caplog` fixture to assert that a meaningful log record is emitted for a failure.

## Independent exercise (15 min)

Review every log statement. For each one, explain:
- why it exists;
- why its level is appropriate;
- whether it could expose private task content;
- whether the same event is already logged elsewhere.

## Review / evidence (10 min)

Provide one example each of DEBUG, INFO, WARNING and ERROR that would make sense in TaskForge.

## Exit check
Why is logging an entire task object usually a bad default?
