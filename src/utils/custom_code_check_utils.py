"""Check LLM-written Manim scene code before it runs: imports, names and shape, each refusal saying what to write."""

from __future__ import annotations

import ast

from models.visual_errors import CustomCodeError

ALLOWED_MODULES = ("manim", "numpy", "math")                 # what the scene code may import, nothing else
BANNED_NAMES = frozenset({"open", "exec", "eval", "compile", "__import__", "getattr", "setattr", "delattr",
                          "globals", "locals", "vars", "input", "breakpoint", "exit", "quit", "help", "memoryview",
                          "os", "sys", "subprocess", "socket", "shutil", "pathlib", "importlib", "builtins",
                          "requests", "urllib"})              # file, process, network and reflection access
BANNED_SELF_CALLS = frozenset({"play", "wait", "render", "construct"})  # the harness owns time; code returns animations
MAX_LINES = 200                                               # a scene longer than this is not one scene
SCENE_CLASS = "Scene"                                         # the class the code must define
BASE_CLASS = "CustomScene"                                    # the base the harness provides


def _check_imports(tree: ast.Module) -> None:
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [alias.name.split(".")[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [(node.module or "").split(".")[0]]
        else:
            continue
        refused = [name for name in names if name not in ALLOWED_MODULES]
        if refused:
            raise CustomCodeError(f"line {node.lineno}: import of {refused} is not allowed; only "
                                  f"{', '.join(ALLOWED_MODULES)} may be imported")


def _check_names(tree: ast.Module) -> None:
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            raise CustomCodeError(f"line {node.lineno}: `{node.id}` is not allowed in scene code")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise CustomCodeError(f"line {node.lineno}: `.{node.attr}` is not allowed in scene code")
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in BANNED_SELF_CALLS
                and isinstance(node.func.value, ast.Name) and node.func.value.id == "self"):
            raise CustomCodeError(f"line {node.lineno}: do not call `self.{node.func.attr}`; return the animations "
                                  f"from the animation method and the harness plays them in the animation's time")


def _find_scene_class(tree: ast.Module) -> ast.ClassDef:
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == SCENE_CLASS:
            bases = [base.id for base in node.bases if isinstance(base, ast.Name)]
            if BASE_CLASS not in bases:
                raise CustomCodeError(f"line {node.lineno}: write `class {SCENE_CLASS}({BASE_CLASS}):`")
            return node

    raise CustomCodeError(f"the code must define `class {SCENE_CLASS}({BASE_CLASS}):` at the top level")


def check_custom_code(code: str,
                      animation_count: int) -> None:
    """Refuse code that imports, names or calls what the sandbox forbids, or lacks a `animation_N` method for every animation."""

    if len(code.splitlines()) > MAX_LINES:
        raise CustomCodeError(f"the code has {len(code.splitlines())} lines; keep one scene under {MAX_LINES}")
    try:
        tree = ast.parse(code)
    except SyntaxError as broken:
        raise CustomCodeError(f"line {broken.lineno}: {broken.msg}") from broken
    _check_imports(tree)
    _check_names(tree)
    scene = _find_scene_class(tree)
    methods = {node.name for node in scene.body if isinstance(node, ast.FunctionDef)}
    missing = [f"animation_{index}" for index in range(1, animation_count + 1) if f"animation_{index}" not in methods]
    if missing:
        raise CustomCodeError(f"`{SCENE_CLASS}` lacks {missing}; write one method per animation, each returning a list "
                              f"of animations")
