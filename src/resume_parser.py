from io import BytesIO
import pdfplumber

def extract_resume_text(pdf_bytes: bytes) -> str:
    """Extract readable text from an uploaded PDF resume."""
    if not pdf_bytes:
        raise ValueError("The uploaded PDF is empty.")

    parts = []
    with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            if text.strip():
                parts.append(text.strip())

    result = "\n\n".join(parts).strip()
    if not result:
        raise ValueError(
            "No selectable text was found. This may be a scanned PDF. "
            "Please upload a text-based PDF for now."
        )
    return result
