import os
import json
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors


# ----------------------------------------------
#  CREATE PDF REPORT
# ----------------------------------------------
def create_pdf(text, meds_json, ints_json):
    meds = json.loads(meds_json)
    ints = json.loads(ints_json)

    # Output file
    pdf_path = os.path.join("uploads", "prescription_report.pdf")
    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        rightMargin=40, leftMargin=40,
        topMargin=60, bottomMargin=40
    )

    story = []
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        "title",
        parent=styles["Title"],
        fontSize=24,
        textColor=colors.HexColor("#0d6efd"),
        alignment=1,
        spaceAfter=20
    )
    heading_style = ParagraphStyle(
        "heading",
        parent=styles["Heading2"],
        fontSize=16,
        textColor=colors.HexColor("#0a3d85"),
        spaceAfter=10
    )
    normal = styles["BodyText"]

    # --------------------------------------
    # HEADER IMAGE (medical gradient)
    # --------------------------------------
    header_img_path = os.path.join("static", "bg-medical.jpg")
    if os.path.exists(header_img_path):
        try:
            img = Image(header_img_path, width=520, height=80)
            story.append(img)
            story.append(Spacer(1, 18))
        except:
            pass

    # --------------------------------------
    # TITLE
    # --------------------------------------
    story.append(Paragraph("MedVision AI – Prescription Report", title_style))
    story.append(Spacer(1, 12))

    # --------------------------------------
    # EXTRACTED TEXT
    # --------------------------------------
    story.append(Paragraph("<b>Extracted Text</b>", heading_style))
    safe_text = text.replace("\n", "<br/>")
    story.append(Paragraph(safe_text, normal))
    story.append(Spacer(1, 20))

    # --------------------------------------
    # MEDICINE DETAILS
    # --------------------------------------
    story.append(Paragraph("<b>Detected Medicines</b>", heading_style))

    for med, d in meds.items():

        data = [
            ["Field", "Details"],
            ["Name", d.get("generic_name", "N/A")],
            ["Usage", d.get("usage", "N/A")],
            ["Side Effects", d.get("side_effects", "N/A")],
            ["Warnings", d.get("warnings", "N/A")],
            ["Pediatric Dose", d.get("dose", "N/A")],
        ]

        table = Table(data, colWidths=[120, 360])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0d6efd")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (0, 0), (-1, -1), "LEFT"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.grey),
            ("BOX", (0, 0), (-1, -1), 0.5, colors.grey),
        ]))

        story.append(table)
        story.append(Spacer(1, 18))

    # --------------------------------------
    # DRUG INTERACTIONS
    # --------------------------------------
    story.append(Paragraph("<b>Drug Interactions</b>", heading_style))

    severity_colors = {
        "low": colors.HexColor("#198754"),
        "medium": colors.HexColor("#c58f00"),
        "high": colors.HexColor("#dc3545"),
    }

    if ints:
        for i in ints:
            sev = i["severity"].lower()
            color = severity_colors.get(sev, colors.black)

            story.append(Paragraph(
                f"<font color='{color.hexval}'><b>{i['meds']} (Severity: {sev.upper()})</b></font>",
                normal
            ))
            story.append(Paragraph(i["message"], normal))
            story.append(Spacer(1, 12))
    else:
        story.append(Paragraph("No harmful interactions detected.", normal))

    doc.build(story)
    return pdf_path
