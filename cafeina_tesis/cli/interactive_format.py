from __future__ import annotations

from pathlib import Path

import questionary

from cafeina_tesis.cli.prompts import (
    STYLE,
    ensure_config_path,
    pick_directory,
    print_header,
    status,
    yes_no,
)
from cafeina_tesis.config import load_config, save_config
from cafeina_tesis.describe.table_sections import group_table_keys
from cafeina_tesis.format.pipeline import (
    get_describe_dir,
    get_format_output_dir,
    get_tables_dir,
    list_available_tables,
    resolve_selected_tables,
    run_table_export,
)

DEFAULT_CONFIG = Path("config/format_tables.yaml")

SECTION_LABELS_ES = {
    "Sample and demographics": "Muestra y demografía",
    "Intake group comparisons (≤400 vs >400 mg/day)": "Comparaciones por grupo de ingesta",
    "Consumption": "Consumo",
    "Knowledge": "Conocimientos",
    "Health": "Salud",
    "Stratified summaries": "Resúmenes estratificados",
    "Exploratory (Tier 2)": "Exploratorio (Nivel 2)",
    "Other": "Otros",
}


def _selection_summary(config: dict) -> str:
    selection = config.get("selection", {})
    mode = selection.get("mode", "all")
    if mode == "all":
        return "all tables"
    if mode == "sections":
        sections = selection.get("sections", [])
        return f"sections: {', '.join(sections) if sections else '(none — will export all)'}"
    if mode == "tables":
        tables = selection.get("tables", [])
        return f"{len(tables)} individual table(s)"
    return mode


def _show_summary(config: dict, config_path: Path) -> None:
    describe_dir = get_describe_dir(config)
    tables_dir = get_tables_dir(config)
    output_dir = get_format_output_dir(config)
    summary_path = describe_dir / config.get("input", {}).get("summary_file", "summary.json")
    available = list_available_tables(tables_dir)
    selected_count = len(resolve_selected_tables(config, tables_dir))

    print_header("Cafeína Tesis — Table Formatting", config_path)

    questionary.print(f"\n  Describe folder: {describe_dir}  {status(describe_dir)}")
    questionary.print(f"  Tables folder:   {tables_dir}  {status(tables_dir)}")
    questionary.print(f"  Summary file:    {summary_path}  {status(summary_path)}")
    questionary.print(f"  Output folder:   {output_dir}")
    questionary.print(f"  Available CSVs:  {len(available)}")
    questionary.print(f"  Selected:        {selected_count} ({_selection_summary(config)})")

    style = config.get("style", {})
    output = config.get("output", {})
    questionary.print(f"\n  Style: DPI {output.get('dpi', 300)}, font {style.get('font_size', 9)} pt")
    questionary.print(f"  Number tables:   {yes_no(bool(style.get('number_tables', True)))}")
    questionary.print("")


def _edit_describe_dir(config: dict, config_path: Path) -> None:
    current = str(get_describe_dir(config))
    new_dir = pick_directory("Describe output folder (contains tables/ and summary.json):", current)
    if new_dir is None:
        return
    config.setdefault("input", {})["describe_dir"] = new_dir
    save_config(config_path, config)
    questionary.print(f"\n  ✓ Describe folder updated: {new_dir}\n", style="fg:#52c41a")


def _edit_output_dir(config: dict, config_path: Path) -> None:
    current = str(get_format_output_dir(config))
    new_dir = pick_directory("Output folder for PNG tables:", current)
    if new_dir is None:
        return
    config.setdefault("output", {})["dir"] = new_dir
    save_config(config_path, config)
    questionary.print(f"\n  ✓ Output folder updated: {new_dir}\n", style="fg:#52c41a")


def _edit_selection(config: dict, config_path: Path) -> None:
    tables_dir = get_tables_dir(config)
    available = list_available_tables(tables_dir)
    if not available:
        questionary.print(
            f"\n  ✗ No tables found in {tables_dir}\n"
            "  Run describe-data first.\n",
            style="bold fg:#ff6b6b",
        )
        return

    mode = questionary.select(
        "Which tables should be exported?",
        choices=[
            questionary.Choice(title="All tables", value="all"),
            questionary.Choice(title="By report section", value="sections"),
            questionary.Choice(title="Pick individual tables", value="tables"),
            questionary.Choice(title="← Back", value="__back__"),
        ],
        style=STYLE,
    ).ask()

    if mode is None or mode == "__back__":
        return

    selection = config.setdefault("selection", {})
    selection["mode"] = mode

    if mode == "all":
        selection["sections"] = []
        selection["tables"] = []
    elif mode == "sections":
        grouped = dict(group_table_keys(available))
        section_names = list(grouped.keys())
        choices = [
            questionary.Choice(
                title=f"{SECTION_LABELS_ES.get(name, name)} ({len(grouped[name])} tables)",
                value=name,
            )
            for name in section_names
        ]
        chosen = questionary.checkbox("Select sections:", choices=choices, style=STYLE).ask()
        if chosen is None:
            return
        selection["sections"] = chosen
        selection["tables"] = []
    elif mode == "tables":
        grouped = group_table_keys(available)
        choices = [
            questionary.Choice(title=f"{key} — {SECTION_LABELS_ES.get(section, section)}", value=key)
            for section, keys in grouped
            for key in keys
        ]
        chosen = questionary.checkbox("Select tables:", choices=choices, style=STYLE).ask()
        if chosen is None:
            return
        selection["tables"] = chosen
        selection["sections"] = []

    save_config(config_path, config)
    count = len(resolve_selected_tables(config, tables_dir))
    questionary.print(f"\n  ✓ Selection updated: {count} table(s)\n", style="fg:#52c41a")


