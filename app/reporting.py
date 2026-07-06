from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def build_history_workbook(history_items):
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Processing history"

    worksheet.merge_cells("A1:G1")

    title_cell = worksheet["A1"]
    title_cell.value = (
        "Sheep Counter AI — Processing History"
    )
    title_cell.font = Font(
        bold=True,
        size=14,
        color="FFFFFF",
    )
    title_cell.fill = PatternFill(
        fill_type="solid",
        fgColor="2F6B43",
    )
    title_cell.alignment = Alignment(
        horizontal="center",
        vertical="center",
    )

    worksheet.row_dimensions[1].height = 26

    headers = [
        "ID",
        "Media type",
        "Original file name",
        "Detected sheep",
        "Average confidence",
        "Processing time, s",
        "Created at",
    ]

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="DCEBDE",
    )

    for column_index, header in enumerate(
        headers,
        start=1,
    ):
        cell = worksheet.cell(
            row=3,
            column=column_index,
            value=header,
        )

        cell.font = Font(
            bold=True,
            color="1F4E30",
        )
        cell.fill = header_fill
        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )

    for row_index, item in enumerate(
        history_items,
        start=4,
    ):
        worksheet.cell(
            row=row_index,
            column=1,
            value=item["id"],
        )

        worksheet.cell(
            row=row_index,
            column=2,
            value=item.get("media_type", "image"),
        )

        worksheet.cell(
            row=row_index,
            column=3,
            value=item["original_filename"],
        )

        worksheet.cell(
            row=row_index,
            column=4,
            value=item["sheep_count"],
        )

        confidence_cell = worksheet.cell(
            row=row_index,
            column=5,
            value=item["average_confidence"],
        )
        confidence_cell.number_format = "0.00%"

        processing_time_cell = worksheet.cell(
            row=row_index,
            column=6,
            value=item["processing_time_seconds"],
        )
        processing_time_cell.number_format = "0.000"

        worksheet.cell(
            row=row_index,
            column=7,
            value=item["created_at"],
        )

    column_widths = {
        1: 10,
        2: 14,
        3: 28,
        4: 18,
        5: 22,
        6: 22,
        7: 24,
    }

    for column_index, width in column_widths.items():
        column_letter = get_column_letter(
            column_index
        )
        worksheet.column_dimensions[
            column_letter
        ].width = width

    worksheet.freeze_panes = "A4"

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    return output