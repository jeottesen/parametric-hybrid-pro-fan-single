"""FreeCADCmd has no GUI, and CfdOF imports and calls FreeCADGui all over (commands, task panels, selection). This stub makes every FreeCADGui attribute a harmless no-op so CfdOF's object model and case writer run in `FreeCADCmd` (issue #21).

Import it first in a FreeCADCmd script: `import headless`."""

import builtins
import sys
import types


class _NoOp:
    """a callable, indexable, iterable object that does nothing and returns itself"""

    def __call__(self, *args, **kwargs):
        return self

    def __getattr__(self, name):
        return self

    def __iter__(self):
        return iter(())

    def __bool__(self):
        return False


class _GuiStub(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return _NoOp()


_stub = _GuiStub("FreeCADGui")
sys.modules["FreeCADGui"] = _stub
builtins.FreeCADGui = _stub  # CfdOF uses it as a global
