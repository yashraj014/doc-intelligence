from pypdf import PdfReader
from pypdf.errors import PdfReadError

def extract_pages(file_obj) -> list[dict]:
    try:
        reader = PdfReader(file_obj)
    except Exception as exc:
        raise ValueError(f"Could not read PDF file: {exc}") from exc
    if reader.is_encrypted:
        raise ValueError("PDF is encrypted / password-protected and cannot be read.")
    
    pages: list[dict] = []
    try:
        for page_num, page in enumerate(reader.pages,start=1):
            text = (page.extract_text() or "").strip()
            if text:
                pages.append({"page":page_num, "text":text})
    except Exception as exc:
        raise ValueError(f"Could not read PDF file: {exc}") from exc
    if not pages:
                raise ValueError("PDF contains no extractable text (it may be scanned or empty).")

    return pages
