from __future__ import annotations

from pathlib import Path

import questionary
from questionary import Style

from cafeina_tesis.cleaning.pipeline import clean_survey_data
from cafeina_tesis.config import get_input_path, get_output_dir, load_config, save_config

DEFAULT_CONFIG = Path("config/clean.yaml")

STYLE = Style(
    [
        ("qmark", "fg:#6c9eff bold"),
        ("question", "bold"),
        ("answer", "fg:#6c9eff bold"),
        ("pointer", "fg:#6c9eff bold"),
        ("highlighted", "fg:#6c9eff bold"),
        ("selected", "fg:#52c41a"),
    ]
)

FILTER_CHOICES = [
    ("require_usable_response", "Drop empty or unusable responses (content-based)"),
    ("require_chilean", "Chilean respondents only"),
    ("require_undergrad_puc", "PUC undergraduate students only"),
    ("apply_age_range", "Filter by age range"),
    ("exclude_duplicate_respondent", "Exclude duplicate responses (Qualtrics)"),
    ("exclude_ballot_stuffing", "Exclude ballot-box stuffing (Qualtrics)"),
]


def _yes_no(value: bool) -> str:
    return "yes" if value else "no"


def _status(path: Path) -> str:
    return "✓" if path.exists() else "✗ not found"


def _ensure_config_path(config_path: Path) -> None:
    if not config_path.exists():
        questionary.print(
            f"\nConfig file not found: {config_path}\n"
            "Create config/clean.yaml before continuing.\n",
            style="bold fg:#ff6b6b",
        )
        raise SystemExit(1)


def _show_summary(config: dict, config_path: Path) -> None:
    filters = config.get("filters", {})
    input_path = Path(config.get("input", {}).get("path", ""))
    output_dir = get_output_dir(config)

    questionary.print("\n" + "─" * 52, style="fg:#888888")
    questionary.print("  Cafeína Tesis — Data Cleaning", style="bold")
    questionary.print(f"  Config: {config_path}", style="fg:#888888")
    questionary.print("─" * 52, style="fg:#888888")

    questionary.print(f"\n  Input file:   {input_path}  {_status(input_path)}")
    questionary.print(f"  Output folder: {output_dir}")

    questionary.print("\n  Inclusion filters:")
    for key, label in FILTER_CHOICES:
        active = _yes_no(bool(filters.get(key, False)))
        questionary.print(f"    • {label}: {active}")

    if filters.get("apply_age_range"):
        age_min = filters.get("age_min", 18)
        age_max = filters.get("age_max", 25)
        questionary.print(f"    • Age range: {age_min}–{age_max} years")

    questionary.print("")


def _find_csv_files() -> list[Path]:
    files = list(Path(".").glob("*.csv"))
    data_dir = Path("data")
    if data_dir.is_dir():
        files.extend(data_dir.glob("*.csv"))
    return sorted(set(files))


def _pick_csv_file(current: Path) -> str | None:
    csv_files = _find_csv_files()
    choices: list[str | questionary.Choice] = []

    for csv_file in csv_files:
        marker = " (current)" if csv_file == current else ""
        choices.append(questionary.Choice(title=f"{csv_file}{marker}", value=str(csv_file)))

    choices.append(questionary.Choice(title="Enter a custom path…", value="__custom__"))
    choices.append(questionary.Choice(title="← Back", value="__back__"))

    selected = questionary.select(
        "Select the Qualtrics CSV file:",
        choices=choices,
        style=STYLE,
    ).ask()

    if selected is None or selected == "__back__":
        return None
    if selected == "__custom__":
        custom = questionary.path(
            "Path to CSV file:",
            default=str(current),
            style=STYLE,
        ).ask()
        return custom
    return selected


def _edit_input(config: dict, config_path: Path) -> None:
    current = Path(config.get("input", {}).get("path", "data.csv"))
    selected = _pick_csv_file(current)
    if not selected:
        return

    path = Path(selected)
    if not path.exists():
        proceed = questionary.confirm(
            f"File not found: {path}. Save anyway?",
            default=False,
            style=STYLE,
        ).ask()
        if not proceed:
            return

    config.setdefault("input", {})["path"] = str(path)
    save_config(config_path, config)
    questionary.print(f"\n  ✓ Input file updated: {path}\n", style="fg:#52c41a")


