from __future__ import annotations

from enum import StrEnum


class InputType(StrEnum):
    STRING = "string"
    MULTILINE_STRING = "multiline_string"
    INT = "int"
    FLOAT = "float"
    BOOL = "bool"
    CHOICE = "choice"
    MULTI_CHOICE = "multi_choice"
    FILE = "file"
    DIRECTORY = "directory"
    PASSWORD = "password"
    DATE = "date"
    DATETIME = "datetime"
    JSON = "json"
    EXISTING_FILE = "existing_file"
    EXISTING_DIRECTORY = "existing_directory"


class DiagnosticSeverity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
