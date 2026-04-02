from __future__ import annotations

from app.framework.contracts import ScriptContract, ScriptInput
from app.framework.enums import InputType

CONTRACT = ScriptContract(
    id="example_cleanup",
    name="Cleanup Simulation",
    description="Simulates cleanup actions for resources matching a prefix.",
    version="1.0.0",
    author="Internal Automation Team",
    category="Operations",
    subcategory="Cleanup",
    tags=["cleanup", "dangerous", "simulation"],
    entry_module="app.scripts.example_cleanup.script",
    entry_function="run",
    short_help="Simulated cleanup workflow with confirmation and warnings.",
    dangerous=True,
    requires_confirmation=True,
    confirm_text=(
        "This tool is marked as dangerous. Confirm only if you understand this is a cleanup simulation workflow."
    ),
    success_message="Cleanup simulation completed.",
    failure_message="Cleanup simulation failed.",
    inputs=[
        ScriptInput(
            name="environment",
            label="Environment",
            input_type=InputType.CHOICE,
            required=True,
            default="dev",
            choices=[("dev", "Development"), ("test", "Testing"), ("prod", "Production")],
            display_group="Required",
            display_order=10,
        ),
        ScriptInput(
            name="resource_prefix",
            label="Resource Prefix",
            input_type=InputType.STRING,
            required=True,
            min_length=2,
            placeholder="svc-orders-",
            display_group="Required",
            display_order=20,
        ),
        ScriptInput(
            name="dry_run",
            label="Dry Run",
            input_type=InputType.BOOL,
            default=True,
            display_group="Required",
            display_order=30,
            help_text="Keep enabled to avoid non-simulated flow.",
        ),
    ],
)
