"""Regression: event callback for entity state writes must stay on event loop."""

import ast
from pathlib import Path


def test_source_changed_callback_marked_for_event_loop():
    remote_source = (
        Path(__file__).resolve().parents[1]
        / "custom_components" / "charm" / "remote.py"
    ).read_text()
    module = ast.parse(remote_source)
    klass = next(
        n for n in module.body if isinstance(n, ast.ClassDef) and n.name == "CharmRemote"
    )
    callback = next(
        n for n in klass.body
        if isinstance(n, ast.FunctionDef) and n.name == "_source_changed"
    )
    decorators = [
        d.id for d in callback.decorator_list if isinstance(d, ast.Name)
    ]
    assert "callback" in decorators
