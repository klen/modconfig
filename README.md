# modconfig

[![Tests](https://github.com/klen/modconfig/workflows/tests/badge.svg)](https://github.com/klen/modconfig/actions)
[![PyPI](https://img.shields.io/pypi/v/modconfig)](https://pypi.org/project/modconfig/)
[![Python](https://img.shields.io/pypi/pyversions/modconfig)](https://pypi.org/project/modconfig/)
[![License](https://img.shields.io/pypi/l/modconfig)](https://opensource.org/licenses/MIT)

Hierarchical configuration using native Python modules.

## Motivation

Python already provides everything needed to organize application configuration — modules, imports, inheritance through composition, and a rich type system.
`modconfig` builds on these features, keeping configuration alongside your application code without introducing a separate configuration language or schema.

A typical application defines shared defaults and environment-specific overrides:

```text
|- myapp/
|  |- __init__.py
|  |- config/
|  |  |- __init__.py
|  |  |- defaults.py
|  |  |- production.py
|  |  |- stage.py
|  |  |- tests.py
|  | ...
```

Environment modules can import the shared defaults and override only what
changes:

```python
# myapp/config/defaults.py
DEBUG = False
DATABASE: dict[str, str] = {"host": "localhost"}

# myapp/config/production.py
from .defaults import *

DATABASE["host"] = "db.example.com"
```

`modconfig` picks the first importable module from a list of candidates and
turns its public attributes into config options. Because configuration modules
are regular Python code, values can be paths, computed expressions, imports
from shared modules, or objects — there is no separate config format or schema
language to maintain.

Options keep their Python types: type hints in the module (for example
`LIMIT: int = 5`) or the type of the first value are used to convert later
overrides, and invalid values are logged and ignored. Values can be overridden
with keyword arguments, OS environment variables, or `.env` files.

## Requirements

- Python >= 3.11

## Installation

```bash
pip install modconfig
```

## Usage

See the [example](https://github.com/klen/modconfig/tree/develop/example) as a
simple reference.

Initialize the config in your app and use it anywhere:

```python
from modconfig import Config

cfg = Config(
    # instead an import path it could be the module itself
    "myapp.config.production",
    # Override any options
    ANY_OPTION1="VALUE",
    ANY_OPTION2="VALUE",
)

assert cfg.DATABASE
assert cfg.ANY_OPTION1
```

Option names are case-insensitive: `cfg.DATABASE`, `cfg.database` and
`cfg["database"]` return the same value. The type of an option comes from the
first value it receives, or from a bare type hint in the config module
(`LIMIT: int = 5`); anything set later is converted to that type, and a value
that cannot be converted is logged and ignored.

### Fallbacks

With several modules, `modconfig` uses the first one it can import:

```python
from modconfig import Config

cfg = Config("myapp.config.local", "myapp.config.production", ANY_OPTION1="VALUE")

assert cfg.DATABASE
assert cfg.ANY_OPTION1
```

### Environments

The module path may be set as an ENV variable:

```python
import os

from modconfig import Config

# Let's define an env var
os.environ["MODCONFIG"] = "myapp.config.production"

cfg = Config("env:MODCONFIG", "myapp.config.local")
assert cfg.DATABASE
```

### Custom environment variables

Any option may be overridden with an ENV variable via `update_from_env()`.
Values are parsed as JSON when possible, so dicts and lists work; anything else
stays a string.

ENV variables for options that do not exist in the config are ignored.

```python
cfg = Config("myapp.config.production")
cfg.update_from_env()
```

To pick up overrides only for your app, pass a prefix:

```python
cfg.update_from_env(prefix="APP_")
# APP_DATABASE overrides DATABASE, DEMOENV is ignored
```

### Environment files

Options can also be overridden from `.env` files. Multiple files are applied
in order, so later files override earlier values; missing files are skipped:

```python
cfg.update_from_envfile(".env.local", ".env")
```

A prefix works the same way as for `update_from_env`:

```python
cfg.update_from_envfile(".env", prefix="APP_")
```

### Typed config

Generate a typed `Config` subclass from the first importable module:

```python
from modconfig import generate_config

source = generate_config("myapp.config.local", "myapp.config.production")
```

Save the generated source to a module and use its class as a drop-in
replacement for `Config`:

```python
from settings import TypedConfig

cfg = TypedConfig("myapp.config.local", "myapp.config.production")
cfg.DATABASE  # typed by the IDE
```

The generator uses annotations from the module and infers types from values
when annotations are missing. The generated class warns when the options loaded
at runtime differ from the generated fields. Pass `name="Settings"` to generate
a different class name.

See [tests](https://github.com/klen/modconfig/tree/develop/tests) for
more examples.

## Limitations

Configuration modules are Python code, so importing one executes it. Keep them
as trusted as the application itself.

Only the first importable module in the list is used. The rest are fallbacks for
when an earlier module is missing, not layers that get merged.

ENV overrides apply only to options that already exist in the config; unknown
variables are ignored rather than added.

Because an option keeps the type of its first value, replacing an `int` with a
`str` later does not work: the string is converted back to an `int` or dropped.

## Bug tracker

If you have any suggestions, bug reports or annoyances please report them to
the issue tracker at <https://github.com/klen/modconfig/issues>.

## Contributing

Development of the project happens at
<https://github.com/klen/modconfig>.

## License

Licensed under a [MIT license](https://opensource.org/licenses/MIT).
