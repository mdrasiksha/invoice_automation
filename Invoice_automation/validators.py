def validate_invoice(data):
    if not data:
        return "INVALID DATA"

    if not data.get("Final Amount"):
        return "FINAL AMOUNT MISSING"

    if data.get("Is GST Invoice"):
        gst_total = (
            data.get("CGST Amount", 0)
            + data.get("SGST Amount", 0)
            + data.get("IGST Amount", 0)
        )

        if gst_total == 0:
            return "GST DETECTED BUT TAX AMOUNT MISSING"

        expected = round((data.get("Sub Total", 0) or 0) + gst_total, 2)

        if abs(expected - data["Final Amount"]) > 1:
            return f"TAX MISMATCH (Expected {expected}, Found {data['Final Amount']})"

        return "VALID"

    return "VALID (NON-GST)"
