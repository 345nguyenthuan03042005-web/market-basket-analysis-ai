def repair_mojibake(value):
    text = str(value or "").replace("\ufeff", "").strip()
    if not text:
        return ""

    suspicious_markers = ("Ã", "Â", "Ä", "Å", "á»", "áº", "Ä", "Æ°", "á»©")
    if not any(marker in text for marker in suspicious_markers):
        return text

    try:
        repaired = text.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text

    return repaired.strip() or text


def normalize_product_name(value):
    return repair_mojibake(value).title()
