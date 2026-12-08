import io
from pypdf import PdfReader
from docx import Document


def extract_text_from_file(uploaded_file, max_chars: int = 3500) -> str:
    if uploaded_file is None:
        return ""

    filename = uploaded_file.name.lower()
    raw_bytes = uploaded_file.read()
    uploaded_file.seek(0)

    extracted_text = ""

    try:
        if filename.endswith(".txt"):
            try:
                extracted_text = raw_bytes.decode("utf-8")
            except UnicodeDecodeError:
                extracted_text = raw_bytes.decode("cp1251", errors="ignore")

        elif filename.endswith(".pdf"):
            reader = PdfReader(io.BytesIO(raw_bytes))
            pages_text = []
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    pages_text.append(text)
            extracted_text = "\n".join(pages_text)

        elif filename.endswith(".docx"):
            doc = Document(io.BytesIO(raw_bytes))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_text:
                        paragraphs.append(" | ".join(row_text))
            extracted_text = "\n".join(paragraphs)

        else:
            return f"[Формат файла {filename} не поддерживается]"

    except Exception as e:
        return f"[Ошибка при чтении файла {filename}: {str(e)}]"

    cleaned_text = " ".join(extracted_text.split())
    return cleaned_text[:max_chars]
