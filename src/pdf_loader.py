
from pathlib import Path
from pypdf import PdfReader


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extract text from a PDF document.
    """

    pdf_file = Path(pdf_path)

    if not pdf_file.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    reader = PdfReader(str(pdf_file))

    extracted_text = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text()

        if text:
            extracted_text.append(text)

    return "\n".join(extracted_text)


if __name__ == "__main__":
    pdf_folder = Path("data/pdfs")

    pdf_files = list(pdf_folder.glob("*.pdf"))

    if not pdf_files:
        print("No PDF files found in data/pdfs")
    else:
        for pdf_file in pdf_files:
            text = extract_text_from_pdf(str(pdf_file))

            print(f"\nPDF: {pdf_file.name}")
            print(f"Extracted characters: {len(text)}")
            print("\nFirst 500 characters:")
            print(text[:500])
