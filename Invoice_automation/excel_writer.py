from openpyxl.styles import PatternFill
from openpyxl import load_workbook
import pandas as pd

def write_to_excel(invoice_data, status, output_path):
    invoice_data["Validation Status"] = status

    df = pd.DataFrame([invoice_data])
    df.to_excel(output_path, index=False, engine="openpyxl")

    wb = load_workbook(output_path)
    ws = wb.active

    red = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
    green = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")

    # Highlight only Validation Status column
    headers = [cell.value for cell in ws[1]]
    status_col = headers.index("Validation Status") + 1

    for row in ws.iter_rows(min_row=2):
        cell = row[status_col - 1]
        value = str(cell.value).upper() if cell.value else ""

        if "MISMATCH" in value:
            cell.fill = red
        elif "VALID" in value:
            cell.fill = green

    wb.save(output_path)
