import io
from typing import Any, Dict, List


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
    """Exports structured project briefs into clean PDF (ReportLab) and DOCX (python-docx) files."""

    def render_pdf(self, project: Dict[str, Any], brief_version: Dict[str, Any]) -> bytes:
        (
            colors,
            LETTER,
            ParagraphStyle,
            getSampleStyleSheet,
            _KeepTogether,
            _PageBreak,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            _Table,
            _TableStyle,
        ) = _import_reportlab()
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=LETTER,
            rightMargin=48,
            leftMargin=48,
            topMargin=48,
            bottomMargin=48,
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "BriefTitle",
            parent=styles["Heading1"],
            fontSize=18,
            textColor=colors.HexColor("#081426"),
            spaceAfter=6,
        )
        meta_style = ParagraphStyle(
            "BriefMeta",
            parent=styles["Normal"],
            fontSize=9.5,
            textColor=colors.HexColor("#4B5563"),
            spaceAfter=14,
        )
        section_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontSize=12.5,
            textColor=colors.HexColor("#0D7A68"),
            spaceBefore=10,
            spaceAfter=4,
        )
        body_style = ParagraphStyle(
            "BodyText",
            parent=styles["Normal"],
            fontSize=10,
            leading=14,
            spaceAfter=4,
        )

        content = brief_version.get("content") or {}
        story = [
            Paragraph(f"BRIEFREADY Project Brief: {self._escape(project['title'])}", title_style),
            Paragraph(
                f"Version v{brief_version['version_number']} | "
                f"Approval Status: {self._escape(brief_version['approval_status'])} | "
                f"Created: {self._escape(str(brief_version['created_at']))}",
                meta_style,
            ),
        ]

        for heading, items in _brief_sections(content):
            story.append(Paragraph(self._escape(heading), section_style))
            for item in items:
                prefix = "• " if len(items) > 1 or not heading.startswith("1.") else ""
                story.append(Paragraph(f"{prefix}{self._escape(str(item))}", body_style))
            story.append(Spacer(1, 4))

        story.append(Paragraph("13. Approval Status", section_style))
        story.append(
            Paragraph(
                f"Current Status: {self._escape(str(brief_version['approval_status']))}",
                body_style,
            )
        )

        doc.build(story)
        return buffer.getvalue()

    def render_docx(self, project: Dict[str, Any], brief_version: Dict[str, Any]) -> bytes:
        from docx import Document as DocxDocument
        from docx.shared import Pt, RGBColor

        document = DocxDocument()
        title_heading = document.add_heading(f"BRIEFREADY Project Brief: {project['title']}", level=0)
        for run in title_heading.runs:
            run.font.color.rgb = RGBColor(0x08, 0x14, 0x26)

        meta = document.add_paragraph(
            f"Version: v{brief_version['version_number']}  |  "
            f"Approval Status: {brief_version['approval_status']}  |  "
            f"Created: {brief_version['created_at']}"
        )
        for run in meta.runs:
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(0x52, 0x60, 0x70)

        content = brief_version.get("content") or {}
        for heading, items in _brief_sections(content):
            h = document.add_heading(heading, level=2)
            for run in h.runs:
                run.font.color.rgb = RGBColor(0x0D, 0x7A, 0x68)
            for item in items:
                if len(items) > 1 or not heading.startswith("1."):
                    document.add_paragraph(str(item), style="List Bullet")
                else:
                    document.add_paragraph(str(item))

        document.add_heading("13. Approval Status", level=2)
        document.add_paragraph(f"Current Status: {brief_version['approval_status']}")

        buffer = io.BytesIO()
        document.save(buffer)
        return buffer.getvalue()

    def render_proposal_pdf(self, project: Dict[str, Any], proposal_version: Dict[str, Any]) -> bytes:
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
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#081426"),
            spaceAfter=6,
        )
        subtitle_style = ParagraphStyle(
            "PropSubtitle",
            parent=styles["Normal"],
            fontSize=10,
            textColor=colors.HexColor("#4B5563"),
            spaceAfter=14,
        )
        section_style = ParagraphStyle(
            "PropSection",
            parent=styles["Heading2"],
            fontSize=12.5,
            leading=16,
            textColor=colors.HexColor("#0D7A68"),
            spaceBefore=10,
            spaceAfter=5,
        )
        body_style = ParagraphStyle(
            "PropBody",
            parent=styles["Normal"],
            fontSize=10,
            leading=14.5,
            spaceAfter=4,
        )

        content = proposal_version.get("content") or {}
        approval_sec = content.get("approval_section") or {}
        prop_title = content.get("proposal_title") or f"Project Proposal: {project['title']}"

        story = [
            Paragraph(self._escape(str(prop_title)), title_style),
            Paragraph(
                f"Version v{proposal_version['version_number']}  |  "
                f"Proposal Status: {self._escape(str(proposal_version['approval_status']))}  |  "
                f"Created: {self._escape(str(proposal_version['created_at']))}",
                subtitle_style,
            ),
        ]

        summary_table = Table(
            [
                ["Client Name", self._escape(str(content.get("client_name") or "To be confirmed"))],
                ["Project Name", self._escape(str(content.get("project_name") or project["title"]))],
                ["Estimated Cost", self._escape(str(content.get("estimated_cost") or "To be confirmed"))],
                [
                    "Scope Approval Status",
                    self._escape(str(approval_sec.get("scope_approval_status") or "UNSPECIFIED")),
                ],
                ["Proposal Status", self._escape(str(proposal_version["approval_status"]))],
            ],
            colWidths=[150, 360],
        )
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EFF6F5")),
                    ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#081426")),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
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
            (
                "6. Optional Features (Separate Approval Required)",
                content.get("optional_features") or ["No optional features proposed."],
                True,
            ),
            ("7. Deliverables", content.get("deliverables") or ["None specified."], True),
            (
                "8. Client Responsibilities",
                content.get("client_responsibilities") or ["To be confirmed."],
                True,
            ),
            (
                "9. Developer Responsibilities",
                content.get("developer_responsibilities") or ["To be confirmed."],
                True,
            ),
            (
                "10. Timeline and Milestones",
                content.get("timeline_and_milestones") or ["To be confirmed"],
                True,
            ),
            ("11. Estimated Cost", [content.get("estimated_cost") or "To be confirmed"], False),
        ]

        for heading, items, bullet in main_sections:
            block = [Paragraph(self._escape(heading), section_style)]
            for item in items:
                prefix = "• " if bullet else ""
                block.append(Paragraph(f"{prefix}{self._escape(str(item))}", body_style))
            block.append(Spacer(1, 6))
            story.append(KeepTogether(block))

        # Clean page break before Terms & Conditions and Formal Approval Sign-off
        story.append(PageBreak())
        terms_items = content.get("terms_and_conditions") or ["To be confirmed."]
        story.append(Paragraph("12. Terms and Conditions", section_style))
        for item in terms_items:
            story.append(Paragraph(f"• {self._escape(str(item))}", body_style))
        story.append(Spacer(1, 14))

        story.append(Paragraph("13. Approval & Sign-Off", section_style))
        story.append(
            Paragraph(
                f"Proposal Approval Status: {self._escape(str(proposal_version['approval_status']))}",
                body_style,
            )
        )
        story.append(
            Paragraph(
                f"Scope Approval Status: {self._escape(str(approval_sec.get('scope_approval_status') or 'UNSPECIFIED'))}",
                body_style,
            )
        )
        if approval_sec.get("notes"):
            story.append(Paragraph(f"Notes: {self._escape(str(approval_sec['notes']))}", body_style))
        story.append(Spacer(1, 16))
        story.append(
            Paragraph(
                self._escape(
                    str(approval_sec.get("client_signoff_label") or "Client Signature & Date: ________________________")
                ),
                body_style,
            )
        )
        story.append(Spacer(1, 10))
        story.append(
            Paragraph(
                self._escape(
                    str(approval_sec.get("provider_signoff_label") or "Prepared By / Delivery Lead: ___________________")
                ),
                body_style,
            )
        )

        doc.build(story)
        return buffer.getvalue()

    @staticmethod
    def _escape(text: str) -> str:
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
