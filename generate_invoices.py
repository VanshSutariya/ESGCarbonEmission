"""
generate_invoices.py — Synthetic B2B Invoice Generator
Creates 6 realistic PDF invoices covering different NAICS categories.
Run once: python generate_invoices.py
Output  : data/sample_invoices/ (6 PDF files)
"""

import os
from datetime import date, timedelta
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer, HRFlowable
)

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "data", "sample_invoices")

INVOICES = [
    {
        "filename":   "invoice_001_cloud_services.pdf",
        "vendor":     "Nexus Cloud Technologies Inc.",
        "inv_num":    "INV-2025-1001",
        "inv_date":   date(2025, 10, 15),
        "bill_to":    "Acme Corporation\n350 Fifth Avenue, New York, NY 10118",
        "line_items": [
            ("AWS EC2 Reserved Instance – m5.2xlarge (Q4)",  2, 612.00),
            ("Cloud Storage – S3 Standard 50TB/month",        1, 230.00),
            ("Data Transfer Outbound – 15TB",                 1, 135.00),
            ("Managed Kubernetes Service – 3 nodes",          1, 450.00),
        ],
    },
    {
        "filename":   "invoice_002_office_supplies.pdf",
        "vendor":     "Staples Business Advantage",
        "inv_num":    "INV-2025-1002",
        "inv_date":   date(2025, 10, 27),
        "bill_to":    "Bright Innovations LLC\n1200 Market Street, Philadelphia, PA 19103",
        "line_items": [
            ("Copy paper – A4 80gsm, case of 10 reams (500-ct)", 5,  68.50),
            ("Printer cartridge – HP 950XL black",               3,  34.99),
            ("Whiteboard markers – set of 8 colours",            4,  12.75),
            ("Manila folders – box of 100",                      2,  22.40),
            ("Ballpoint pens – box of 50, blue ink",             3,  14.99),
        ],
    },
    {
        "filename":   "invoice_003_consulting.pdf",
        "vendor":     "Meridian Strategy Partners LLP",
        "inv_num":    "INV-2025-1003",
        "inv_date":   date(2025, 11, 8),
        "bill_to":    "TechVenture Group\n101 Innovation Drive, San Francisco, CA 94105",
        "line_items": [
            ("Strategic operations consulting – Q4 retainer",      1, 12500.00),
            ("Supply chain process review – 40 hrs @ $250/hr",     1, 10000.00),
            ("Board presentation deck preparation",                 1,  2500.00),
        ],
    },
    {
        "filename":   "invoice_004_logistics.pdf",
        "vendor":     "Swift Freight Solutions LLC",
        "inv_num":    "INV-2025-1004",
        "inv_date":   date(2025, 11, 20),
        "bill_to":    "Horizon Manufacturing Co.\n4500 Industrial Blvd, Detroit, MI 48201",
        "line_items": [
            ("FedEx Priority Overnight – 12 shipments",        12,   48.75),
            ("LTL Freight – Los Angeles to Chicago, 850 lbs",   1, 1240.00),
            ("Warehouse storage – 200 pallets/month",           1, 3600.00),
            ("Fuel surcharge – October",                         1,  185.00),
        ],
    },
    {
        "filename":   "invoice_005_utilities.pdf",
        "vendor":     "Pacific Gas & Electric – Commercial",
        "inv_num":    "INV-2025-1005",
        "inv_date":   date(2025, 12, 2),
        "bill_to":    "Westside Properties Inc.\n800 Corporate Center Dr, Los Angeles, CA 90017",
        "line_items": [
            ("Electricity – commercial usage 18,450 kWh",    1, 2214.00),
            ("Natural gas – heating 2,100 therms",           1, 1890.00),
            ("Demand charge – peak 85 kW",                   1,  680.00),
            ("Water & sewer – 45,000 gallons",               1,  320.00),
        ],
    },
    {
        "filename":   "invoice_006_marketing.pdf",
        "vendor":     "Bright Pixel Creative Studio",
        "inv_num":    "INV-2025-1006",
        "inv_date":   date(2025, 12, 14),
        "bill_to":    "GreenLeaf Brands Ltd.\n222 Brand Avenue, Austin, TX 78701",
        "line_items": [
            ("Brand identity redesign – logo & brand guidelines",  1, 8500.00),
            ("Social media campaign design – 20 assets",           1, 3200.00),
            ("Annual report layout & print-ready files",           1, 4100.00),
            ("Website UI mockups – 12 screens",                    1, 5400.00),
        ],
    },
]

BLUE  = colors.HexColor("#1a3a5c")
LGRAY = colors.HexColor("#f7f9fc")
MGRAY = colors.HexColor("#cccccc")
DGRAY = colors.HexColor("#666666")


