from io import BytesIO
from xml.sax.saxutils import escape

def export_docx(text):
    from docx import Document
    d=Document()
    for line in text.splitlines():
        s=line.rstrip()
        if s.startswith("# "): d.add_heading(s[2:],level=1)
        elif s.startswith("## "): d.add_heading(s[3:],level=2)
        elif s.startswith("### "): d.add_heading(s[4:],level=3)
        elif s.startswith(("- ","* ")): d.add_paragraph(s[2:],style="List Bullet")
        else: d.add_paragraph(s)
    out=BytesIO(); d.save(out); return out.getvalue()

def export_pdf(text):
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
    out=BytesIO(); doc=SimpleDocTemplate(out,pagesize=letter,leftMargin=.6*inch,rightMargin=.6*inch)
    styles=getSampleStyleSheet(); body=ParagraphStyle("body",parent=styles["BodyText"],fontSize=9.5,leading=13,spaceAfter=5)
    story=[]
    for line in text.splitlines():
        s=line.rstrip()
        if not s: story.append(Spacer(1,5))
        elif s.startswith("# "): story.append(Paragraph(escape(s[2:]),styles["Heading1"]))
        elif s.startswith("## "): story.append(Paragraph(escape(s[3:]),styles["Heading2"]))
        elif s.startswith("### "): story.append(Paragraph(escape(s[4:]),styles["Heading3"]))
        elif s.startswith(("- ","* ")): story.append(Paragraph("• "+escape(s[2:]),body))
        else: story.append(Paragraph(escape(s),body))
    doc.build(story); return out.getvalue()

def export_pptx(text):
    from pptx import Presentation
    from pptx.util import Pt
    prs=Presentation()
    title=prs.slides.add_slide(prs.slide_layouts[0]); title.shapes.title.text="AI Generated Document"; title.placeholders[1].text="Created from prompt"
    groups=[]; heading="Overview"; lines=[]
    for s in text.splitlines():
        s=s.strip()
        if s.startswith("# "):
            if lines: groups.append((heading,lines))
            heading=s[2:]; lines=[]
        elif s: lines.append(s)
    if lines or not groups: groups.append((heading,lines))
    for heading,items in groups:
        slide=prs.slides.add_slide(prs.slide_layouts[1]); slide.shapes.title.text=heading[:100]; tf=slide.placeholders[1].text_frame; tf.clear()
        for i,item in enumerate(items[:12]):
            p=tf.paragraphs[0] if i==0 else tf.add_paragraph(); p.text=item[:500]; p.font.size=Pt(18)
    out=BytesIO(); prs.save(out); return out.getvalue()
