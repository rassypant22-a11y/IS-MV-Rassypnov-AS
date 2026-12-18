"""CSV/XLSX serialization for summary reports; no Django dependency."""
from __future__ import annotations

import csv
import io
import json
from collections.abc import Mapping, Sequence
from typing import Any


_ROW_KEYS = ("rows", "results", "items", "data", "documents", "records")


def _cell(value: Any) -> str | int | float | bool | None:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return json.dumps(value, ensure_ascii=False, default=str)


def report_to_rows(report: Any) -> list[dict[str, Any]]:
    """Convert build_summary_report output into a rectangular table.

    A list of dictionaries under a conventional collection key becomes the
    table. For scalar/aggregate summaries a two-column key/value table is used.
    """
    if isinstance(report, list) and all(isinstance(item, Mapping) for item in report):
        return [dict(item) for item in report]

    if isinstance(report, Mapping):
        for key in _ROW_KEYS:
            candidate = report.get(key)
            if isinstance(candidate, list) and candidate and all(
                isinstance(item, Mapping) for item in candidate
            ):
                return [dict(item) for item in candidate]

        rows: list[dict[str, Any]] = []
        for key, value in report.items():
            if isinstance(value, Mapping):
                for nested_key, nested_value in value.items():
                    rows.append({"Показатель": f"{key}.{nested_key}", "Значение": _cell(nested_value)})
            elif isinstance(value, list):
                if value and all(isinstance(item, Mapping) for item in value):
                    for index, item in enumerate(value, start=1):
                        for nested_key, nested_value in item.items():
                            rows.append({
                                "Показатель": f"{key}[{index}].{nested_key}",
                                "Значение": _cell(nested_value),
                            })
                else:
                    rows.append({"Показатель": key, "Значение": _cell(value)})
            else:
                rows.append({"Показатель": key, "Значение": _cell(value)})
        return rows

    if isinstance(report, Sequence) and not isinstance(report, (str, bytes, bytearray)):
        return [{"Значение": _cell(value)} for value in report]
    return [{"Значение": _cell(report)}]


def _columns(rows: list[dict[str, Any]]) -> list[str]:
    columns: list[str] = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(str(key))
    return columns or ["Показатель", "Значение"]


def csv_bytes(report: Any) -> bytes:
    rows = report_to_rows(report)
    columns = _columns(rows)
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore", delimiter=";")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: _cell(row.get(key)) for key in columns})
    # UTF-8 BOM helps Excel detect Cyrillic headers/content correctly.
    return ("\ufeff" + stream.getvalue()).encode("utf-8")


def xlsx_bytes(report: Any) -> bytes:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise RuntimeError("Для экспорта XLSX установите пакет openpyxl>=3.1") from exc

    rows = report_to_rows(report)
    columns = _columns(rows)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Отчет"
    sheet.append(columns)
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
    for row in rows:
        sheet.append([_cell(row.get(column)) for column in columns])
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    for column_cells in sheet.columns:
        letter = column_cells[0].column_letter
        max_length = max(len(str(cell.value or "")) for cell in column_cells)
        sheet.column_dimensions[letter].width = min(max(max_length + 2, 12), 48)

    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()
