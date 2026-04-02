from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .enums import DiagnosticSeverity, InputType


class ChoiceOption(BaseModel):
    value: str
    label: str


class VisibilityRule(BaseModel):
    field: str
    equals: Any | None = None
    not_equals: Any | None = None
    in_values: list[Any] = Field(default_factory=list)
    not_in_values: list[Any] = Field(default_factory=list)
    truthy: bool | None = None


class DependencyRule(BaseModel):
    field: str
    required_value: Any


class ExecutionOptions(BaseModel):
    capture_return_value: bool = True
    emit_lifecycle_logs: bool = True


class ScriptInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    label: str
    input_type: InputType
    required: bool = False
    default: Any = None
    help_text: str = ""
    placeholder: str = ""
    choices: list[ChoiceOption] = Field(default_factory=list)
    min_value: int | float | None = None
    max_value: int | float | None = None
    min_length: int | None = None
    max_length: int | None = None
    pattern: str | None = None
    pattern_description: str | None = None
    secret: bool = False
    advanced: bool = False
    read_only: bool = False
    multiline: bool = False
    allow_empty: bool = True
    existing_only: bool = False
    file_filter: str | None = None
    directory_must_exist: bool = False
    visible_if: dict[str, Any] | None = None
    enabled_if: dict[str, Any] | None = None
    display_group: str | None = None
    display_order: int = 100
    tooltip: str | None = None
    persist_value: bool = True
    persist_in_presets: bool = True
    mask_in_logs: bool = False
    browse_dialog_title: str | None = None
    empty_value: Any = None
    example: str | None = None
    width_hint: int | None = None
    store_secret: bool = False
    validators: list[str] = Field(default_factory=list)
    normalizer: str | None = None
    depends_on: list[DependencyRule] = Field(default_factory=list)
    ui_section: str | None = None
    ui_tab: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if not value or not value.replace("_", "").isalnum() or value[0].isdigit():
            raise ValueError("name must be a valid snake_case-like identifier")
        return value

    @field_validator("choices", mode="before")
    @classmethod
    def normalize_choices(cls, value: Any) -> list[ChoiceOption]:
        if value is None:
            return []
        normalized: list[ChoiceOption] = []
        for item in value:
            if isinstance(item, ChoiceOption):
                normalized.append(item)
            elif isinstance(item, str):
                normalized.append(ChoiceOption(value=item, label=item))
            elif isinstance(item, (tuple, list)) and len(item) == 2:
                normalized.append(ChoiceOption(value=str(item[0]), label=str(item[1])))
            elif isinstance(item, dict):
                normalized.append(ChoiceOption.model_validate(item))
            else:
                raise ValueError(f"Unsupported choice format: {item!r}")
        return normalized

    @model_validator(mode="after")
    def validate_ranges(self) -> "ScriptInput":
        if self.min_value is not None and self.max_value is not None and self.min_value > self.max_value:
            raise ValueError("min_value must be <= max_value")
        if self.min_length is not None and self.max_length is not None and self.min_length > self.max_length:
            raise ValueError("min_length must be <= max_length")
        if self.input_type == InputType.PASSWORD:
            self.secret = True
            self.mask_in_logs = True
        if self.input_type in (InputType.CHOICE, InputType.MULTI_CHOICE) and not self.choices:
            raise ValueError("choice and multi_choice fields must provide choices")
        if self.existing_only and self.input_type == InputType.FILE:
            self.input_type = InputType.EXISTING_FILE
        if self.existing_only and self.input_type == InputType.DIRECTORY:
            self.input_type = InputType.EXISTING_DIRECTORY
        return self


class ScriptContract(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    description: str
    version: str
    author: str | None = None
    category: str | None = None
    subcategory: str | None = None
    tags: list[str] = Field(default_factory=list)
    entry_module: str
    entry_function: str
    short_help: str | None = None
    long_help: str | None = None
    inputs: list[ScriptInput] = Field(default_factory=list)
    dangerous: bool = False
    requires_confirmation: bool = False
    confirm_text: str | None = None
    supports_cancel: bool = True
    timeout_seconds: int | None = None
    save_last_values: bool = True
    save_named_presets: bool = True
    show_in_menu: bool = True
    menu_order: int = 100
    enabled: bool = True
    icon_name: str | None = None
    success_message: str | None = None
    failure_message: str | None = None
    execution_options: ExecutionOptions = Field(default_factory=ExecutionOptions)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str) -> str:
        if not value or not value.replace("_", "").isalnum() or value[0].isdigit():
            raise ValueError("id must be a valid snake_case-like identifier")
        return value

    @model_validator(mode="after")
    def validate_contract(self) -> "ScriptContract":
        if self.dangerous and not self.requires_confirmation:
            self.requires_confirmation = True
        if self.requires_confirmation and not self.confirm_text:
            self.confirm_text = f"Please confirm execution of '{self.name}'."
        if self.timeout_seconds is not None and self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        seen_names = set()
        for item in self.inputs:
            if item.name in seen_names:
                raise ValueError(f"Duplicate input name: {item.name}")
            seen_names.add(item.name)
        return self


class PluginDiagnostics(BaseModel):
    plugin_id: str | None = None
    plugin_path: str | None = None
    severity: DiagnosticSeverity = DiagnosticSeverity.ERROR
    message: str
    exception_type: str | None = None
    traceback: str | None = None


class ValidationIssue(BaseModel):
    field: str
    message: str


class ValidationResult(BaseModel):
    payload: dict[str, Any] = Field(default_factory=dict)
    errors: list[ValidationIssue] = Field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors
