import io

from docx import Document as DocxDocument
from reportlab.pdfgen import canvas

from conftest import register_and_auth


def test_invalid_empty_project_inputs(client):
    auth = register_and_auth(client, "intake@example.com")

    # Whitespace / empty title & raw_request rejected with 422
    r1 = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={"title": "   ", "raw_request": "Valid request with enough characters."},
    )
    assert r1.status_code == 422

    r2 = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={"title": "Valid Title", "raw_request": "short"},
    )
    assert r2.status_code == 422


def test_unsupported_and_empty_file_uploads(client):
    auth = register_and_auth(client, "files@example.com")

    bad_ext = client.post(
        "/api/projects/extract-document",
        headers=auth["headers"],
        files={"file": ("malware.exe", b"MZbinary", "application/octet-stream")},
    )
    assert bad_ext.status_code == 422

    empty_txt = client.post(
        "/api/projects/extract-document",
        headers=auth["headers"],
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert empty_txt.status_code == 422


def test_txt_docx_and_pdf_extraction_and_persistence(client):
    auth = register_and_auth(client, "docs@example.com")

    # 1. TXT
    txt_resp = client.post(
        "/api/projects/extract-document",
        headers=auth["headers"],
        files={"file": ("scope.txt", b"Build a CRM portal with lead tracking and email alerts.", "text/plain")},
    )
    assert txt_resp.status_code == 200
    assert "lead tracking" in txt_resp.json()["extracted_text"]

    # 2. DOCX
    docx_buf = io.BytesIO()
    doc = DocxDocument()
    doc.add_paragraph("Build a clinic scheduling system with doctor calendars and SMS reminders.")
    doc.save(docx_buf)
    docx_resp = client.post(
        "/api/projects/extract-document",
        headers=auth["headers"],
        files={
            "file": (
                "brief.docx",
                docx_buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert docx_resp.status_code == 200
    assert "doctor calendars" in docx_resp.json()["extracted_text"]

    # 3. PDF
    pdf_buf = io.BytesIO()
    c = canvas.Canvas(pdf_buf)
    c.drawString(72, 720, "Build an inventory management app with barcode scanning.")
    c.save()
    pdf_resp = client.post(
        "/api/projects/extract-document",
        headers=auth["headers"],
        files={"file": ("inventory.pdf", pdf_buf.getvalue(), "application/pdf")},
    )
    assert pdf_resp.status_code == 200
    assert "barcode scanning" in pdf_resp.json()["extracted_text"]

    # Persist attached document with project creation
    doc_payload = pdf_resp.json()
    create_resp = client.post(
        "/api/projects",
        headers=auth["headers"],
        json={
            "title": "Inventory App",
            "raw_request": doc_payload["extracted_text"],
            "document": doc_payload,
        },
    )
    assert create_resp.status_code == 201
    pid = create_resp.json()["id"]
    docs_list = client.get(f"/api/projects/{pid}/documents", headers=auth["headers"])
    assert docs_list.status_code == 200
    assert len(docs_list.json()) == 1
    assert docs_list.json()[0]["filename"] == "inventory.pdf"
