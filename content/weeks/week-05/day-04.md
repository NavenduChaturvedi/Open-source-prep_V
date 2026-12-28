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

## Expanded teaching module — Logging that helps

`print()` is for normal user-facing CLI output. Logging is a diagnostic record for developers/operators. Use DEBUG for detailed investigation, INFO for significant normal events, WARNING for unexpected but recoverable situations, ERROR for failed operations and CRITICAL when the application cannot safely continue.

Create a module-level logger with `logger = logging.getLogger(__name__)`; configure handlers/formatting near the application entry point. Prefer parameterized calls such as `logger.info("Loaded %d tasks", count)`. `logger.exception("Could not load task store")` records the current traceback inside an exception handler. Log at the layer that can add context and decide what happens next; logging the same exception at every layer creates duplicated noise.

Do not log secrets, tokens or full private data files. Keep user-facing messages concise and technical logs useful. Exercise: log a DEBUG event at load start, INFO on success and an exception traceback on malformed JSON. Change the log level and observe which messages appear; remove duplicates and sensitive content.

## Deep dive — Logs should explain what happened without leaking everything

A log is a record of an event that helps a developer or operator understand a program's behaviour after the fact. It is not a transcript of every line executed. Good logs answer: what operation happened, which relevant record or resource was involved, whether it succeeded, and what failed.

### Severity levels are signals

- `DEBUG`: detailed diagnostic information useful during development.
- `INFO`: normal milestones, such as successful import of 42 tasks.
- `WARNING`: something unexpected happened but the program can continue, such as a deprecated configuration value.
- `ERROR`: an operation failed and needs attention.
- `CRITICAL`: the application cannot continue safely.

Choose levels consistently. If every event is an error, the logs stop communicating priority.

### Configure once near the application boundary

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)
```

Use a module-level logger named after the module. Library modules should generally obtain a logger but avoid configuring the root logger themselves; the application entry point owns global logging policy. This lets a test, CLI or future web app decide where logs go.

### Log context, not secrets

```python
logger.info("Loaded %d tasks from %s", len(tasks), path)
```

Parameterized logging defers string formatting until needed. Include useful context such as operation name, task ID or file path. Do not log passwords, API tokens, private user data or entire sensitive payloads. Logs often persist longer and are visible to more people than the original input.

### Exceptions: keep the traceback

```python
try:
    save_tasks(path, tasks)
except OSError:
    logger.exception("Could not save tasks to %s", path)
    raise
```

`logger.exception()` should be called inside an exception handler; it includes exception information and traceback. Re-raise when the current layer cannot recover. If the CLI is the right layer to convert the failure into a friendly message, catch it there. Avoid logging the same exception at every layer, which creates duplicate noise.

### Separate user output from diagnostics

A user needs a short message such as `Could not save tasks. Check that the data folder is writable.` A developer may need a traceback and detailed path. Keep these channels conceptually separate. In many command-line applications, logs go to stderr while normal command output goes to stdout; this makes output easier to pipe or redirect.

**Exercise:** add logs for application startup, task import count, successful save, malformed input and failed persistence. Verify the severity levels. Then inspect the log and ask whether it explains the event without exposing private content. Remove noisy per-loop logs that add no diagnostic value.

## Assigned lecture and learning resources

- **Primary video:** [Corey Schafer — Logging Advanced: Loggers, Handlers, and Formatters](https://www.youtube.com/watch?v=jxmzY9soFXg). For basic configuration, watch [Logging Basics](https://www.youtube.com/watch?v=-ARI4Cz-awo). The full [Corey Schafer — Python Tutorials playlist](https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU) is available for further review.
- **Reference:** [Python Logging HOWTO](https://docs.python.org/3/howto/logging.html) and [Logging Cookbook](https://docs.python.org/3/howto/logging-cookbook.html).
- **Practice:** configure logging once in the application entry point; use module-level loggers elsewhere.

**Required study method:** read the lesson, watch only the assigned video/topic, pause to reproduce the example, then complete the practical task without copying. Passive playback alone does not count as completion.
