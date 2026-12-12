# Security Installation Toolkit

A standalone command-line Python prototype with two modules:

1. **Installation Report Generator** — collects customer, job, equipment, and network details and generates a PDF.
2. **IP Network Planner** — calculates IPv4 subnet details, suggests device addresses, checks for duplicate/out-of-subnet assignments, and exports CSV and JSON files.

## Requirements

- Python 3.10 or newer
- ReportLab (for PDF reports)

## Setup

From the `SecurityInstallationToolkit` folder:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Windows Command Prompt:

```bat
.venv\Scripts\activate.bat
```

Linux / macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

Choose `1` for the Installation Report Generator, `2` for the IP Network Planner, or `0` to exit.

## Output folders

- PDF reports: `output/reports/`
- Network plan CSV and JSON files: `output/network_plans/`
- The most recently exported network plan is also saved as `output/network_plans/latest_network_plan.json`. The report generator can optionally import this plan and include its device/IP table in the PDF.

## Notes and limitations

- No database or web server is used; outputs CSV/JSON format files to be added to an existing database instead.
- The planner currently supports IPv4 only.
- IP addresses are suggestions for documentation; the program does not configure routers, NVRs, cameras, or DHCP reservations.
- Confirm the customer's existing network and address assignments before using a proposed plan.
- Data entered into command line p rompts is not saved as a draft. Exported reports and plans are saved as local files.
