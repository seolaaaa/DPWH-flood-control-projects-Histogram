# DPWH Flood Control Projects — Histogram Viewer

An interactive desktop histogram app for exploring the distribution of DPWH flood control project data across the Philippines.

---

## Requirements

- Python 3.8 or higher
- The following libraries:

```bash
pip install matplotlib pandas numpy PyQt5
```



---

## How to Run

1. Place `Histogram.py` and `dpwh_flood_control_projects.csv` in the same folder.
2. Open a terminal or Command Prompt in that folder.
3. Run:

```bash
python Histogram.py
```

Or specify a custom CSV path:

```bash
python Histogram.py --csv path/to/your_file.csv
```

> **Tip (Windows):** In File Explorer, navigate to the folder, click the address bar, type `cmd`, and press Enter. This opens a terminal already pointed at that folder.

---

## Features

### Bins Slider
Drag the slider at the top to adjust the number of histogram bins (5–60). The chart updates instantly as you drag.

### Distribution Controls
Each distribution row has four dropdowns:

| Dropdown | Options |
|----------|---------|
| **Column** | Contract Cost, Approved Budget, Funding Year, Contractor Count |
| **Shape** | Actual data, Positively skewed, Negatively skewed, Unimodal (normal), Bimodal |
| **Island** | All, Luzon, Visayas, Mindanao |
| **Year** | All, 2021, 2022, 2023, 2024 |

### Distribution Shapes

| Shape | Description |
|-------|-------------|
| **Actual data** | Raw values from the CSV as-is |
| **Positively skewed** | Long tail to the right — most projects are cheaper, few are very expensive |
| **Negatively skewed** | Long tail to the left — most projects cluster near the high end |
| **Unimodal (normal)** | Bell curve centered around the mean |
| **Bimodal** | Two distinct peaks, splitting data into a low and high cluster |

### Multiple Distributions
Click **+ Add distribution** to overlay up to 6 distributions on the same chart, each with its own color. Click **✕** on any row to remove it.

### Stats Table
A live stats table at the bottom shows the following for each distribution:

- **Count** — number of projects
- **Mean** — average value
- **Median** — middle value
- **Std Dev** — spread of the data
- **Skewness** — numerical measure of asymmetry (e.g. `1.42 (Right-skewed)`)
- **Min / Max** — range of values

---

## Example Use Cases

- Compare **Contract Cost vs Approved Budget** to see how often projects go over or under budget
- Compare **Luzon vs Mindanao** contract costs side by side
- Apply a **Bimodal shape** to identify whether projects cluster into two distinct cost groups
- Filter by **year** to track how funding distributions shifted from 2021 to 2024

---

## Troubleshooting

**`File not found` error**
Make sure the CSV file is in the same folder as the script, or pass the full path with `--csv`.

**`ModuleNotFoundError`**
Run `pip install matplotlib pandas numpy PyQt5` and try again.

**Chart doesn't appear**
Make sure you're running Python 3.8+. Check with `python --version`.

---

## Data Source

Philippine Department of Public Works and Highways (DPWH) — Flood Control Projects dataset covering 9,698 projects across Luzon, Visayas, and Mindanao from 2021 to 2024.
