import io
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

FONTS_DIR = Path(__file__).resolve().parents[1] / "assets" / "fonts"


def _import_reportlab():
    """Import ReportLab layout primitives lazily when rendering a PDF."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import LETTER
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import (
        KeepTogether,
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    return (
        colors,
        LETTER,
        ParagraphStyle,
        getSampleStyleSheet,
        KeepTogether,
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )


@lru_cache(maxsize=1)
def _register_unicode_fonts() -> Dict[str, str]:
    """Register bundled Noto Sans & Indic Unicode fonts lazily on first PDF render."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    registered: Dict[str, str] = {"base": "Helvetica", "bold": "Helvetica-Bold"}
    candidates = [
        ("base", "NotoSans", "NotoSans-Regular.ttf"),
        ("bold", "NotoSansBold", "NotoSans-Bold.ttf"),
        ("hi", "NotoSansDevanagari", "NotoSansDevanagari-Regular.ttf"),
        ("ta", "NotoSansTamil", "NotoSansTamil-Regular.ttf"),
        ("te", "NotoSansTelugu", "NotoSansTelugu-Regular.ttf"),
    ]
    for key, font_name, filename in candidates:
        path = FONTS_DIR / filename
        if path.exists():
            try:
                if font_name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(font_name, str(path)))
                registered[key] = font_name
            except Exception:
                continue
    return registered


_SCRIPT_PATTERN = re.compile(r"([\u0900-\u097F]+|[\u0B80-\u0BFF]+|[\u0C00-\u0C7F]+)")


def _brief_sections(content: Dict[str, Any]) -> List[tuple[str, List[str]]]:
    return [
        ("1. Project Overview", [content.get("project_overview") or "Not specified."]),
        ("2. Project Objectives", content.get("project_objectives") or ["None specified."]),
        ("3. Confirmed Scope", content.get("confirmed_scope") or ["No confirmed scope items yet."]),
        ("4. Functional Requirements", content.get("functional_requirements") or ["None confirmed."]),
        ("5. Non-Functional Requirements", content.get("non_functional_requirements") or ["None confirmed."]),
        ("6. User Roles", content.get("user_roles") or ["None confirmed."]),
        ("7. Deliverables", content.get("deliverables") or ["None confirmed."]),
        ("8. Constraints", content.get("constraints") or ["None confirmed."]),
        ("9. Dependencies", content.get("dependencies") or ["None confirmed."]),
        ("10. Unresolved Questions", content.get("unresolved_questions") or ["No unresolved questions."]),
        ("11. Assumptions Requiring Approval", content.get("assumptions_requiring_approval") or ["None."]),
        ("12. Acceptance Criteria", content.get("acceptance_criteria") or ["None confirmed."]),
    ]