def _edit_style(config: dict, config_path: Path) -> None:
    style = config.setdefault("style", {})
    output = config.setdefault("output", {})

    dpi = questionary.text(
        "Export DPI (recommended 300 for print):",
        default=str(output.get("dpi", 300)),
        validate=lambda text: text.isdigit() and int(text) >= 72 or "Enter an integer ≥ 72.",
        style=STYLE,
    ).ask()
    if dpi is None:
        return

    font_size = questionary.text(
        "Base font size (pt):",
        default=str(style.get("font_size", 9)),
        validate=lambda text: text.replace(".", "", 1).isdigit() and float(text) >= 6 or "Enter a number ≥ 6.",
        style=STYLE,
    ).ask()
    if font_size is None:
        return

    number_tables = questionary.confirm(
        "Add sequential table numbers to captions (Tabla 1, Tabla 2, …)?",
        default=bool(style.get("number_tables", True)),
        style=STYLE,
    ).ask()
    if number_tables is None:
        return

    output["dpi"] = int(dpi)
    style["font_size"] = float(font_size)
    style["number_tables"] = number_tables
    save_config(config_path, config)
    questionary.print("\n  ✓ Style settings updated.\n", style="fg:#52c41a")


def _run_export(config: dict) -> None:
    tables_dir = get_tables_dir(config)
    output_dir = get_format_output_dir(config)
    describe_dir = get_describe_dir(config)
    summary_path = describe_dir / config.get("input", {}).get("summary_file", "summary.json")

    if not tables_dir.is_dir() or not list_available_tables(tables_dir):
        questionary.print(
            f"\n  ✗ No tables found in {tables_dir}\n"
            "  Run describe-data first, then try again.\n",
            style="bold fg:#ff6b6b",
        )
        return

    selected = resolve_selected_tables(config, tables_dir)
    if not selected:
        questionary.print("\n  ✗ No tables selected for export.\n", style="bold fg:#ff6b6b")
        return

    if not summary_path.exists():
        questionary.print(
            f"\n  ⚠ Summary file not found: {summary_path}\n"
            "  Footnotes will omit analytic N.\n",
            style="fg:#888888",
        )

    confirmed = questionary.confirm(
        f"Export {len(selected)} table(s) to PNG?\n"
        f"  Input:  {tables_dir}\n"
        f"  Output: {output_dir}",
        default=True,
        style=STYLE,
    ).ask()
    if not confirmed:
        return

    questionary.print("\n  Rendering…\n", style="fg:#888888")
    report = run_table_export(config)

    questionary.print("─" * 52, style="fg:#888888")
    questionary.print("  Results", style="bold")
    questionary.print("─" * 52, style="fg:#888888")
    questionary.print(f"  Exported: {report.count} PNG file(s)")
    if report.errors:
        questionary.print(f"  Errors:   {len(report.errors)}")
        for error in report.errors[:5]:
            questionary.print(f"    • {error}")
        if len(report.errors) > 5:
            questionary.print(f"    … and {len(report.errors) - 5} more")
    questionary.print(f"\n  Files saved to: {report.output_dir}\n", style="fg:#52c41a")


def run_interactive_format(config_path: Path = DEFAULT_CONFIG) -> None:
    ensure_config_path(config_path, "Create config/format_tables.yaml before continuing.")

    while True:
        config = load_config(config_path)
        _show_summary(config, config_path)

        choice = questionary.select(
            "What would you like to do?",
            choices=[
                questionary.Choice(title="Run table export", value="run"),
                questionary.Choice(title="Change describe folder", value="describe"),
                questionary.Choice(title="Change output folder", value="output"),
                questionary.Choice(title="Select tables", value="selection"),
                questionary.Choice(title="Style settings", value="style"),
                questionary.Choice(title="Quit", value="quit"),
            ],
            style=STYLE,
        ).ask()

        if choice is None or choice == "quit":
            questionary.print("Goodbye.\n")
            return
        if choice == "run":
            _run_export(config)
        elif choice == "describe":
            _edit_describe_dir(config, config_path)
        elif choice == "output":
            _edit_output_dir(config, config_path)
        elif choice == "selection":
            _edit_selection(config, config_path)
        elif choice == "style":
            _edit_style(config, config_path)
