# Security Installation Toolkit — Installation Report Generator

A small command-line Python prototype that collects customer, installation,
camera, equipment, and network details and exports a formatted PDF report.

## Requirements

- Python 3.10 or newer
- ReportLab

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

Generated reports are saved in:

```text
output/reports/
```

## Notes

- This prototype does not use a database.
- Information is collected interactively each time the program runs.
- Photo attachments and saved drafts are not included yet.
- Review all entered information before generating a report.
