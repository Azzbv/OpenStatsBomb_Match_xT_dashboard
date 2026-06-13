"""Compatibility shims for pandera <-> socceraction version skew.

The installed `socceraction` defines its SPADL schema with `pandera.SchemaModel`
and uses the legacy `Field(allow_duplicates=...)` kwarg, both of which were
removed/renamed in newer pandera releases. Importing socceraction therefore
fails at import time unless these names are patched back in *before* socceraction
is imported.

Import this module (``import src.compat  # noqa``) before importing anything from
socceraction. It is idempotent and safe to import multiple times.
"""
import os

# Silence the pandera import-time warning consistently across entry points.
os.environ.setdefault("DISABLE_PANDERA_IMPORT_WARNING", "True")

import pandera as pa

# socceraction subclasses pa.SchemaModel; modern pandera renamed it DataFrameModel.
if not hasattr(pa, "SchemaModel") and hasattr(pa, "DataFrameModel"):
    pa.SchemaModel = pa.DataFrameModel

# socceraction calls Field(allow_duplicates=...); modern pandera uses `unique`.
_original_field = pa.Field


def _patched_field(*args, **kwargs):
    if "allow_duplicates" in kwargs:
        kwargs["unique"] = not kwargs.pop("allow_duplicates")
    return _original_field(*args, **kwargs)


if not getattr(pa.Field, "_is_patched", False):
    _patched_field._is_patched = True
    pa.Field = _patched_field
