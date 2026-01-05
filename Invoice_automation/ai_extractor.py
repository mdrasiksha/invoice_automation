import re

def normalize_text(text: str) -> str:
    text = text.upper()
    text = text.replace("₹", "").replace(",", "")
    return re.sub(r"\s+", " ", text)


def extract_invoice_fields(text: str) -> dict:
    text = normalize_text(text)

    data = {
        "Invoice Number": None,
        "Invoice Date": None,
        "GST Number": None,
        "Taxable Amount": None,
        "Sub Total": None,
        "CGST Amount": 0.0,
        "SGST Amount": 0.0,
        "IGST Amount": 0.0,
        "Final Amount": None,
        "Is GST Invoice": False,
        "Confidence": {},
    }

    # ---------------- GST NUMBER ----------------
    gst = re.search(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][A-Z0-9]Z[A-Z0-9]\b", text)
    if gst:
        data["GST Number"] = gst.group()
        data["Is GST Invoice"] = True
        data["Confidence"]["GST Number"] = 0.95

    # ---------------- INVOICE NUMBER ----------------
    patterns = [
        r"INVOICE\s+NO\s*[:\-]?\s*([A-Z0-9\/\-]+)",
        r"INV\s+NO\s*[:\-]?\s*([A-Z0-9\/\-]+)",
        r"(RECEIPT|TRANSACTION|REF)\s+NO\s*[:\-]?\s*([A-Z0-9\/\-]+)",
    ]

    for p in patterns:
        m = re.search(p, text)
        if m:
            data["Invoice Number"] = m.group(m.lastindex)
            data["Confidence"]["Invoice Number"] = 0.9
            break

    # ---------------- INVOICE DATE ----------------
    m = re.search(r"\b\d{2}[./\-]\d{2}[./\-]\d{4}\b", text)
    if m:
        data["Invoice Date"] = m.group()
        data["Confidence"]["Invoice Date"] = 0.9

    # ---------------- TAX TABLE (ONLY IF FULL ROW EXISTS) ----------------
    tax_rows = re.findall(
        r"(CGST|SGST|IGST)\s+\d+\.?\d*%\s+(\d+\.\d{2})\s+(\d+\.\d{2})",
        text,
    )

    for tax, taxable, tax_amt in tax_rows:
        if tax == "CGST":
            data["CGST Amount"] += float(tax_amt)
        elif tax == "SGST":
            data["SGST Amount"] += float(tax_amt)
        elif tax == "IGST":
            data["IGST Amount"] += float(tax_amt)

    # ---------------- LINE-BASED GST (INDIAN MSME FORMAT) ----------------
    cgst_match = re.search(r"CGST\s*\d+%?\s*[:\-]?\s*(\d+(\.\d{2})?)", text)
    sgst_match = re.search(r"SGST\s*\d+%?\s*[:\-]?\s*(\d+(\.\d{2})?)", text)
    igst_match = re.search(r"IGST\s*\d+%?\s*[:\-]?\s*(\d+(\.\d{2})?)", text)

    if cgst_match:
        data["CGST Amount"] = float(cgst_match.group(1))
        data["Confidence"]["CGST Amount"] = 0.9

    if sgst_match:
        data["SGST Amount"] = float(sgst_match.group(1))
        data["Confidence"]["SGST Amount"] = 0.9

    if igst_match:
        data["IGST Amount"] = float(igst_match.group(1))
        data["Confidence"]["IGST Amount"] = 0.9

    # If GST invoice but tax amounts missing → try recovery
    if data["Is GST Invoice"] and data["CGST Amount"] == 0 and data["SGST Amount"] == 0:
        gst_values = re.findall(
            r"(CGST|SGST)\s*\d+%?\s*(\d+(\.\d{2})?)",
            text
        )

        for tax, amount, _ in gst_values:
            if tax == "CGST":
                data["CGST Amount"] = float(amount)
            elif tax == "SGST":
                data["SGST Amount"] = float(amount)

        # ---------------- SUB TOTAL / BASIC AMOUNT ----------------
        subtotal_match = re.search(
            r"(SUB[- ]?TOTAL|BASIC AMOUNT)[^\d]{0,40}(\d{3,}(\.\d{2})?)",
            text,
        )

        if subtotal_match:
            value = float(subtotal_match.group(2))
            data["Sub Total"] = value
            data["Taxable Amount"] = value
            data["Confidence"]["Taxable Amount"] = 0.95

            # Prevent GST rate (9, 18, 28) being treated as money
            if data["Taxable Amount"] and data["Taxable Amount"] < 100:
                data["Taxable Amount"] = None
                data["Sub Total"] = None

        # ---------------- GST % WITHOUT AMOUNT (AUTO CALCULATION) ----------------
        if data["Is GST Invoice"] and data["Taxable Amount"]:

            taxable = float(data["Taxable Amount"])

            cgst_rate = re.search(r"CGST\s*(\d+(\.\d+)?)%", text)
            sgst_rate = re.search(r"SGST\s*(\d+(\.\d+)?)%", text)
            igst_rate = re.search(r"IGST\s*(\d+(\.\d+)?)%", text)

            if cgst_rate and data["CGST Amount"] == 0:
                rate = float(cgst_rate.group(1))
                data["CGST Amount"] = round(taxable * rate / 100, 2)
                data["Confidence"]["CGST Amount"] = 0.85

            if sgst_rate and data["SGST Amount"] == 0:
                rate = float(sgst_rate.group(1))
                data["SGST Amount"] = round(taxable * rate / 100, 2)
                data["Confidence"]["SGST Amount"] = 0.85

            if igst_rate and data["IGST Amount"] == 0:
                rate = float(igst_rate.group(1))
                data["IGST Amount"] = round(taxable * rate / 100, 2)
                data["Confidence"]["IGST Amount"] = 0.85


    # ---------------- FINAL AMOUNT (STRICT FIRST) ----------------
    final_match = re.search(
        r"(GRAND TOTAL|NET PAYABLE|TOTAL AMOUNT PAID)\s*[:\-]?\s*(\d+(\.\d{2})?)",
        text,
    )

    if final_match:
        data["Final Amount"] = float(final_match.group(2))
        data["Confidence"]["Final Amount"] = 0.95
    else:
        amounts = [float(a) for a in re.findall(r"\d+\.\d{2}", text)]
        if amounts:
            data["Final Amount"] = max(amounts)
            data["Confidence"]["Final Amount"] = 0.7

    # ---------------- FINAL FALLBACK ----------------
    if not data["Final Amount"]:
        amounts = [float(a) for a in re.findall(r"\d+\.\d{2}", text)]
        if amounts:
            data["Final Amount"] = max(amounts)
            data["Confidence"]["Final Amount"] = 0.7

    # ---------------- GST FLAG ----------------
    data["Is GST Invoice"] = bool(
        data["GST Number"]
        or data["CGST Amount"]
        or data["SGST Amount"]
        or data["IGST Amount"]
    )

    # ---------------- OVERALL CONFIDENCE ----------------
    if data["Confidence"]:
        data["Overall Confidence"] = round(
            sum(data["Confidence"].values()) / len(data["Confidence"]) * 100, 2
        )
    else:
        data["Overall Confidence"] = 0

    return data