def _styles():
    return {
        "vendor": ParagraphStyle("V", fontSize=20, fontName="Helvetica-Bold",
                                 textColor=BLUE),
        "inv_hdr": ParagraphStyle("IH", fontSize=18, fontName="Helvetica-Bold",
                                   textColor=BLUE, alignment=TA_RIGHT),
        "body":    ParagraphStyle("B", fontSize=9, leading=14),
        "right":   ParagraphStyle("R", fontSize=9, leading=14, alignment=TA_RIGHT),
        "small":   ParagraphStyle("S", fontSize=8, textColor=DGRAY),
    }


def _build_invoice(inv: dict) -> str:
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    path = os.path.join(OUTPUT_DIR, inv["filename"])
    doc  = SimpleDocTemplate(path, pagesize=letter,
                              rightMargin=.75*inch, leftMargin=.75*inch,
                              topMargin=.75*inch, bottomMargin=.75*inch)
    s    = _styles()
    story = []

    # Header
    hdr = Table([[
        Paragraph(inv["vendor"], s["vendor"]),
        Paragraph(f"<b>INVOICE</b><br/>{inv['inv_num']}", s["inv_hdr"]),
    ]], colWidths=[4*inch, 2.75*inch])
    hdr.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP")]))
    story += [hdr, HRFlowable(width="100%", thickness=2, color=BLUE),
              Spacer(1, .15*inch)]

    # Bill To / Meta
    due = inv["inv_date"] + timedelta(days=30)
    meta = Table([[
        Paragraph(f"<b>Bill To:</b><br/>{inv['bill_to'].replace(chr(10),'<br/>')}", s["body"]),
        Paragraph(
            f"<b>Invoice Date:</b> {inv['inv_date'].strftime('%B %d, %Y')}<br/>"
            f"<b>Due Date:</b> {due.strftime('%B %d, %Y')}<br/>"
            f"<b>Payment Terms:</b> Net 30", s["right"]),
    ]], colWidths=[4*inch, 2.75*inch])
    meta.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),
                               ("BOTTOMPADDING",(0,0),(-1,-1),14)]))
    story.append(meta)

    # Line items table
    rows = [["Description", "Qty", "Unit Price", "Amount"]]
    subtotal = 0.0
    for desc, qty, up in inv["line_items"]:
        amt = qty * up
        subtotal += amt
        rows.append([desc, str(qty), f"${up:,.2f}", f"${amt:,.2f}"])

    tax   = round(subtotal * 0.0875, 2)
    total = round(subtotal + tax, 2)

    tbl = Table(rows, colWidths=[3.5*inch, .6*inch, 1.1*inch, 1.5*inch])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),BLUE), ("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"), ("FONTSIZE",(0,0),(-1,0),9),
        ("ALIGN",(1,0),(-1,-1),"RIGHT"),
        ("TOPPADDING",(0,0),(-1,0),8), ("BOTTOMPADDING",(0,0),(-1,0),8),
        ("FONTSIZE",(0,1),(-1,-1),8.5),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[LGRAY, colors.white]),
        ("TOPPADDING",(0,1),(-1,-1),6), ("BOTTOMPADDING",(0,1),(-1,-1),6),
        ("LEFTPADDING",(0,0),(0,-1),8),
        ("BOX",(0,0),(-1,-1),.5,MGRAY),
        ("LINEBELOW",(0,0),(-1,0),.5,BLUE),
    ]))
    story += [tbl, Spacer(1, .12*inch)]

    # Totals
    totals = Table([
        ["", "Subtotal:",    f"${subtotal:,.2f}"],
        ["", "Tax (8.75%):", f"${tax:,.2f}"],
        ["", "TOTAL DUE:",   f"${total:,.2f}"],
    ], colWidths=[4*inch, 1.5*inch, 1.25*inch])
    totals.setStyle(TableStyle([
        ("ALIGN",(1,0),(-1,-1),"RIGHT"), ("FONTSIZE",(0,0),(-1,-1),9),
        ("FONTNAME",(0,2),(-1,2),"Helvetica-Bold"), ("FONTSIZE",(0,2),(-1,2),11),
        ("TEXTCOLOR",(0,2),(-1,2),BLUE),
        ("LINEABOVE",(1,2),(-1,2),1.5,BLUE),
        ("TOPPADDING",(0,0),(-1,-1),4), ("BOTTOMPADDING",(0,0),(-1,-1),4),
    ]))
    story += [totals, Spacer(1,.3*inch),
              HRFlowable(width="100%", thickness=.5, color=MGRAY),
              Spacer(1,.05*inch),
              Paragraph("Thank you for your business. Please remit within 30 days.", s["small"])]

    doc.build(story)
    return path


def main():
    print("Generating 6 sample invoices...\n")
    for inv in INVOICES:
        path = _build_invoice(inv)
        print(f"  ✅  {inv['filename']}")
    print(f"\nSaved to: {OUTPUT_DIR}")
    print("Run  →  python3 web_app.py  to start the demo.")


if __name__ == "__main__":
    main()
