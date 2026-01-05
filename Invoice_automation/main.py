from ocr import extract_text_from_pdf
from ai_extractor import extract_invoice_fields
from validators import validate_invoice
from excel_writer import write_to_excel

def process_invoice(pdf_path, output_path):
    # 1. Offline OCR (Tesseract)
    text = extract_text_from_pdf(pdf_path)

    # 2. AI / rule-based extraction
    data = extract_invoice_fields(text)

    # 3. Validate extracted fields
    status = validate_invoice(data)

    # 4. Write output to Excel
    write_to_excel(data, status, output_path)

    data = extract_invoice_fields(text)
    print("EXTRACTED DATA:", data)

