from datetime import date, datetime
from pathlib import Path
import re
import json

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_ROOT / "output" / "reports"


def ask(prompt, required=False, default=None):
    """Prompt until a required value is provided; optionally show a default."""
    while True:
        suffix = f" [{default}]" if default else ""
        value = input(f"{prompt}{suffix}: ").strip()
        if not value and default is not None:
            return default
        if value or not required:
            return value
        print("This field is required. Please enter a value.")


def ask_date():
    while True:
        value = ask("Installation date (YYYY-MM-DD)", default=date.today().isoformat())
        try:
            return datetime.strptime(value, "%Y-%m-%d").date().isoformat()
        except ValueError:
            print("Please use YYYY-MM-DD, for example 2026-12-10.")


def collect_repeating_items(title, fields):
    """Collect zero or more records, each represented as a dictionary."""
    records = []
    print(f"\n--- {title} ---")
    while True:
        if records:
            more = ask("Add another entry? (y/n)", default="n").lower()
            if more not in ("y", "yes"):
                break
        else:
            more = ask("Add an entry? (y/n)", default="y").lower()
            if more not in ("y", "yes"):
                break

        record = {}
        for field in fields:
            record[field] = ask(field, required=(field in fields[:1]))
        records.append(record)
        print(f"Added. Total {title.lower()}: {len(records)}")
    return records


def collect_multiline_notes():
    print("\nEnter installation notes one line at a time.")
    print("Press Enter on an empty line when finished.")
    lines = []
    while True:
        line = input("> ").rstrip()
        if not line:
            break
        lines.append(line)
    return "\n".join(lines)


def safe_filename(value):
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", value.strip()).strip("_")
    return cleaned or "installation"


def collect_report_data():
    print("\nCUSTOMER INFORMATION")
    customer = {
        "name": ask("Customer name", required=True),
        "address": ask("Installation address", required=True),
        "phone": ask("Phone number"),
        "email": ask("Email address"),
    }

    print("\nINSTALLATION INFORMATION")
    installation = {
        "job_number": ask("Job / work order number", required=True),
        "date": ask_date(),
        "technician": ask("Technician name", required=True),
        "status": ask("Job status", default="Completed"),
    }

    cameras = collect_repeating_items(
        "Cameras",
        ["Camera model", "Serial number", "Installation location"]
    )

    equipment = collect_repeating_items(
        "Other equipment",
        ["Equipment type", "Manufacturer / model", "Serial number", "Quantity"]
    )

    print("\nNETWORK INFORMATION (optional)")
    network = {
        "router": ask("Router / gateway IP"),
        "subnet": ask("Subnet mask or CIDR"),
        "nvr_ip": ask("NVR IP address"),
        "dns": ask("DNS server"),
        "notes": ask("Other network details"),
        "plan_name": "",
        "network_address": "",
        "broadcast_address": "",
        "devices": [],
    }

    latest_plan = PROJECT_ROOT / "output" / "network_plans" / "latest_network_plan.json"
    if latest_plan.exists():
        if ask("Import the latest Network Planner device list? (y/n)", default="n").lower() in ("y", "yes"):
            try:
                plan_data = json.loads(latest_plan.read_text(encoding="utf-8"))
                network["plan_name"] = plan_data.get("plan_name", "")
                network["network_address"] = plan_data.get("network_address", "")
                network["broadcast_address"] = plan_data.get("broadcast_address", "")
                network["devices"] = plan_data.get("devices", [])
                network["subnet"] = network["subnet"] or plan_data.get("subnet_mask", "")
                network["router"] = network["router"] or next(
                    (d.get("ip_address", "") for d in network["devices"] if d.get("device_type", "").lower() == "router"), ""
                )
                network["nvr_ip"] = network["nvr_ip"] or next(
                    (d.get("ip_address", "") for d in network["devices"] if d.get("device_type", "").lower() == "nvr"), ""
                )
                network["dns"] = network["dns"] or plan_data.get("dns_server", "")
                print(f"Imported {len(network['devices'])} device entries from '{network['plan_name']}'.")
            except (OSError, json.JSONDecodeError, TypeError) as exc:
                print(f"Could not import the saved network plan: {exc}")

    print("\nINSTALLATION NOTES")
    notes = collect_multiline_notes()

    return {
        "customer": customer,
        "installation": installation,
        "cameras": cameras,
        "equipment": equipment,
        "network": network,
        "notes": notes,
    }


def make_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=23,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17365D"),
        spaceAfter=5,
    ))
    styles.add(ParagraphStyle(
        name="SectionHeadingCustom",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#17365D"),
        spaceBefore=12,
        spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        name="SmallCell",
        parent=styles["BodyText"],
        fontSize=8,
        leading=10,
        spaceAfter=0,
    ))
    styles.add(ParagraphStyle(
        name="SmallCellBold",
        parent=styles["BodyText"],
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=10,
        spaceAfter=0,
    ))
    return styles


def clean(value):
    """Escape user-entered text before placing it in ReportLab Paragraphs."""
    from xml.sax.saxutils import escape
    return escape(str(value or "")).replace("\n", "<br/>")


def section_table(rows, styles, col_widths=None):
    data = []
    for label, value in rows:
        data.append([
            Paragraph(clean(label), styles["SmallCellBold"]),
            Paragraph(clean(value) or "—", styles["SmallCell"])
        ])
    table = Table(data, colWidths=col_widths or [1.65 * inch, 4.95 * inch])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAF0F6")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C8D2DC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return table


