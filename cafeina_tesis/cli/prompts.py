from __future__ import annotations

from pathlib import Path

import questionary
from questionary import Style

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


def yes_no(value: bool) -> str:
    return "yes" if value else "no"


def status(path: Path) -> str:
    return "✓" if path.exists() else "✗ not found"


def ensure_config_path(config_path: Path, hint: str = "") -> None:
    if not config_path.exists():
        message = f"\nConfig file not found: {config_path}\n"
        if hint:
            message += f"{hint}\n"
        questionary.print(message, style="bold fg:#ff6b6b")
        raise SystemExit(1)


def print_header(title: str, config_path: Path) -> None:
    questionary.print("\n" + "─" * 52, style="fg:#888888")
    questionary.print(f"  {title}", style="bold")
    questionary.print(f"  Config: {config_path}", style="fg:#888888")
    questionary.print("─" * 52, style="fg:#888888")


def find_csv_files() -> list[Path]:
    files = list(Path(".").glob("*.csv"))
    data_dir = Path("data")
    if data_dir.is_dir():
        files.extend(data_dir.glob("*.csv"))
    return sorted(set(files))


def pick_csv_file(current: Path, prompt: str = "Select the Qualtrics CSV file:") -> str | None:
    csv_files = find_csv_files()
    choices: list[str | questionary.Choice] = []

    for csv_file in csv_files:
        marker = " (current)" if csv_file == current else ""
        choices.append(questionary.Choice(title=f"{csv_file}{marker}", value=str(csv_file)))

    choices.append(questionary.Choice(title="Enter a custom path…", value="__custom__"))
    choices.append(questionary.Choice(title="← Back", value="__back__"))

    selected = questionary.select(prompt, choices=choices, style=STYLE).ask()

    if selected is None or selected == "__back__":
        return None
    if selected == "__custom__":
        return questionary.path("Path to CSV file:", default=str(current), style=STYLE).ask()
    return selected


def pick_directory(prompt: str, current: str) -> str | None:
    return questionary.path(prompt, default=current, only_directories=True, style=STYLE).ask()
