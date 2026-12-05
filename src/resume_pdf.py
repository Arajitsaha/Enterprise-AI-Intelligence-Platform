from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable

def create_resume_pdf(resume: dict, template: dict) -> bytes:
    """Render tailored resume data into a downloadable PDF."""
    output = BytesIO()
    accent = colors.HexColor(template.get("accent", "#0F766E"))

    doc = SimpleDocTemplate(
        output,
        pagesize=letter,
        rightMargin=0.58 * inch,
        leftMargin=0.58 * inch,
        topMargin=0.52 * inch,
        bottomMargin=0.52 * inch,
        title="AI Tailored Resume",
    )

    styles = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "ResumeName", parent=styles["Title"], fontName="Helvetica-Bold",
        fontSize=19, leading=22, textColor=accent, alignment=TA_LEFT,
        spaceAfter=4,
    )
    contact_style = ParagraphStyle(
        "ResumeContact", parent=styles["Normal"], fontSize=8.5, leading=11,
        textColor=colors.HexColor("#4B5563"), spaceAfter=8,
    )
    section_style = ParagraphStyle(
        "ResumeSection", parent=styles["Heading2"], fontName="Helvetica-Bold",
        fontSize=10.5, leading=13, textColor=accent, spaceBefore=8, spaceAfter=3,
    )
    body_style = ParagraphStyle(
        "ResumeBody", parent=styles["BodyText"], fontSize=9, leading=12,
        spaceAfter=3,
    )
    bullet_style = ParagraphStyle(
        "ResumeBullet", parent=body_style, leftIndent=11, firstLineIndent=-7,
        bulletIndent=0, spaceAfter=2,
    )
    role_style = ParagraphStyle(
        "ResumeRole", parent=body_style, fontName="Helvetica-Bold",
        fontSize=9.2, leading=12, spaceBefore=3, spaceAfter=1,
    )

    story = []
    name = escape(str(resume.get("name") or "Resume"))
    story.append(Paragraph(name, name_style))
    contact = escape(str(resume.get("contact") or ""))
    if contact:
        story.append(Paragraph(contact, contact_style))
    story.append(HRFlowable(width="100%", thickness=1, color=accent, spaceAfter=5))

    def section(title, content):
        if content:
            story.append(Paragraph(escape(title.upper()), section_style))
            story.append(HRFlowable(width="100%", thickness=0.5, color=accent, spaceAfter=4))
            story.extend(content)

    summary = str(resume.get("professional_summary") or "").strip()
    section("Professional Summary", [Paragraph(escape(summary), body_style)] if summary else [])

    skills = resume.get("skills") or []
    section("Skills", [Paragraph(escape(" • ".join(map(str, skills))), body_style)] if skills else [])

    experience_items = []
    for item in resume.get("experience") or []:
        heading = " | ".join(
            part for part in [item.get("role", ""), item.get("company", ""), item.get("dates", "")]
            if part
        )
        if heading:
            experience_items.append(Paragraph(escape(heading), role_style))
        for bullet in item.get("bullets") or []:
            experience_items.append(Paragraph("• " + escape(str(bullet)), bullet_style))
    section("Experience", experience_items)

    education_items = []
    for item in resume.get("education") or []:
        heading = " | ".join(
            part for part in [item.get("degree", ""), item.get("institution", ""), item.get("dates", "")]
            if part
        )
        if heading:
            education_items.append(Paragraph(escape(heading), role_style))
        if item.get("details"):
            education_items.append(Paragraph(escape(str(item["details"])), body_style))
    section("Education", education_items)

    project_items = []
    for item in resume.get("projects") or []:
        if item.get("name"):
            project_items.append(Paragraph(escape(str(item["name"])), role_style))
        for detail in item.get("details") or []:
            project_items.append(Paragraph("• " + escape(str(detail)), bullet_style))
    section("Projects", project_items)

    certifications = resume.get("certifications") or []
    section("Certifications", [Paragraph("• " + escape(str(c)), bullet_style) for c in certifications])

    for extra in resume.get("additional_sections") or []:
        extra_items = [Paragraph("• " + escape(str(x)), bullet_style) for x in extra.get("items") or []]
        section(str(extra.get("heading") or "Additional"), extra_items)

    doc.build(story)
    return output.getvalue()