def list_table(headers, records, styles, widths):
    header = [Paragraph(clean(h), styles["SmallCellBold"]) for h in headers]
    data = [header]
    for record in records:
        data.append([Paragraph(clean(record.get(h, "")) or "—", styles["SmallCell"])
                     for h in headers])
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9E5F2")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C8D2DC")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return table


def draw_page(canvas, doc):
    canvas.saveState()
    width, height = letter
    canvas.setStrokeColor(colors.HexColor("#C8D2DC"))
    canvas.line(0.65 * inch, 0.55 * inch, width - 0.65 * inch, 0.55 * inch)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#667085"))
    canvas.drawString(0.65 * inch, 0.38 * inch, "Security Installation Report")
    canvas.drawRightString(width - 0.65 * inch, 0.38 * inch, f"Page {doc.page}")
    canvas.restoreState()


def generate_pdf(data):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    job = safe_filename(data["installation"]["job_number"])
    customer = safe_filename(data["customer"]["name"])
    output_path = OUTPUT_DIR / f"{job}_{customer}_installation_report.pdf"

    styles = make_styles()
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.8 * inch,
        title=f"Installation Report - {data['installation']['job_number']}",
        author="Security Installation Toolkit",
    )

    story = [
        Paragraph("INSTALLATION REPORT", styles["ReportTitle"]),
        Paragraph(
            f"Job / Work Order: {clean(data['installation']['job_number'])}",
            styles["Heading3"]
        ),
        Spacer(1, 8),
        Paragraph("Customer Information", styles["SectionHeadingCustom"]),
        section_table([
            ("Customer", data["customer"]["name"]),
            ("Address", data["customer"]["address"]),
            ("Phone", data["customer"]["phone"]),
            ("Email", data["customer"]["email"]),
        ], styles),
        Paragraph("Installation Details", styles["SectionHeadingCustom"]),
        section_table([
            ("Installation date", data["installation"]["date"]),
            ("Technician", data["installation"]["technician"]),
            ("Job status", data["installation"]["status"]),
        ], styles),
    ]

    story.append(Paragraph("Camera Inventory", styles["SectionHeadingCustom"]))
    if data["cameras"]:
        story.append(list_table(
            ["Camera model", "Serial number", "Installation location"],
            data["cameras"], styles,
            [2.0 * inch, 1.8 * inch, 2.8 * inch]
        ))
    else:
        story.append(Paragraph("No cameras recorded.", styles["BodyText"]))

    story.append(Paragraph("Other Equipment", styles["SectionHeadingCustom"]))
    if data["equipment"]:
        story.append(list_table(
            ["Equipment type", "Manufacturer / model", "Serial number", "Quantity"],
            data["equipment"], styles,
            [1.35 * inch, 2.0 * inch, 1.8 * inch, 1.0 * inch]
        ))
    else:
        story.append(Paragraph("No additional equipment recorded.", styles["BodyText"]))

    story.append(Paragraph("Network Configuration", styles["SectionHeadingCustom"]))
    story.append(section_table([
        ("Router / gateway", data["network"]["router"]),
        ("Subnet mask / CIDR", data["network"]["subnet"]),
        ("Network address", data["network"].get("network_address", "")),
        ("Broadcast address", data["network"].get("broadcast_address", "")),
        ("NVR IP address", data["network"]["nvr_ip"]),
        ("DNS server", data["network"]["dns"]),
        ("Other details", data["network"]["notes"]),
    ], styles))

    if data["network"].get("devices"):
        story.append(Paragraph("Network Device Addressing", styles["SectionHeadingCustom"]))
        if data["network"].get("plan_name"):
            story.append(Paragraph(f"Imported plan: {clean(data['network']['plan_name'])}", styles["SmallCell"]))
            story.append(Spacer(1, 4))
        network_rows = [
            {
                "Device type": device.get("device_type", ""),
                "Device name": device.get("device_name", ""),
                "IP address": device.get("ip_address", ""),
            }
            for device in data["network"]["devices"]
        ]
        story.append(list_table(
            ["Device type", "Device name", "IP address"],
            network_rows, styles,
            [1.55 * inch, 2.65 * inch, 2.0 * inch]
        ))

    story.append(Paragraph("Installation Notes", styles["SectionHeadingCustom"]))
    notes = clean(data["notes"]) if data["notes"] else "No installation notes provided."
    story.append(Paragraph(notes, styles["BodyText"]))
    story.extend([
        Spacer(1, 28),
        Paragraph("Technician Sign-off", styles["SectionHeadingCustom"]),
        Spacer(1, 18),
        Table(
            [["Technician signature: ______________________________",
              "Date: __________________"]],
            colWidths=[3.8 * inch, 2.8 * inch],
            style=TableStyle([
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
            ])
        )
    ])

    doc.build(story, onFirstPage=draw_page, onLaterPages=draw_page)
    return output_path


def run_report_generator():
    print("\nThis program creates a PDF installation report.")
    print("Your answers are used for this report only; no database is used.\n")

    data = collect_report_data()

    print("\n--- REVIEW ---")
    print(f"Customer: {data['customer']['name']}")
    print(f"Job number: {data['installation']['job_number']}")
    print(f"Cameras: {len(data['cameras'])}")
    print(f"Other equipment entries: {len(data['equipment'])}")

    confirm = ask("\nGenerate this PDF? (y/n)", default="y").lower()
    if confirm not in ("y", "yes"):
        print("Report cancelled. No PDF was generated.")
        return

    try:
        path = generate_pdf(data)
        print("\nReport generated successfully:")
        print(path)
    except Exception as exc:
        print(f"\nCould not generate the PDF: {exc}")
        print("Check that ReportLab is installed and that the output folder is writable.")
