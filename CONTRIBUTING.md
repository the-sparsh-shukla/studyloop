# Contributing

Thanks for stopping by. StudyLoop is deliberately small: standard library
only, one JSON file, no plugins. Please keep it that way.

## Getting set up

```bash
git clone https://github.com/the-sparsh-shukla/studyloop.git
cd studyloop
python -m pip install -e .
```

Python 3.10 or newer is required. There are no runtime dependencies to
install beyond that.

## Running the tests

```bash
python -m unittest discover -s tests -v
```

CI runs the same command on Python 3.10–3.13, then smoke-tests the CLI.

## Ground rules

- Keep the scheduler deterministic. `--today` exists so behaviour can be
  reproduced on any date; new date logic should respect it.
- Add a test for every behaviour change, and name it for the behaviour.
- Update `CHANGELOG.md` under **Unreleased** when you change behaviour.
- Match the existing style: short docstrings, plain error messages,
  four-space indentation, no new dependencies without a good reason.
