# Nursing Handoff Information Loss Detector

Automatically detects information loss points in SBAR nursing handoff records, flags "vanishing signals" (mentioned in the previous shift but disappeared in the next shift without reasonable explanation), generates alert reports, and helps the nursing department improve handoff quality and patient safety.

## Project Background

Nursing handoff is a critical环节 of hospital safety. The SBAR (Situation-Background-Assessment-Recommendation) handoff model has been widely adopted, but in practice, information loss in the handoff chain often occurs — symptoms or abnormalities mentioned in the previous shift are not followed up in the next shift without reasonable explanation.

This tool automatically analyzes SBAR handoff record chains, detects "vanishing signals," and helps nursing managers identify handoff quality risks.

## Features

- **SBAR Four-Field Parsing**: Automatically parses Situation/Background/Assessment/Recommendation
- **Clinical Information Point Extraction**: Extracts symptoms, signs, diagnoses, and interventions from each field
- **Information Timeline Tracking**: Constructs timelines for each information point across the handoff chain
- **Loss Detection Engine**: Determines whether information has been "lost" (disappeared without reasonable explanation)
- **CLI + HTML Dual Output Mode**: Terminal summary + visual report
- **Department Heatmap**: Department × loss type distribution at a glance
- **Excel/JSON Multi-Format Export**: Facilitates secondary analysis and reporting

## Installation

```bash
pip install -r requirements.txt
```

## Quick Demo

### Windows Users

Double-click `demo.bat` or run in command line:

```bash
demo.bat
```

### Cross-Platform Demo Script

```bash
python scripts/run_demo.py
python scripts/run_demo.py --verbose   # Show detailed output
python scripts/run_demo.py --no-report # Skip HTML report
```

The demo script automatically:
1. Runs terminal analysis (verbose mode)
2. Generates HTML visual report `demo_report.html`
3. Exports JSON results `demo_result.json`

## Usage

### Analyze a Single File

```bash
python -m src.cli analyze data/sample_handoffs.csv --verbose
```

### Generate HTML Report

```bash
python -m src.cli report data/sample_handoffs.csv --output report.html
```

### Export JSON Results

```bash
python -m src.cli analyze data/sample_handoffs.csv --export-json output.json
```

### Use Custom Configuration

```bash
python -m src.cli analyze data/sample_handoffs.csv --config config/my_config.yaml
```

## Input File Format

### CSV Format

| Field | Description |
|-------|-------------|
| PatientID | Patient ID |
| Datetime | Handoff datetime |
| Dept | Department |
| Nurse | Nurse name |
| Role | Role (S/B/A/R) |
| Situation | Situation field content |
| Background | Background field content |
| Assessment | Assessment field content |
| Recommendation | Recommendation field content |
| PrecedingSignal | Key information mentioned in preceding shift |

### JSON Format

```json
{
  "patient_id": "P001",
  "datetime": "2024-01-15 08:00",
  "dept": "Cardiology",
  "nurse": "Zhang San",
  "role": "S",
  "situation": "Male patient, 65 years old, chief complaint of chest tightness and shortness of breath",
  "background": "3 years of hypertension history, denies diabetes",
  "assessment": "BP 150/95, HR 88, regular rhythm",
  "recommendation": "Continue blood pressure monitoring, pay attention to fluid balance"
}
```

## Output Description

### Terminal Output

- Total number of lost information points
- Department distribution statistics
- Severity classification (INFO/WARNING/CRITICAL)
- Patient-level loss details

### HTML Report

- Summary cards (total losses, number of departments, severity distribution)
- Patient-level loss details table
- Department × loss type heatmap
- Vanishing signal timeline

## Typical Output Examples

### Terminal Output Example (--verbose mode)