def _edit_output(config: dict, config_path: Path) -> None:
    current = str(get_output_dir(config))
    new_dir = questionary.path(
        "Output folder for cleaned files:",
        default=current,
        only_directories=True,
        style=STYLE,
    ).ask()

    if new_dir is None:
        return

    config.setdefault("output", {})["dir"] = new_dir
    save_config(config_path, config)
    questionary.print(f"\n  ✓ Output folder updated: {new_dir}\n", style="fg:#52c41a")


def _edit_age_range(config: dict, config_path: Path) -> None:
    filters = config.setdefault("filters", {})
    age_min = questionary.text(
        "Minimum age (years):",
        default=str(filters.get("age_min", 18)),
        validate=lambda text: text.isdigit() and 0 <= int(text) <= 120 or "Enter a number between 0 and 120.",
        style=STYLE,
    ).ask()
    if age_min is None:
        return

    age_max = questionary.text(
        "Maximum age (years):",
        default=str(filters.get("age_max", 25)),
        validate=lambda text: text.isdigit() and int(text) >= int(age_min) or f"Must be ≥ {age_min}.",
        style=STYLE,
    ).ask()
    if age_max is None:
        return

    filters["age_min"] = int(age_min)
    filters["age_max"] = int(age_max)
    save_config(config_path, config)
    questionary.print(f"\n  ✓ Age range updated: {age_min}–{age_max} years\n", style="fg:#52c41a")


def _edit_filters(config: dict, config_path: Path) -> None:
    filters = config.setdefault("filters", {})

    while True:
        choices: list[str | questionary.Choice] = []
        for key, label in FILTER_CHOICES:
            state = "on" if filters.get(key, False) else "off"
            choices.append(questionary.Choice(title=f"{label} — {state}", value=key))

        choices.append(questionary.Choice(title="← Back to main menu", value="__back__"))

        selected = questionary.select(
            "Select a filter to turn on or off:",
            choices=choices,
            style=STYLE,
        ).ask()

        if selected is None or selected == "__back__":
            return

        filters[selected] = not bool(filters.get(selected, False))
        save_config(config_path, config)

        state = "enabled" if filters[selected] else "disabled"
        questionary.print(f"\n  ✓ Filter {state}.\n", style="fg:#52c41a")

        if selected == "apply_age_range" and filters[selected]:
            _edit_age_range(config, config_path)


def _run_cleaning(config: dict) -> None:
    input_path = get_input_path(config)
    output_dir = get_output_dir(config)

    if not input_path.exists():
        questionary.print(
            f"\n  ✗ Input file not found: {input_path}\n"
            "  Update it from the «Change input file» menu.\n",
            style="bold fg:#ff6b6b",
        )
        return

    confirmed = questionary.confirm(
        f"Run cleaning?\n  Input:  {input_path}\n  Output: {output_dir}",
        default=True,
        style=STYLE,
    ).ask()
    if not confirmed:
        return

    questionary.print("\n  Processing…\n", style="fg:#888888")
    report = clean_survey_data(input_path, output_dir, config)

    questionary.print("─" * 52, style="fg:#888888")
    questionary.print("  Results", style="bold")
    questionary.print("─" * 52, style="fg:#888888")
    questionary.print(f"  Raw responses:  {report.raw_responses}")
    questionary.print(f"  Kept:           {report.kept_responses}")
    questionary.print(f"  Excluded:       {report.excluded_responses}")

    if report.exclusion_counts:
        questionary.print("\n  Exclusions by rule:")
        for name, count in report.exclusion_counts.items():
            if count:
                questionary.print(f"    • {name}: {count}")

    questionary.print(f"\n  Files saved to: {report.output_dir}\n", style="fg:#52c41a")


def run_interactive(config_path: Path = DEFAULT_CONFIG) -> None:
    _ensure_config_path(config_path)

    while True:
        config = load_config(config_path)
        _show_summary(config, config_path)

        choice = questionary.select(
            "What would you like to do?",
            choices=[
                questionary.Choice(title="Run cleaning", value="run"),
                questionary.Choice(title="Change input file", value="input"),
                questionary.Choice(title="Change output folder", value="output"),
                questionary.Choice(title="Edit inclusion filters", value="filters"),
                questionary.Choice(title="Quit", value="quit"),
            ],
            style=STYLE,
        ).ask()

        if choice is None or choice == "quit":
            questionary.print("Goodbye.\n")
            return
        if choice == "run":
            _run_cleaning(config)
        elif choice == "input":
            _edit_input(config, config_path)
        elif choice == "output":
            _edit_output(config, config_path)
        elif choice == "filters":
            _edit_filters(config, config_path)
