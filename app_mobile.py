import streamlit as st
import pandas as pd
from streamlit_gps_location import gps_location_button
from datetime import date
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, HRFlowable, Table, TableStyle
)
from PIL import Image as PILImage
import io

st.set_page_config(page_title="Field Report", layout="centered")

st.title("Field Scientist Reporter")
st.caption("Document your discoveries in the field and generate a professional PDF report.")

st.header("1. Researcher Information")
researcher_name = st.text_input("Researcher name *", placeholder="e.g. Nursultan Nazarbayev")
discovery_title = st.text_input("Title of the discovery *", placeholder="e.g. Flower")
description = st.text_area("Observations / Notes *", placeholder="Describe what you found", height=120)

st.header("2. GPS Location")
location_data = gps_location_button(buttonText="Capture my location")

latitude, longitude = None, None

if location_data is not None:
    latitude = location_data.get("latitude")
    longitude = location_data.get("longitude")
    if latitude is not None and longitude is not None:
        st.success(f"Location captured: Lat {latitude:.5f}, Lon {longitude:.5f}")
        map_df = pd.DataFrame({"lat": [latitude], "lon": [longitude]})
        st.map(map_df)
    else:
        st.warning("Location captured but coordinates are missing.")
else:
    st.info("Press the button above to capture your GPS coordinates, or enter them manually below.")

with st.expander("Enter coordinates manually (optional)"):
    col1, col2 = st.columns(2)
    manual_lat = col1.number_input("Latitude", value=0.0, format="%.5f", step=0.00001)
    manual_lon = col2.number_input("Longitude", value=0.0, format="%.5f", step=0.00001)
    if manual_lat != 0.0 or manual_lon != 0.0:
        latitude, longitude = manual_lat, manual_lon
        map_df = pd.DataFrame({"lat": [latitude], "lon": [longitude]})
        st.map(map_df)

st.header("3. Visual Evidence")
photo = st.camera_input("Take a photo") or st.file_uploader(
    "...or upload an image", type=["jpg", "jpeg", "png"]
)

if photo:
    st.image(photo, caption="Evidence photo", use_column_width=True)

st.header("4. Generate Report")

def build_pdf(name, title, notes, lat, lon, photo_bytes):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=1.5 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    forest_green = colors.HexColor("#2d6a2d")
    dark_text = colors.HexColor("#1a1a1a")

    title_style = ParagraphStyle(
        "ReportTitle",
        fontSize=16,
        textColor=colors.white,
        alignment=1,
        fontName="Helvetica-Bold",
        spaceAfter=0,
    )
    label_style = ParagraphStyle(
        "Label",
        fontSize=10,
        textColor=dark_text,
        fontName="Helvetica-Bold",
    )
    value_style = ParagraphStyle(
        "Value",
        fontSize=10,
        textColor=dark_text,
        fontName="Helvetica",
        spaceAfter=6,
    )
    section_style = ParagraphStyle(
        "Section",
        fontSize=11,
        textColor=forest_green,
        fontName="Helvetica-Bold",
        spaceBefore=10,
        spaceAfter=4,
    )

    story = []

    header_table = Table(
        [[Paragraph("FIELD REPORT", title_style)]],
        colWidths=[doc.width],
    )
    header_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, -1), forest_green),
        ("TOPPADDING",    (0, 0), (-1, -1), 14),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
        ("LEFTPADDING",   (0, 0), (-1, -1), 12),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 12),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 0.5 * cm))

    report_date = date.today().strftime("%d/%m/%Y")
    coord_text = (
        f"Lat {lat:.5f}, Lon {lon:.5f}" if lat is not None and lon is not None
        else "Not captured"
    )

    meta_data = [
        [
            Paragraph(f"<b>Researcher:</b> {name}", value_style),
            Paragraph(f"<b>Date:</b> {report_date}", value_style),
        ],
        [
            Paragraph(f"<b>Coordinates:</b> {coord_text}", value_style),
            Paragraph("", value_style),
        ],
    ]
    meta_table = Table(meta_data, colWidths=[doc.width * 0.6, doc.width * 0.4])
    meta_table.setStyle(TableStyle([
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING",   (0, 0), (-1, -1), 0),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 0),
    ]))
    story.append(meta_table)
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey, spaceAfter=8))

    story.append(Paragraph(f"Finding: {title}", section_style))
    story.append(Paragraph("Observations:", label_style))
    story.append(Paragraph(notes, value_style))
    story.append(Spacer(1, 0.4 * cm))

    if photo_bytes:
        try:
            pil_img = PILImage.open(io.BytesIO(photo_bytes))
            max_w_px = 800
            if pil_img.width > max_w_px:
                ratio = max_w_px / pil_img.width
                pil_img = pil_img.resize(
                    (max_w_px, int(pil_img.height * ratio)), PILImage.LANCZOS
                )
            img_buffer = io.BytesIO()
            pil_img.save(img_buffer, format="JPEG", quality=85)
            img_buffer.seek(0)
            max_w_pt = doc.width * 0.55
            aspect = pil_img.height / pil_img.width
            rl_img = RLImage(img_buffer, width=max_w_pt, height=max_w_pt * aspect)
            story.append(rl_img)
        except Exception as e:
            story.append(Paragraph(f"(Photo could not be embedded: {e})", value_style))

    doc.build(story)
    buffer.seek(0)
    return buffer


def validate():
    errors = []
    if not researcher_name.strip():
        errors.append("Researcher name is required.")
    if not discovery_title.strip():
        errors.append("Title of the discovery is required.")
    if not description.strip():
        errors.append("Observations / Notes are required.")
    return errors


if st.button("Generate PDF Report", use_container_width=True, type="primary"):
    errors = validate()
    if errors:
        for e in errors:
            st.error(e)
    else:
        photo_bytes = photo.getvalue() if photo else None
        with st.spinner("Generating your field report..."):
            try:
                pdf_buffer = build_pdf(
                    researcher_name, discovery_title, description,
                    latitude, longitude, photo_bytes
                )
                st.success("Report generated successfully!")
                st.download_button(
                    label="Download Field Report PDF",
                    data=pdf_buffer,
                    file_name=f"field_report_{researcher_name.replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            except Exception as e:
                st.error(f"Could not generate PDF: {e}")