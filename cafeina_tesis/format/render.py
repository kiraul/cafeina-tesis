from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.table import Table

from cafeina_tesis.format.layout import TableLayout, build_layout
from cafeina_tesis.format.registry import TableMeta
from cafeina_tesis.format.styles import TableStyle, figure_size


def _configure_font(style: TableStyle) -> None:
    available = {font.name for font in font_manager.fontManager.ttflist}
    family = style.font_family if style.font_family in available else "DejaVu Sans"
    plt.rcParams["font.family"] = family


def render_table_png(
    df: pd.DataFrame,
    meta: TableMeta,
    style: TableStyle,
    output_path: Path,
    table_number: int | None = None,
    chi2_row: dict[str, Any] | None = None,
) -> None:
    _configure_font(style)
    layout = build_layout(df, meta, chi2_row=chi2_row)

    caption = meta.caption
    if style.number_tables and table_number is not None:
        caption = f"Tabla {table_number}. {caption}"

    n_rows = len(layout.rows)
    n_cols = len(layout.headers)
    fig_w, fig_h = figure_size(n_rows, n_cols, style.font_size, has_group_header=bool(layout.group_header))

    fig, ax = plt.subplots(figsize=(fig_w, fig_h), facecolor=style.background)
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)

    top = 0.92 if style.caption_above else 0.98
    if style.caption_above:
        ax.text(
            0.5,
            0.98,
            caption,
            ha="center",
            va="top",
            fontsize=style.caption_font_size,
            fontweight="bold",
            color=style.text_color,
        )
        top = 0.88

    footnote_lines = layout.footnote_lines or ([meta.footnote] if meta.footnote else [])
    footnote_height = 0.04 + 0.03 * len(footnote_lines)
    bottom = footnote_height + 0.02

    table_height = top - bottom - (0.05 if layout.group_header else 0.0)
    table_bbox = [0, bottom, 1, table_height]

    mpl_table = ax.table(
        cellText=layout.rows,
        colLabels=layout.headers,
        loc="upper center",
        cellLoc="left",
        bbox=table_bbox,
    )
    mpl_table.auto_set_font_size(False)
    mpl_table.set_fontsize(style.font_size)
    _style_booktabs_table(mpl_table, layout, style, n_rows, n_cols)
    _draw_booktabs_rules(ax, table_bbox, n_rows, style)

    if layout.group_header and layout.group_column_count > 0:
        _draw_group_header(ax, layout, style, table_bbox)

    for line_idx, line in enumerate(reversed(footnote_lines)):
        ax.text(
            0.0,
            0.01 + line_idx * 0.03,
            line,
            ha="left",
            va="bottom",
            fontsize=max(style.font_size - 1, 7),
            color=style.text_color,
        )

    if not style.caption_above:
        ax.text(
            0.5,
            0.02,
            caption,
            ha="center",
            va="bottom",
            fontsize=style.caption_font_size,
            fontweight="bold",
            color=style.text_color,
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(
        output_path,
        dpi=style.dpi,
        facecolor=style.background,
        edgecolor="none",
        bbox_inches="tight",
        pad_inches=0.25,
    )
    plt.close(fig)


def _style_booktabs_table(
    mpl_table: Table,
    layout: TableLayout,
    style: TableStyle,
    n_data_rows: int,
    n_cols: int,
) -> None:
    numeric_cols = {idx for idx in range(n_cols) if idx not in layout.text_columns}

    for col_idx in range(n_cols):
        cell = mpl_table[(0, col_idx)]
        cell.set_facecolor(style.header_fill)
        cell.set_text_props(color=style.header_text, fontweight="bold", ha="center", va="center")
        cell.set_edgecolor("none")
        cell.set_linewidth(0)

    for row_idx in range(1, n_data_rows + 1):
        bold = (row_idx - 1) in layout.total_rows
        for col_idx in range(n_cols):
            cell = mpl_table[(row_idx, col_idx)]
            cell.set_facecolor(style.background)
            cell.set_edgecolor("none")
            cell.set_linewidth(0)
            ha = "center" if col_idx in numeric_cols else "left"
            weight = "bold" if bold else "normal"
            cell.set_text_props(color=style.text_color, fontweight=weight, ha=ha, va="center")

    mpl_table.scale(1.0, 1.45)


def _draw_booktabs_rules(
    ax: plt.Axes,
    table_bbox: list[float],
    n_data_rows: int,
    style: TableStyle,
) -> None:
    x0, y0, width, height = table_bbox
    x_left = x0
    x_right = x0 + width
    total_units = 1.45 + n_data_rows
    header_frac = 1.45 / total_units
    y_top = y0 + height
    y_header_bottom = y0 + height * (1 - header_frac)
    y_bottom = y0

    for y in (y_top, y_header_bottom, y_bottom):
        ax.add_line(
            Line2D(
                [x_left, x_right],
                [y, y],
                transform=ax.transAxes,
                color=style.rule_color,
                linewidth=style.rule_width,
                solid_capstyle="butt",
            )
        )


def _draw_group_header(
    ax: plt.Axes,
    layout: TableLayout,
    style: TableStyle,
    table_bbox: list[float],
) -> None:
    x0, y0, _width, height = table_bbox
    total_units = 1.45 + len(layout.rows)
    header_frac = 1.45 / total_units
    y_top = y0 + height
    y_group_line = y_top + height * 0.02
    y_group_text = y_group_line + height * 0.04

    start_col = layout.group_column_start
    end_col = start_col + layout.group_column_count - 1
    n_cols = len(layout.headers)
    col_width = _width / n_cols
    span_left = x0 + start_col * col_width
    span_right = x0 + (end_col + 1) * col_width
    span_center = (span_left + span_right) / 2

    ax.add_line(
        Line2D(
            [span_left, span_right],
            [y_group_line, y_group_line],
            transform=ax.transAxes,
            color=style.rule_color,
            linewidth=style.rule_width * 0.85,
            solid_capstyle="butt",
        )
    )
    ax.text(
        span_center,
        y_group_text,
        layout.group_header or "",
        ha="center",
        va="bottom",
        fontsize=style.font_size,
        fontweight="bold",
        color=style.text_color,
        transform=ax.transAxes,
    )