class ExportService:
    """Exports multilingual briefs and proposals into PDF (ReportLab + Unicode TTF) and DOCX (python-docx)."""

    @staticmethod
    def _escape(text: str) -> str:
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    @classmethod
    def _rich_text(cls, text: str, fonts: Dict[str, str]) -> str:
        """Escape XML and wrap Indic Unicode script runs in matching Noto TTF <font> tags."""
        parts = _SCRIPT_PATTERN.split(text or "")
        out: List[str] = []
        for seg in parts:
            if not seg:
                continue
            escaped = cls._escape(seg)
            cp = ord(seg[0])
            if 0x0900 <= cp <= 0x097F and "hi" in fonts:
                out.append(f'<font name="{fonts["hi"]}">{escaped}</font>')
            elif 0x0B80 <= cp <= 0x0BFF and "ta" in fonts:
                out.append(f'<font name="{fonts["ta"]}">{escaped}</font>')
            elif 0x0C00 <= cp <= 0x0C7F and "te" in fonts:
                out.append(f'<font name="{fonts["te"]}">{escaped}</font>')
            else:
                out.append(escaped)
        return "".join(out)

    @staticmethod
    def _make_header_footer(title: str, doc_kind: str, fonts: Dict[str, str]):
        def _draw(canvas, doc) -> None:
            canvas.saveState()
            font_name = fonts.get("base", "Helvetica")
            canvas.setFont(font_name, 8)
            canvas.setFillColorRGB(0.38, 0.45, 0.56)
            header_text = f"BriefReady AI  |  {doc_kind}: {title[:60]}"
            canvas.drawString(48, 762, header_text)
            canvas.drawRightString(564, 24, f"Page {doc.page}")
            canvas.drawString(48, 24, "CONFIDENTIAL CLIENT DELIVERABLE")
            canvas.restoreState()

        return _draw

    def render_pdf(
        self,
        project: Dict[str, Any],
        brief_version: Dict[str, Any],
        requirements: Optional[List[Dict[str, Any]]] = None,
        questions: Optional[List[Dict[str, Any]]] = None,
        approvals: Optional[List[Dict[str, Any]]] = None,
    ) -> bytes:
        (
            colors,
            LETTER,
            ParagraphStyle,
            getSampleStyleSheet,
            _KeepTogether,
            PageBreak,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            _Table,
            _TableStyle,
        ) = _import_reportlab()
        fonts = _register_unicode_fonts()
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=LETTER,
            rightMargin=48,
            leftMargin=48,
            topMargin=52,
            bottomMargin=48,
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "BriefTitle",
            parent=styles["Heading1"],
            fontName=fonts["bold"],
            fontSize=18,
            textColor=colors.HexColor("#102449"),
            spaceAfter=6,
        )
        meta_style = ParagraphStyle(
            "BriefMeta",
            parent=styles["Normal"],
            fontName=fonts["base"],
            fontSize=9.5,
            textColor=colors.HexColor("#4B5563"),
            spaceAfter=14,
        )
        section_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontName=fonts["bold"],
            fontSize=12.5,
            textColor=colors.HexColor("#087E98"),
            spaceBefore=10,
            spaceAfter=4,
        )
        body_style = ParagraphStyle(
            "BodyText",
            parent=styles["Normal"],
            fontName=fonts["base"],
            fontSize=10,
            leading=14,
            spaceAfter=4,
        )

        content = brief_version.get("content") or {}
        det_lang = project.get("detected_language", "en")
        story = [
            Paragraph(self._rich_text(f"BRIEFREADY Project Brief: {project['title']}", fonts), title_style),
            Paragraph(
                self._rich_text(
                    f"Version v{brief_version['version_number']} | "
                    f"Approval Status: {brief_version['approval_status']} | "
                    f"Language: {det_lang} | "
                    f"Created: {brief_version['created_at']}",
                    fonts,
                ),
                meta_style,
            ),
        ]

        for heading, items in _brief_sections(content):
            story.append(Paragraph(self._rich_text(heading, fonts), section_style))
            for item in items:
                prefix = "• " if len(items) > 1 or not heading.startswith("1.") else ""
                story.append(Paragraph(f"{prefix}{self._rich_text(str(item), fonts)}", body_style))
            story.append(Spacer(1, 4))

        story.append(Paragraph(self._rich_text("13. Approval Status", fonts), section_style))
        story.append(
            Paragraph(
                self._rich_text(f"Current Status: {brief_version['approval_status']}", fonts),
                body_style,
            )
        )

        # Multilingual Requirements, Clarifications & Approval History Appendices
        if requirements or questions or approvals:
            story.append(PageBreak())
            if requirements:
                story.append(
                    Paragraph(
                        self._rich_text("Appendix A: Extracted Requirements & Original Evidence", fonts),
                        section_style,
                    )
                )
                for r in requirements:
                    line = f"[{r['code']} | {r['status']} | Review: {r.get('human_review_status', 'PENDING')}] {r['title']}: {r['description']}"
                    story.append(Paragraph(self._rich_text(line, fonts), body_style))
                    if r.get("original_text"):
                        story.append(
                            Paragraph(
                                self._rich_text(
                                    f"   Original ({r.get('original_language', 'en')}): {r['original_text']}",
                                    fonts,
                                ),
                                meta_style,
                            )
                        )
                    elif r.get("source_evidence"):
                        story.append(
                            Paragraph(
                                self._rich_text(f"   Evidence: {r['source_evidence']}", fonts),
                                meta_style,
                            )
                        )
            if questions:
                story.append(
                    Paragraph(self._rich_text("Appendix B: Clarification History", fonts), section_style)
                )
                for q in questions:
                    ans = q.get("user_answer") or "Pending"
                    story.append(
                        Paragraph(
                            self._rich_text(f"[{q['priority']} | {q['status']}] {q['question_text']} — Answer: {ans}", fonts),
                            body_style,
                        )
                    )
            if approvals:
                story.append(
                    Paragraph(self._rich_text("Appendix C: Client Approval History", fonts), section_style)
                )
                for a in approvals:
                    story.append(
                        Paragraph(
                            self._rich_text(
                                f"{a.get('artifact_type')} v{a.get('version_number')}: {a.get('decision')} by {a.get('client_name') or 'Client'} ({a.get('created_at')})",
                                fonts,
                            ),
                            body_style,
                        )
                    )

        hf = self._make_header_footer(project["title"], "Project Brief", fonts)
        doc.build(story, onFirstPage=hf, onLaterPages=hf)
        return buffer.getvalue()

    def render_docx(
        self,
        project: Dict[str, Any],
        brief_version: Dict[str, Any],
        requirements: Optional[List[Dict[str, Any]]] = None,
        questions: Optional[List[Dict[str, Any]]] = None,
        approvals: Optional[List[Dict[str, Any]]] = None,
    ) -> bytes:
        from docx import Document as DocxDocument
        from docx.shared import Pt, RGBColor

        document = DocxDocument()
        title_heading = document.add_heading(f"BRIEFREADY Project Brief: {project['title']}", level=0)
        for run in title_heading.runs:
            run.font.color.rgb = RGBColor(0x10, 0x24, 0x49)

        meta = document.add_paragraph(
            f"Version: v{brief_version['version_number']}  |  "
            f"Approval Status: {brief_version['approval_status']}  |  "
            f"Language: {project.get('detected_language', 'en')}  |  "
            f"Created: {brief_version['created_at']}"
        )
        for run in meta.runs:
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(0x52, 0x60, 0x70)

        content = brief_version.get("content") or {}
        for heading, items in _brief_sections(content):
            h = document.add_heading(heading, level=2)
            for run in h.runs:
                run.font.color.rgb = RGBColor(0x08, 0x7E, 0x98)
            for item in items:
                if len(items) > 1 or not heading.startswith("1."):
                    document.add_paragraph(str(item), style="List Bullet")
                else:
                    document.add_paragraph(str(item))

        document.add_heading("13. Approval Status", level=2)
        document.add_paragraph(f"Current Status: {brief_version['approval_status']}")

        if requirements:
            document.add_heading("Appendix A: Requirements & Multilingual Original Evidence", level=2)
            for r in requirements:
                document.add_paragraph(
                    f"[{r['code']} | {r['status']}] {r['title']}: {r['description']}",
                    style="List Bullet",
                )
                if r.get("original_text"):
                    document.add_paragraph(f"Original ({r.get('original_language', 'en')}): {r['original_text']}")

        if questions:
            document.add_heading("Appendix B: Clarification Q&A History", level=2)
            for q in questions:
                document.add_paragraph(
                    f"[{q['priority']} | {q['status']}] {q['question_text']} — Answer: {q.get('user_answer') or 'Pending'}",
                    style="List Bullet",
                )

        if approvals:
            document.add_heading("Appendix C: Client Approval History", level=2)
            for a in approvals:
                document.add_paragraph(
                    f"{a.get('artifact_type')} v{a.get('version_number')}: {a.get('decision')} by {a.get('client_name') or 'Client'} ({a.get('created_at')})",
                    style="List Bullet",
                )

        buffer = io.BytesIO()
        document.save(buffer)
        return buffer.getvalue()

    def render_proposal_pdf(
        self,
        project: Dict[str, Any],
        proposal_version: Dict[str, Any],
        approvals: Optional[List[Dict[str, Any]]] = None,
    ) -> bytes:
        (
            colors,
            LETTER,
            ParagraphStyle,
            getSampleStyleSheet,
            KeepTogether,
            PageBreak,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        ) = _import_reportlab()
        fonts = _register_unicode_fonts()
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=LETTER,
            rightMargin=50,
            leftMargin=50,
            topMargin=52,
            bottomMargin=52,
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "PropTitle",
            parent=styles["Heading1"],
            fontName=fonts["bold"],
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#102449"),
            spaceAfter=6,
        )
        subtitle_style = ParagraphStyle(
            "PropSubtitle",
            parent=styles["Normal"],
            fontName=fonts["base"],
            fontSize=10,
            textColor=colors.HexColor("#4B5563"),
            spaceAfter=14,
        )
        section_style = ParagraphStyle(
            "PropSection",
            parent=styles["Heading2"],
            fontName=fonts["bold"],
            fontSize=12.5,
            leading=16,
            textColor=colors.HexColor("#087E98"),
            spaceBefore=10,
            spaceAfter=5,
        )
        body_style = ParagraphStyle(
            "PropBody",
            parent=styles["Normal"],
            fontName=fonts["base"],
            fontSize=10,
            leading=14.5,
            spaceAfter=4,
        )

        content = proposal_version.get("content") or {}
        approval_sec = content.get("approval_section") or {}
        prop_title = content.get("proposal_title") or f"Project Proposal: {project['title']}"

        story = [
            Paragraph(self._rich_text(str(prop_title), fonts), title_style),
            Paragraph(
                self._rich_text(
                    f"Version v{proposal_version['version_number']}  |  "
                    f"Proposal Status: {proposal_version['approval_status']}  |  "
                    f"Created: {proposal_version['created_at']}",
                    fonts,
                ),
                subtitle_style,
            ),
        ]

        summary_table = Table(
            [
                ["Client Name", Paragraph(self._rich_text(str(content.get("client_name") or "To be confirmed"), fonts), body_style)],
                ["Project Name", Paragraph(self._rich_text(str(content.get("project_name") or project["title"]), fonts), body_style)],
                ["Estimated Cost", Paragraph(self._rich_text(str(content.get("estimated_cost") or "To be confirmed"), fonts), body_style)],
                ["Scope Approval Status", Paragraph(self._rich_text(str(approval_sec.get("scope_approval_status") or "UNSPECIFIED"), fonts), body_style)],
                ["Proposal Status", Paragraph(self._rich_text(str(proposal_version["approval_status"]), fonts), body_style)],
            ],
            colWidths=[150, 360],
        )
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EFF6F5")),
                    ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#102449")),
                    ("FONTNAME", (0, 0), (0, -1), fonts["bold"]),
                    ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(summary_table)
        story.append(Spacer(1, 14))

        main_sections: List[tuple[str, List[str], bool]] = [
            ("1. Project Overview", [content.get("project_overview") or "Not specified."], False),
            ("2. Project Objectives", content.get("project_objectives") or ["None specified."], True),
            ("3. Approved Project Scope", content.get("approved_project_scope") or ["Pending scope approval."], True),
            ("4. Included Features", content.get("included_features") or ["None specified."], True),
            ("5. Excluded Features", content.get("excluded_features") or ["None specified."], True),
            ("6. Optional Features (Separate Approval Required)", content.get("optional_features") or ["No optional features proposed."], True),
            ("7. Deliverables", content.get("deliverables") or ["None specified."], True),
            ("8. Client Responsibilities", content.get("client_responsibilities") or ["To be confirmed."], True),
            ("9. Developer Responsibilities", content.get("developer_responsibilities") or ["To be confirmed."], True),
            ("10. Timeline and Milestones", content.get("timeline_and_milestones") or ["To be confirmed"], True),
            ("11. Estimated Cost", [content.get("estimated_cost") or "To be confirmed"], False),
        ]

        for heading, items, bullet in main_sections:
            block = [Paragraph(self._rich_text(heading, fonts), section_style)]
            for item in items:
                prefix = "• " if bullet else ""
                block.append(Paragraph(f"{prefix}{self._rich_text(str(item), fonts)}", body_style))
            block.append(Spacer(1, 6))
            story.append(KeepTogether(block))

        story.append(PageBreak())
        terms_items = content.get("terms_and_conditions") or ["To be confirmed."]
        story.append(Paragraph(self._rich_text("12. Terms and Conditions", fonts), section_style))
        for item in terms_items:
            story.append(Paragraph(f"• {self._rich_text(str(item), fonts)}", body_style))
        story.append(Spacer(1, 14))

        story.append(Paragraph(self._rich_text("13. Approval & Sign-Off", fonts), section_style))
        story.append(
            Paragraph(
                self._rich_text(f"Proposal Approval Status: {proposal_version['approval_status']}", fonts),
                body_style,
            )
        )
        story.append(
            Paragraph(
                self._rich_text(
                    f"Scope Approval Status: {approval_sec.get('scope_approval_status') or 'UNSPECIFIED'}",
                    fonts,
                ),
                body_style,
            )
        )
        if approvals:
            for a in approvals[:5]:
                story.append(
                    Paragraph(
                        self._rich_text(
                            f"Client Decision ({a.get('artifact_type')} v{a.get('version_number')}): "
                            f"{a.get('decision')} by {a.get('client_name') or 'Client'} ({a.get('created_at')})",
                            fonts,
                        ),
                        body_style,
                    )
                )
        if approval_sec.get("notes"):
            story.append(Paragraph(self._rich_text(f"Notes: {approval_sec['notes']}", fonts), body_style))
        story.append(Spacer(1, 16))
        story.append(
            Paragraph(
                self._rich_text(
                    str(approval_sec.get("client_signoff_label") or "Client Signature & Date: ________________________"),
                    fonts,
                ),
                body_style,
            )
        )
        story.append(Spacer(1, 10))
        story.append(
            Paragraph(
                self._rich_text(
                    str(approval_sec.get("provider_signoff_label") or "Prepared By / Delivery Lead: ___________________"),
                    fonts,
                ),
                body_style,
            )
        )

        hf = self._make_header_footer(project["title"], "Project Proposal", fonts)
        doc.build(story, onFirstPage=hf, onLaterPages=hf)
        return buffer.getvalue()

    def render_proposal_docx(
        self,
        project: Dict[str, Any],
        proposal_version: Dict[str, Any],
        approvals: Optional[List[Dict[str, Any]]] = None,
    ) -> bytes:
        from docx import Document as DocxDocument
        from docx.shared import Pt, RGBColor

        content = proposal_version.get("content") or {}
        approval_sec = content.get("approval_section") or {}
        prop_title = content.get("proposal_title") or f"Project Proposal: {project['title']}"

        document = DocxDocument()
        h_title = document.add_heading(str(prop_title), level=0)
        for run in h_title.runs:
            run.font.color.rgb = RGBColor(0x10, 0x24, 0x49)

        meta = document.add_paragraph(
            f"Client: {content.get('client_name') or 'To be confirmed'}  |  "
            f"Version: v{proposal_version['version_number']}  |  "
            f"Proposal Status: {proposal_version['approval_status']}  |  "
            f"Estimated Cost: {content.get('estimated_cost') or 'To be confirmed'}"
        )
        for run in meta.runs:
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(0x52, 0x60, 0x70)

        sections = [
            ("1. Project Overview", [content.get("project_overview") or "Not specified."], False),
            ("2. Project Objectives", content.get("project_objectives") or ["None specified."], True),
            ("3. Approved Project Scope", content.get("approved_project_scope") or ["Pending scope approval."], True),
            ("4. Included Features", content.get("included_features") or ["None specified."], True),
            ("5. Excluded Features", content.get("excluded_features") or ["None specified."], True),
            ("6. Optional Features (Separate Approval Required)", content.get("optional_features") or ["No optional features proposed."], True),
            ("7. Deliverables", content.get("deliverables") or ["None specified."], True),
            ("8. Client Responsibilities", content.get("client_responsibilities") or ["To be confirmed."], True),
            ("9. Developer Responsibilities", content.get("developer_responsibilities") or ["To be confirmed."], True),
            ("10. Timeline and Milestones", content.get("timeline_and_milestones") or ["To be confirmed"], True),
            ("11. Estimated Cost", [content.get("estimated_cost") or "To be confirmed"], False),
            ("12. Terms and Conditions", content.get("terms_and_conditions") or ["To be confirmed."], True),
        ]
        for heading, items, bullet in sections:
            h = document.add_heading(heading, level=2)
            for run in h.runs:
                run.font.color.rgb = RGBColor(0x08, 0x7E, 0x98)
            for item in items:
                if bullet:
                    document.add_paragraph(str(item), style="List Bullet")
                else:
                    document.add_paragraph(str(item))

        document.add_heading("13. Approval & Sign-Off", level=2)
        document.add_paragraph(f"Proposal Status: {proposal_version['approval_status']}")
        document.add_paragraph(f"Scope Approval Status: {approval_sec.get('scope_approval_status') or 'UNSPECIFIED'}")
        if approvals:
            for a in approvals[:5]:
                document.add_paragraph(
                    f"Client Decision ({a.get('artifact_type')} v{a.get('version_number')}): {a.get('decision')} by {a.get('client_name') or 'Client'} ({a.get('created_at')})",
                    style="List Bullet",
                )
        document.add_paragraph(str(approval_sec.get("client_signoff_label") or "Client Signature & Date: ________________________"))
        document.add_paragraph(str(approval_sec.get("provider_signoff_label") or "Prepared By / Delivery Lead: ___________________"))

        buffer = io.BytesIO()
        document.save(buffer)
        return buffer.getvalue()
