"""Load collaboration tools from this checkout or their published main revision.

Sibling loading is explicit rather than dependent on the caller's sys.path.
Modules are cached by their public names, so a v1-to-v2 bridge cannot create
multiple incompatible copies of Refused. Command wrappers extract every named
sibling before running a tool from a temporary directory.
"""
import importlib.util
import sys
import types
from pathlib import Path


def load(name):
    if name in sys.modules:
        return sys.modules[name]
    filename = name + ".py"
    path = Path(__file__).resolve().with_name(filename)
    if path.is_file():
        spec = importlib.util.spec_from_file_location(name, str(path))
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        try:
            spec.loader.exec_module(module)
        except BaseException:
            sys.modules.pop(name, None)
            raise
        return module
    import subprocess
    result = subprocess.run(["git", "show", "origin/main:scripts/" + filename],
                            capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError("cannot load %s; use a full checkout of main" % name)
    module = types.ModuleType(name)
    module.__file__ = "origin/main:scripts/" + filename
    sys.modules[name] = module
    try:
        exec(compile(result.stdout, module.__file__, "exec"), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module
