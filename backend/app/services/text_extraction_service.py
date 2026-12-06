import io
import os
import re
from dataclasses import dataclass

from app.core.config import get_settings
from app.core.errors import ValidationFailureError

ALLOWED_EXTENSIONS = {".txt", ".pdf", ".docx"}


@dataclass
class ExtractedDocument:
    filename: str
    file_type: str
    file_size_bytes: int
    extracted_text: str


class TextExtractionService:
    """Safely validates and extracts plain text from TXT, PDF, and DOCX uploads."""

    def extract(self, filename: str, content: bytes) -> ExtractedDocument:
        settings = get_settings()
        safe_name = os.path.basename(filename or "").strip()
        if not safe_name:
            raise ValidationFailureError("Uploaded file must have a valid filename.")

        _, ext = os.path.splitext(safe_name.lower())
        if ext not in ALLOWED_EXTENSIONS:
            raise ValidationFailureError(
                f"Unsupported file type '{ext or 'unknown'}'. Only TXT, PDF, and DOCX files are supported.",
                details={"allowed_extensions": sorted(ALLOWED_EXTENSIONS)},
            )

        file_size = len(content)
        if file_size == 0:
            raise ValidationFailureError("Uploaded file is empty.")
        if file_size > settings.max_upload_size_bytes:
            raise ValidationFailureError(
                f"File exceeds maximum allowed size of {settings.max_upload_size_bytes // (1024 * 1024)} MB."
            )

        if ext == ".txt":
            text = self._extract_txt(content)
            file_type = "txt"
        elif ext == ".pdf":
            text = self._extract_pdf(content)
            file_type = "pdf"
        else:
            text = self._extract_docx(content)
            file_type = "docx"

        cleaned = self._sanitize_extracted_text(text)
        if len(cleaned.strip()) < 10:
            raise ValidationFailureError(
                "Could not extract sufficient readable text from the uploaded file (minimum 10 characters required)."
            )
        if len(cleaned) > settings.max_request_chars:
            cleaned = cleaned[: settings.max_request_chars]

        return ExtractedDocument(
            filename=safe_name,
            file_type=file_type,
            file_size_bytes=file_size,
            extracted_text=cleaned,
        )

    @staticmethod
    def _extract_txt(content: bytes) -> str:
        # Reject obvious binary payloads in .txt files
        if b"\x00" in content[:4096]:
            raise ValidationFailureError("Uploaded TXT file appears to contain binary data.")
        for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                continue
        raise ValidationFailureError("Unable to decode TXT file as readable text.")

    @staticmethod
    def _extract_pdf(content: bytes) -> str:
        if not content.startswith(b"%PDF"):
            raise ValidationFailureError("Invalid PDF file header.")
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(content))
            if reader.is_encrypted:
                raise ValidationFailureError("Encrypted PDFs are not supported.")
            pages = []
            for page in reader.pages:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    pages.append(page_text)
            return "\n\n".join(pages)
        except ValidationFailureError:
            raise
        except Exception as exc:
            raise ValidationFailureError(f"Failed to parse PDF document: {exc}") from exc

    @staticmethod
    def _extract_docx(content: bytes) -> str:
        # DOCX is a ZIP container starting with PK
        if not content.startswith(b"PK"):
            raise ValidationFailureError("Invalid DOCX file format.")
        try:
            from docx import Document as DocxDocument

            doc = DocxDocument(io.BytesIO(content))
            parts = [p.text for p in doc.paragraphs if p.text and p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
                    if row_cells:
                        parts.append(" | ".join(row_cells))
            return "\n".join(parts)
        except ValidationFailureError:
            raise
        except Exception as exc:
            raise ValidationFailureError(f"Failed to parse DOCX document: {exc}") from exc

    @staticmethod
    def _sanitize_extracted_text(text: str) -> str:
        # Remove non-printable control characters while keeping newlines and tabs
        cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
        cleaned = re.sub(r"\r\n?", "\n", cleaned)
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
        return cleaned.strip()
