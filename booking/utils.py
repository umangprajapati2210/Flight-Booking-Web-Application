import io
import json
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

def generate_ticket_pdf(booking, passengers, leg='outbound'):
    """
    Generates a professional PDF ticket receipt for a specific leg of the journey.
    """
    buffer = io.BytesIO()
    
    # Create the PDF object using ReportLab
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=18)
    elements = []
    styles = getSampleStyleSheet()

    # 1. Parse flight details (handling JSON stored as string or dict)
    fd_all = booking.flight_details
    if isinstance(fd_all, str):
        fd_all = json.loads(fd_all)
    
    # Retrieve data for the specific leg requested (outbound or inbound)
    fd = fd_all.get(leg)
    if not fd:
        return None

    # 2. Add Header/Title
    title_style = ParagraphStyle(
        'MainTitle',
        parent=styles['Heading1'],
        alignment=1,
        textColor=colors.HexColor("#0d6efd"),
        fontSize=24,
        spaceAfter=20
    )
    elements.append(Paragraph(f"ELECTRONIC TICKET: {leg.upper()}", title_style))
    
    # 3. PNR and Status Info
    info_style = styles['Normal']
    elements.append(Paragraph(f"<b>PNR Number:</b> {booking.pnr_number}", info_style))
    elements.append(Paragraph(f"<b>Booking Status:</b> {booking.get_status_display()}", info_style))
    elements.append(Spacer(1, 15))

    # 4. Flight Details Table
    flight_data = [
        ["Airline", "Flight No.", "Origin", "Destination"],
        [fd.get('airline_name'), fd.get('flight_number'), fd.get('departure_airport'), fd.get('arrival_airport')],
        ["Date", "Time", "Class", ""]
    ]
    
    # Format time display
    full_time = fd.get('departure_time', 'TBA')
    time_only = full_time[11:16] if 'T' in full_time else full_time
    date_only = full_time[:10] if 'T' in full_time else "TBA"
    
    flight_data[2][0] = date_only
    flight_data[2][1] = time_only
    flight_data[2][2] = booking.get_cabin_class_display()

    t = Table(flight_data, colWidths=[130, 130, 130, 130])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor("#0d6efd")),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 20))

    # 5. Passenger List Table
    elements.append(Paragraph("<b>PASSENGER DETAILS</b>", styles['Heading3']))
    elements.append(Spacer(1, 5))
    
    p_data = [["Name", "Age", "Seat Number"]]
    for p in passengers:
        p_data.append([f"{p.first_name} {p.last_name}", str(p.age), p.seat or "Auto-assigned"])
    
    pt = Table(p_data, colWidths=[240, 100, 180])
    pt.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#0d6efd")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(pt)

    # 6. Build and Return
    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()

def assign_seats_near_each_other(booking):
    """
    Logic to assign seats for all passengers in a single booking.
    """
    passengers = booking.passengers.all()
    row_num = 12 # Starting row
    seats = ['A', 'B', 'C', 'D', 'E', 'F']
    
    for i, passenger in enumerate(passengers):
        if not passenger.seat:
            passenger.seat = f"{row_num}{seats[i % 6]}"
            passenger.save()