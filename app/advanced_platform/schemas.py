"""Small, dependency-free JSON-Schema validator for tool arguments/outputs.

Supports the subset of JSON Schema used by MCP tools: type, properties,
required, additionalProperties, enum, const, numeric/string/array bounds and
pattern.  This keeps validation synchronous and predictable without pulling a
schema library into the hot path.
"""

from __future__ import annotations

import re
from typing import Any


class SchemaValidationError(ValueError):
    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors) if errors else "schema validation failed")


_TypeCheck = type | tuple[type, ...]

_TYPE_CHECKS: dict[str, _TypeCheck] = {
    "object": dict,
    "array": list,
    "string": str,
    "integer": int,
    "number": (int, float),
    "boolean": bool,
    "null": type(None),
}


def _matches_type(value: Any, expected: str) -> bool:
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    expected_type = _TYPE_CHECKS.get(expected)
    if expected_type is None:
        return True
    return isinstance(value, expected_type)


def validate_schema(value: Any, schema: dict[str, Any] | None, path: str = "$") -> None:
    """Validate *value* against *schema*; raise :class:`SchemaValidationError`."""
    if schema is None:
        return
    if not isinstance(schema, dict):
        return

    if "const" in schema and value != schema["const"]:
        raise SchemaValidationError([f"{path}: expected const {schema['const']!r}"])

    if "enum" in schema and value not in schema["enum"]:
        raise SchemaValidationError([f"{path}: value {value!r} is not one of {schema['enum']!r}"])

    expected = schema.get("type")
    if expected is not None:
        allowed = expected if isinstance(expected, list) else [expected]
        if not any(_matches_type(value, item) for item in allowed):
            raise SchemaValidationError(
                [f"{path}: expected type {allowed}, got {type(value).__name__}"]
            )

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            raise SchemaValidationError([f"{path}: string is too short"])
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            raise SchemaValidationError([f"{path}: string is too long"])
        pattern = schema.get("pattern")
        if pattern and re.search(pattern, value) is None:
            raise SchemaValidationError([f"{path}: string does not match pattern {pattern!r}"])

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            raise SchemaValidationError([f"{path}: value is below minimum"])
        if "maximum" in schema and value > schema["maximum"]:
            raise SchemaValidationError([f"{path}: value is above maximum"])
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            raise SchemaValidationError([f"{path}: value is not above exclusiveMinimum"])
        if "exclusiveMaximum" in schema and value >= schema["exclusiveMaximum"]:
            raise SchemaValidationError([f"{path}: value is not below exclusiveMaximum"])

    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            raise SchemaValidationError([f"{path}: array is too short"])
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            raise SchemaValidationError([f"{path}: array is too long"])
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, item in enumerate(value):
                validate_schema(item, item_schema, f"{path}[{index}]")

    if isinstance(value, dict):
        properties = schema.get("properties") or {}
        required = schema.get("required") or []
        for key in required:
            if key not in value:
                raise SchemaValidationError([f"{path}: missing required property {key!r}"])
        additional = schema.get("additionalProperties", True)
        for key, item in value.items():
            if key in properties:
                validate_schema(item, properties[key], f"{path}.{key}")
            elif additional is False:
                raise SchemaValidationError([f"{path}: unexpected property {key!r}"])
            elif isinstance(additional, dict):
                validate_schema(item, additional, f"{path}.{key}")

    for combinator in ("anyOf", "oneOf"):
        if combinator in schema:
            alternatives = schema[combinator]
            matches = 0
            for alternative in alternatives:
                try:
                    validate_schema(value, alternative, path)
                except SchemaValidationError:
                    continue
                matches += 1
            required_matches = 1 if combinator == "anyOf" else 1
            if matches < required_matches or (combinator == "oneOf" and matches != 1):
                raise SchemaValidationError([f"{path}: does not match {combinator}"])


def validate_tool_arguments(arguments: dict[str, Any], schema: dict[str, Any] | None) -> None:
    validate_schema(arguments, schema or {"type": "object", "properties": {}}, "$")


def validate_tool_output(output: Any, schema: dict[str, Any] | None) -> None:
    if schema:
        validate_schema(output, schema, "$result")
