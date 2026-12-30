"""Check Python code String Formatting Style (SFS).

This is a plugin for the tool flake8 tool for checking Python source code.
"""

import ast
import keyword
from string import Formatter

from flake8 import utils as stdin_utils

__version__ = "1.0.1"

plugin_prefix = "SFS"


def _has_named_fields(value):
    """Recognise simple f-string candidates without evaluating expressions."""
    found = False
    try:
        for _, field, _, conversion in Formatter().parse(value):
            if field is None:  # Literal text, including escaped braces.
                continue
            if not field.isidentifier() or keyword.iskeyword(field):
                return False
            if conversion not in (None, "s", "r", "a"):
                return False
            found = True
    except ValueError:
        # Unmatched braces or a malformed replacement field.
        return False
    return found


class StringFormatStyleChecker:
    """Checker of Python code for string formatting style."""

    name = "flake8-sfs"
    version = __version__

    def __init__(self, tree, filename):
        """Initialise the plugin for a new Python file."""
        self.filename = filename
        self.tree = tree

    def run(self):
        """Check the string formatting style of this file."""
        if self.filename == "stdin":
            lines = stdin_utils.stdin_get_value()
            tree = ast.parse(lines)
        elif self.tree:
            tree = self.tree
        else:
            with open(self.filename) as f:
                tree = ast.parse(f.read())

        percent_bytes = set()
        percent_strings = set()
        format_method = set()
        str_format = set()
        f_strings = set()
        literals = set()
        templates = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.JoinedStr):
                f_strings.add((node.lineno, node.col_offset))
                templates.update(node.values)
            elif hasattr(ast, "TemplateStr") and isinstance(node, ast.TemplateStr):
                templates.update(node.values)
            elif isinstance(node, ast.Expr):
                # Standalone strings, notably docstrings, are not interpolated.
                templates.add(node.value)
            elif isinstance(node, ast.Attribute) and node.attr in (
                "format",
                "format_map",
            ):
                # Include bound methods used as callbacks, not just calls.
                templates.add(node.value)
            elif isinstance(node, ast.Constant):
                if isinstance(node.value, str) and "{" in node.value:
                    literals.add(node)
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod):
                # Percent operator - could be string formatting
                if isinstance(node.left, ast.Constant):
                    node_left_value = node.left.value
                    if isinstance(node_left_value, str):
                        # String!
                        percent_strings.add((node.lineno, node.col_offset))
                    elif isinstance(node_left_value, bytes):
                        percent_bytes.add((node.lineno, node.col_offset))
                    else:
                        continue
            elif (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in ("format", "format_map")
            ):
                if isinstance(node.func.value, ast.Constant) and isinstance(
                    node.func.value.value, str
                ):
                    if node.func.attr == "format":
                        format_method.add((node.lineno, node.col_offset))
                elif (
                    isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "str"
                    and node.args
                    and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)
                ):
                    templates.add(node.args[0])
                    if node.func.attr == "format":
                        str_format.add((node.lineno, node.col_offset))

        missing_prefix = {
            (node.lineno, node.col_offset)
            for node in literals - templates
            if _has_named_fields(node.value)
        }

        # Avoid duplicate messages
        for msg_str, msg_values in (
            ("101 String literal formatting using percent operator.", percent_strings),
            ("102 Bytes literal formatting using percent operator.", percent_bytes),
            ("201 String literal formatting using format method.", format_method),
            ("202 String formatting with str.format('...', ...) directly.", str_format),
            ("301 String literal formatting using f-string.", f_strings),
            ("302 Possible missing f-string prefix.", missing_prefix),
        ):
            for line, col in sorted(msg_values):
                yield (line, col, plugin_prefix + msg_str, type(self))