```
$ python -m src.cli analyze data/sample_handoffs.csv --verbose

========================================
  Nursing Handoff Information Loss Report
========================================

【Summary Statistics】
Total handoff records: 13
Patients involved: 5
Departments involved: 4
Information loss detected: 3 instances
  - CRITICAL: 1
  - WARNING: 2

【Department Distribution】
Cardiology: 1 loss
Respiratory: 1 loss
Neurology: 1 loss

========================================
【Patient P001 - Cardiology】 Loss Details
========================================
[CRITICAL] Fever 38.1°C with cough
  - First appeared: 07:30 Responsible Nurse Zhang Li
  - Disappeared: 14:00 Responsible Nurse Li Min
  - Possible reason: Not mentioned, possibly missed in handoff

[WARNING] Chest tightness worsened
  - First appeared: 14:00 Responsible Nurse Li Min
  - Disappeared: 20:30 Responsible Nurse Wang Fang
  - Possible reason: Inconsistent symptom description (worsened in morning vs. relieved later)

========================================
【Patient P002 - Respiratory】 Loss Details
========================================
[WARNING] SpO2 88%
  - First appeared: 08:00 Responsible Nurse Liu Yang
  - Disappeared: 14:30 Responsible Nurse Chen Jing
  - Possible reason: Subsequent SpO2 95% covered, but did not clarify whether 88% was corrected
```

### HTML Report Example

The HTML report contains the following visual content:

**1. Summary Cards Area**
```
┌─────────────────────────────────────┐
│  Total Losses  Departments  Severity │
│      3            4         1/2/0   │
│  (CRIT/WARN/INFO)                  │
└─────────────────────────────────────┘
```

**2. Department × Loss Type Heatmap**
```
          Complete   Partial   Handling
          Disappear  Disappear  Anomaly
Cardiology   ██        ░░        ░░
Respiratory  ░░        ██        ░░
Neurology    ██        ░░        ░░
Gastroenterology  ░░        ░░        ░░
Nephrology   ░░        ░░        ░░

(Color intensity indicates quantity: light yellow → dark red)
```

**3. Vanishing Signal Timeline (Example: Patient P001)**
```
07:30 S→B→A→R [Zhang Li] ─── ●Fever 38.1°C ●Chest tightness & palpitations
14:00 S→B→A→R [Li Min]   ─── ●Chest tightness worsened ─── ●Vanished (Fever)
20:30 S→B→A→R [Wang Fang] ─── ●Chest tightness relieved

          ↑                          ↑
       Fever vanishing point    Inconsistent chest tightness description
```

**4. Patient-Level Loss Details Table**
| Patient | Dept | Lost Information | Severity | First Appeared | Disappeared | Possible Reason |
|---------|------|------------------|----------|----------------|-------------|-----------------|
| P001 | Cardiology | Fever 38.1°C with cough | CRITICAL | 07:30 | 14:00 | Not mentioned |
| P001 | Cardiology | Chest tightness worsened | WARNING | 14:00 | 20:30 | Inconsistent description |
| P002 | Respiratory | SpO2 88% | WARNING | 08:00 | 14:30 | No clear correction note |

## Project Structure

```
nursing-handoff-loss-detector/
├── .gitignore
├── README.md
├── buymeacoffee.png
├── requirements.txt
├── demo.bat             # Windows demo script
├── scripts/
│   └── run_demo.py      # Cross-platform demo script
├── src/
│   ├── __init__.py
│   ├── version.py
│   ├── sbar_parser.py      # SBAR parser
│   ├── signal_extractor.py # Information point extractor
│   ├── signal_tracker.py   # Timeline tracker
│   ├── loss_detector.py    # Loss detection engine
│   ├── analyzer.py        # Main analysis engine
│   ├── cli.py             # CLI entry point
│   ├── html_reporter.py   # HTML report generator
│   ├── data_loader.py     # Data import module
│   ├── config.py          # Configuration management
│   └── exporter.py        # Export module
├── templates/
│   └── report.html        # HTML template
├── data/
│   ├── sample_handoffs.csv
│   └── sample_handoffs.json
├── dictionaries/          # Clinical information dictionaries
│   ├── symptoms.txt
│   ├── vital_signs.txt
│   ├── diagnoses.txt
│   └── actions.txt
├── tests/
│   ├── conftest.py
│   └── ...
└── docs/
    ├── usage.md
    ├── file_format.md
    └── config_guide.md
```

## Severity Levels

| Level | Description |
|-------|-------------|
| INFO | Information disappeared but with reasonable explanation (e.g., already handled) |
| WARNING | Information disappeared without reasonable explanation, needs attention |
| CRITICAL | High-risk information (e.g., allergy history, critical values) disappeared, requires immediate action |

## Use Cases

- Nursing department handoff quality monitoring
- Nursing safety management and early warning
- Handoff process audit and improvement
- Nursing education and training

---

## Support the Author

If you find this project helpful, feel free to support the author!
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Currency | Address |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
