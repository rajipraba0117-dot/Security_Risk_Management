from dataclasses import dataclass
from io import BytesIO
from zipfile import BadZipFile

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

MAX_IMPORT_ROWS = 10
MAX_DESCRIPTION_LENGTH = 5000
MAX_PROJECT_NAME_LENGTH = 180
REQUIRED_HEADERS = ("serial_number", "project", "description")


class ExcelImportError(ValueError):
    """Raised when an uploaded workbook does not match the import template."""


@dataclass(frozen=True, slots=True)
class ExcelRiskRow:
    row_number: int
    serial_number: str
    project_name: str
    description: str


def _normalize_header(value: object) -> str:
    return "_".join(str(value or "").strip().casefold().replace("-", " ").split())


def _cell_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def parse_risk_workbook(content: bytes) -> list[ExcelRiskRow]:
    if not content:
        raise ExcelImportError("The uploaded workbook is empty.")

    try:
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=True)
    except (BadZipFile, OSError, ValueError) as exc:
        raise ExcelImportError("Upload a valid .xlsx workbook.") from exc

    try:
        sheet = workbook.active
        if sheet.max_row is not None and sheet.max_row > MAX_IMPORT_ROWS + 100:
            raise ExcelImportError(f"Workbook contains too many rows; upload at most {MAX_IMPORT_ROWS} data rows.")
        if sheet.max_column is not None and sheet.max_column > 50:
            raise ExcelImportError("Workbook contains too many columns. Use the provided template.")
        rows = sheet.iter_rows(values_only=True)
        header_row = next(rows, None)
        if header_row is None:
            raise ExcelImportError("The workbook has no header row.")

        header_indexes: dict[str, int] = {}
        for index, value in enumerate(header_row):
            header = _normalize_header(value)
            if header in REQUIRED_HEADERS:
                if header in header_indexes:
                    raise ExcelImportError(f"The '{header}' column appears more than once.")
                header_indexes[header] = index

        missing = [header for header in REQUIRED_HEADERS if header not in header_indexes]
        if missing:
            raise ExcelImportError(
                "Missing required columns: " + ", ".join(missing) + ". Download the template for the expected format."
            )

        imported: list[ExcelRiskRow] = []
        seen_serials: set[str] = set()
        for row_number, values in enumerate(rows, start=2):
            serial = _cell_text(values[header_indexes["serial_number"]] if header_indexes["serial_number"] < len(values) else None)
            project = _cell_text(values[header_indexes["project"]] if header_indexes["project"] < len(values) else None)
            description = _cell_text(values[header_indexes["description"]] if header_indexes["description"] < len(values) else None)
            if not serial and not project and not description:
                continue
            if not serial or not project or not description:
                raise ExcelImportError(
                    f"Row {row_number} must have a serial number, project name, and description."
                )
            if len(serial) > 40:
                raise ExcelImportError(f"Serial number on row {row_number} exceeds 40 characters.")
            if len(project) > MAX_PROJECT_NAME_LENGTH:
                raise ExcelImportError(
                    f"Project name on row {row_number} exceeds {MAX_PROJECT_NAME_LENGTH} characters."
                )
            if len(description) > MAX_DESCRIPTION_LENGTH:
                raise ExcelImportError(
                    f"Description on row {row_number} exceeds {MAX_DESCRIPTION_LENGTH} characters."
                )
            serial_key = serial.casefold()
            if serial_key in seen_serials:
                raise ExcelImportError(f"Duplicate serial number '{serial}' on row {row_number}.")
            seen_serials.add(serial_key)
            imported.append(
                ExcelRiskRow(
                    row_number=row_number,
                    serial_number=serial,
                    project_name=project,
                    description=description,
                )
            )
            if len(imported) > MAX_IMPORT_ROWS:
                raise ExcelImportError(f"Upload no more than {MAX_IMPORT_ROWS} data rows at a time.")

        if not imported:
            raise ExcelImportError("The workbook contains no risk rows to analyze.")
        return imported
    finally:
        workbook.close()


def build_risk_template() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Security Risks"
    sheet.append(["serial_number", "project", "description"])
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = "A1:C1"
    widths = {"A": 20, "B": 32, "C": 100}
    for column, width in widths.items():
        sheet.column_dimensions[column].width = width
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0E7490")
        cell.alignment = Alignment(vertical="center")
    sheet.row_dimensions[1].height = 24
    guide = workbook.create_sheet("Instructions")
    guide.append(["Column", "What to enter"])
    guide.append(["serial_number", "Your unique row reference, such as RISK-001. Used to match results back to your source."])
    guide.append(["project", "Project name or label for analysis context. It can be a new project and does not need to exist in the workspace."])
    guide.append(["description", "Describe the system, observed concern, affected asset, or security-relevant context. Do not include passwords, API keys, or unnecessary personal data."])
    guide.append(["Limit", f"At most {MAX_IMPORT_ROWS} data rows per analysis; workbook maximum size is 2 MB."])
    guide.column_dimensions["A"].width = 22
    guide.column_dimensions["B"].width = 100
    for cell in guide[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0E7490")
    for row in guide.iter_rows(min_row=2, min_col=2, max_col=2):
        row[0].alignment = Alignment(wrap_text=True, vertical="top")

    output = BytesIO()
    workbook.save(output)
    workbook.close()
    return output.getvalue()
