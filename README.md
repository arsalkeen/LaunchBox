# LaunchBox (Pattern B Plugin Framework)

LaunchBox is a production-oriented Python desktop framework that turns internal Python script functions into discoverable, form-driven tools for non-technical staff.

It is built with:
- Python 3.12+
- PySide6 (desktop GUI)
- Pydantic v2 (plugin contract modeling and validation)
- pytest (tests)

## Why kwargs Pattern

This framework uses **kwargs Pattern** as the primary execution architecture. This means, the arguments for the underlying script are passed as kwargs.

Instead of reconstructing arbitrary CLI flags and running legacy argparse entrypoints, the GUI:
1. Discovers plugin contracts.
2. Renders a dynamic form from contract fields.
3. Validates and normalizes input.
4. Serializes the payload as JSON.
5. Launches a generic executor subprocess.
6. Streams stdout/stderr live.
7. Displays final status, exit code, and elapsed time.

The executor then imports and invokes plugin functions directly with `**payload`.

## Architecture Overview

Core layers:
1. Contract models (`app/framework/contracts.py`)
2. Contract-aware validation (`app/framework/validation.py`)
3. Discovery (`app/framework/discovery.py`)
4. Registry abstraction (`app/framework/registry.py`)
5. Plugin loading (`app/framework/plugin_loader.py`)
6. Generic executor (`app/framework/executor.py`)
7. GUI (`app/gui/*`)
8. Persistence (`app/framework/persistence.py`)
9. Logging and masking (`app/framework/logging_config.py`, `app/framework/masking.py`)
10. Packaging helpers (`app/framework/paths.py`, `app/framework/packaging.py`, `app.spec`, `build.py`)

## Project Structure

```text
app/
  main.py
  framework/
    contracts.py
    enums.py
    discovery.py
    registry.py
    validation.py
    executor.py
    plugin_loader.py
    exceptions.py
    paths.py
    persistence.py
    logging_config.py
    masking.py
    packaging.py
    generated_plugin_imports.py
  gui/
    main_window.py
    script_list_panel.py
    script_detail_panel.py
    dynamic_form.py
    field_factory.py
    process_runner.py
    dialogs.py
    widgets.py
    styles.py
  scripts/
    example_report/
      manifest.py
      script.py
    example_cleanup/
      manifest.py
      script.py
tests/
build.py
app.spec
```

## Plugin Contract

Each plugin folder under `app/scripts/<plugin_id>/` contains:
- `manifest.py` with `CONTRACT = ScriptContract(...)`
- implementation module (`script.py` by convention)
- optional `README.md`

Required contract fields include:
- `id`, `name`, `description`, `version`
- `entry_module`, `entry_function`
- `inputs` (`list[ScriptInput]`)
- safety and UX flags (`dangerous`, `requires_confirmation`, etc.)

Supported input types:
- `string`
- `multiline_string`
- `int`
- `float`
- `bool`
- `choice`
- `multi_choice`
- `file`
- `directory`
- `password`
- `date`
- `datetime`
- `json`
- `existing_file`
- `existing_directory`

## Validation Rules

Validation runs in both GUI and executor.

Implemented checks:
- required fields
- empty handling
- numeric min/max
- string min/max
- regex pattern checks
- allowed choices for choice fields
- JSON parsing for JSON fields
- existing file/dir checks
- directory existence checks when required
- conditional active fields (`visible_if`, `enabled_if`)

Executor re-validates payload and never trusts GUI validation alone.

## Discovery and Registry

Discovery scans immediate child directories under plugin root and attempts to import each `manifest.py`.

For each candidate plugin:
- valid contracts are registered
- invalid contracts are captured in diagnostics
- app startup continues even if some plugins are broken

Visible plugins are sorted by:
1. category
2. subcategory
3. menu order
4. name

## GUI UX

Main window:
- Left panel: search, category filter, plugin list
- Right panel: plugin details, dynamic form, run controls, live output, status summary

