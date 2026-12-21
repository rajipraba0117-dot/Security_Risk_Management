from io import BytesIO

import pytest
from openpyxl import Workbook, load_workbook

from app.services.excel_risk_import import ExcelImportError, build_risk_template, parse_risk_workbook


def workbook_bytes(rows: list[list[object]]) -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    for row in rows:
        sheet.append(row)
    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()


def test_template_has_headers_and_clear_instructions() -> None:
    template = build_risk_template()
    workbook = load_workbook(BytesIO(template), read_only=True, data_only=True)
    sheet = workbook["Security Risks"]
    assert tuple(cell.value for cell in next(sheet.iter_rows(max_row=1))) == (
        "serial_number",
        "project",
        "description",
    )
    assert sheet.max_row == 1
    assert "Instructions" in workbook.sheetnames
    workbook.close()

    with pytest.raises(ExcelImportError, match="no risk rows"):
        parse_risk_workbook(template)


def test_parser_accepts_normalized_header_names_and_serial_numbers() -> None:
    content = workbook_bytes(
        [
            [" Serial Number ", "Project", "Description"],
            [123, "Portal", "Authentication flow may expose account data."],
        ]
    )

    parsed = parse_risk_workbook(content)

    assert parsed[0].serial_number == "123"
    assert parsed[0].project_name == "Portal"


def test_parser_rejects_missing_required_columns() -> None:
    content = workbook_bytes([["serial_number", "description"], ["R1", "Context"]])

    with pytest.raises(ExcelImportError, match="Missing required columns"):
        parse_risk_workbook(content)


def test_parser_rejects_duplicate_serial_numbers() -> None:
    content = workbook_bytes(
        [
            ["serial_number", "project", "description"],
            ["R1", "Portal", "First security context"],
            ["r1", "Portal", "Second security context"],
        ]
    )

    with pytest.raises(ExcelImportError, match="Duplicate serial number"):
        parse_risk_workbook(content)


def test_parser_rejects_incomplete_row() -> None:
    content = workbook_bytes(
        [["serial_number", "project", "description"], ["R1", "Portal", None]]
    )

    with pytest.raises(ExcelImportError, match="must have"):
        parse_risk_workbook(content)


def test_parser_rejects_non_workbook_bytes() -> None:
    with pytest.raises(ExcelImportError, match="valid .xlsx"):
        parse_risk_workbook(b"not an xlsx")