Key UX features:
- required field markers
- advanced field toggle
- execute / stop / reset
- clear/copy/save output
- dangerous confirmation dialogs
- last selected plugin persistence
- last values persistence (policy-controlled)
- named presets per plugin (policy-controlled)

## Running in Development

Install dependencies:

```bash
# macOS/Linux
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

```powershell
# Windows PowerShell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run GUI:

```bash
python -m app.main
```

Run generic executor manually:

```bash
python -m app.framework.executor \
  --script-id example_report \
  --payload '{"account_id":"ACC-1001","days":7,"verbose":true}'
```

## Persistence Model

State is stored in a local JSON file (platform config directory):
- window size
- last selected plugin
- last values per plugin (if allowed)
- presets per plugin (if allowed)

Secret handling:
- password/secret fields are excluded from persistence by default
- fields with `persist_value=False` are never stored
- fields with `persist_in_presets=False` are excluded from presets

## Dangerous Plugin Handling

For contracts with:
- `dangerous=True`: plugin is visibly marked in the list
- `requires_confirmation=True`: confirmation prompt is shown before execution
- `confirm_text`: displayed in the confirmation dialog

The example cleanup plugin is simulation-only and performs no real deletions.

## Packaging with PyInstaller

### Packaging Strategy

This project uses a **bundled built-in plugin model**:
- plugins under `app/scripts` are bundled into the executable
- runtime discovery scans bundled `app/scripts`
- plugin imports are made deterministic via generated hidden imports

New plugins added after build are **not** discovered by an existing binary. Rebuild is required.

### Hidden Imports and Build-Time Generation

`build.py` scans plugin Python modules and regenerates:
- `app/framework/generated_plugin_imports.py`

This list is consumed by `app.spec` (`hiddenimports`) to keep dynamic plugin imports PyInstaller-safe.

### Spec File

`app.spec` includes:
- GUI entrypoint (`app/main.py`)
- bundled data directories (`app/resources`, `app/scripts`)
- generated plugin hidden imports
- executor module hidden import

### Runtime Path Handling

`app/framework/paths.py` supports:
- source mode (project-relative paths)
- frozen mode (`sys.frozen`, `sys._MEIPASS`)

The GUI executor command also adapts:
- source: `python -m app.framework.executor ...`
- frozen: `<bundled-executable> --executor ...`

### Build Commands

Regenerate hidden imports only:

```bash
python build.py --skip-pyinstaller
```

Build executable:

```bash
python build.py --clean
```

Or directly:

```bash
pyinstaller app.spec --clean --noconfirm
```

Run built app (example):

```bash
# macOS
./dist/LaunchBox

# Linux
./dist/LaunchBox
```

```powershell
# Windows
.\dist\LaunchBox.exe
```

## Adding a New Plugin

1. Create `app/scripts/<new_plugin_id>/`.
2. Add `manifest.py` with `CONTRACT = ScriptContract(...)`.
3. Add implementation module with `run(**payload)`.
4. (Optional) add plugin `README.md`.
5. Test locally.
6. Regenerate packaging import map and rebuild:

```bash
python build.py --skip-pyinstaller
python build.py --clean
```

## Tests

Run all tests:

```bash
pytest -q
```

Coverage focus:
- contract parsing/rejection
- validation behavior
- discovery diagnostics
- registry filtering
- executor success/failure modes
- source/frozen path helpers
- persistence secret rules

## Packaging Notes and Constraints

- Plugins are included at build time (deterministic and safe for PyInstaller).
- Dynamic modules must be represented in hidden imports.
- PySide6 packaging can increase binary size substantially.
- Add plugin icons/resources via `app/resources` and include in spec datas.

## Future Enhancements

- External plugin trust model (signing, allow-lists)
- Cooperative cancellation token pattern for long-running plugins
- Richer dependency expressions beyond simple visibility/enabled rules
- Preset import/export and versioning UI
- Enterprise deployment strategy (code signing, update channels, policy-managed configs)
