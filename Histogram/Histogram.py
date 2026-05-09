"""
DPWH Flood Control Projects — Interactive Histogram
====================================================
Usage:
    python dpwh_histogram.py
    python dpwh_histogram.py --csv path/to/file.csv

Requirements:
    pip install matplotlib pandas numpy PyQt5
"""

import sys
import argparse
import warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox, QSlider, QPushButton, QFrame, QGridLayout,
    QScrollArea, QSizePolicy, QSpacerItem
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QColor, QPalette, QFont

import matplotlib
matplotlib.use("Qt5Agg")
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

# ── Constants ─────────────────────────────────────────────────────────────────

CSV_DEFAULT = "dpwh_flood_control_projects.csv"

NUMERIC_COLS = {
    "ContractCost":              "Contract Cost (₱)",
    "ApprovedBudgetForContract": "Approved Budget (₱)",
    "FundingYear":               "Funding Year",
    "ContractorCount":           "Contractor Count",
}

SHAPES = [
    "Actual data",
    "Positively skewed",
    "Negatively skewed",
    "Unimodal (normal)",
    "Bimodal",
]

ISLANDS = ["All", "Luzon", "Visayas", "Mindanao"]
YEARS   = ["All", "2021", "2022", "2023", "2024"]

COLORS = [
    "#378ADD", "#1D9E75", "#D85A30",
    "#7F77DD", "#BA7517", "#639922",
]

BG       = "#F5F5F0"
PANEL_BG = "#FFFFFF"
BORDER   = "#D3D1C7"
TEXT     = "#2C2C2A"
MUTED    = "#5F5E5A"


# ── Data helpers ──────────────────────────────────────────────────────────────

def load_csv(path):
    df = pd.read_csv(path)
    for col in NUMERIC_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def apply_shape(raw: np.ndarray, shape: str) -> np.ndarray:
    data = raw[np.isfinite(raw) & (raw > 0)]
    if len(data) == 0:
        return data
    rng = np.random.default_rng(42)

    if shape == "Actual data":
        return data
    elif shape == "Positively skewed":
        return np.power(data, 0.35)
    elif shape == "Negatively skewed":
        mx = data.max()
        return mx - np.power(mx - data, 0.35)
    elif shape == "Unimodal (normal)":
        return rng.normal(data.mean(), data.std(), len(data))
    elif shape == "Bimodal":
        half = len(data) // 2
        s = np.sort(data)
        lo, hi = s[:half], s[half:]
        m1, s1 = lo.mean(), max(lo.std() * 0.6, 1)
        m2, s2 = hi.mean(), max(hi.std() * 0.6, 1)
        g = rng.integers(0, 2, len(data))
        return np.where(g == 0, rng.normal(m1, s1, len(data)),
                                rng.normal(m2, s2, len(data)))
    return data


def fmt_val(v, col):
    if col in ("FundingYear", "ContractorCount"):
        return f"{int(round(v))}"
    if abs(v) >= 1e9:
        return f"₱{v/1e9:.2f}B"
    if abs(v) >= 1e6:
        return f"₱{v/1e6:.1f}M"
    return f"₱{v:,.0f}"


def skew(data):
    m, s, n = data.mean(), data.std(), len(data)
    if s == 0 or n < 3:
        return 0.0
    return float(((data - m) ** 3).mean() / s ** 3)


def skew_label(sk):
    if abs(sk) < 0.5:
        return "Symmetric"
    return "Right-skewed" if sk > 0 else "Left-skewed"


# ── Distribution row widget ───────────────────────────────────────────────────

class DistRow(QWidget):
    changed = pyqtSignal()
    remove_requested = pyqtSignal(object)

    def __init__(self, color, parent=None):
        super().__init__(parent)
        self.color = color
        self._build(color)

    def _build(self, color):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(8)

        # Color swatch
        swatch = QLabel()
        swatch.setFixedSize(14, 14)
        swatch.setStyleSheet(
            f"background:{color}; border-radius:7px;"
        )
        layout.addWidget(swatch)

        def combo(options, width=148):
            c = QComboBox()
            c.addItems(options)
            c.setFixedWidth(width)
            c.setStyleSheet(f"""
                QComboBox {{
                    border: 1px solid {BORDER};
                    border-radius: 5px;
                    padding: 3px 8px;
                    background: {PANEL_BG};
                    color: {TEXT};
                    font-size: 12px;
                }}
                QComboBox:hover {{ border-color: #B4B2A9; }}
                QComboBox::drop-down {{ border: none; width: 18px; }}
            """)
            return c

        self.col_combo    = combo(list(NUMERIC_COLS.values()), 170)
        self.shape_combo  = combo(SHAPES, 160)
        self.island_combo = combo(ISLANDS, 90)
        self.year_combo   = combo(YEARS, 70)

        for label, widget in [
            ("Column:", self.col_combo),
            ("Shape:",  self.shape_combo),
            ("Island:", self.island_combo),
            ("Year:",   self.year_combo),
        ]:
            lbl = QLabel(label)
            lbl.setStyleSheet(f"color:{MUTED}; font-size:11px;")
            layout.addWidget(lbl)
            layout.addWidget(widget)

        for c in (self.col_combo, self.shape_combo,
                  self.island_combo, self.year_combo):
            c.currentIndexChanged.connect(self.changed.emit)

        # Remove button
        rm = QPushButton("✕")
        rm.setFixedSize(26, 26)
        rm.setStyleSheet(f"""
            QPushButton {{
                border: 1px solid {BORDER}; border-radius: 5px;
                background: {PANEL_BG}; color: {MUTED}; font-size:12px;
            }}
            QPushButton:hover {{ background:#FEE; border-color:#F09595; color:#A32D2D; }}
        """)
        rm.clicked.connect(lambda: self.remove_requested.emit(self))
        layout.addWidget(rm)
        layout.addStretch()

        self.setStyleSheet(f"background:{PANEL_BG};")

    def config(self):
        col = list(NUMERIC_COLS.keys())[self.col_combo.currentIndex()]
        return dict(
            col    = col,
            shape  = self.shape_combo.currentText(),
            island = self.island_combo.currentText(),
            year   = self.year_combo.currentText(),
            color  = self.color,
        )


# ── Stats panel ───────────────────────────────────────────────────────────────

class StatsPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(10, 8, 10, 8)
        self.grid.setSpacing(6)
        self.setStyleSheet(f"background:{PANEL_BG}; border-top: 1px solid {BORDER};")

    def update_stats(self, dist_data):
        # Clear
        for i in reversed(range(self.grid.count())):
            self.grid.itemAt(i).widget().deleteLater()

        STAT_KEYS = ["n", "mean", "median", "std", "skew", "min", "max"]
        STAT_LABELS = ["Count", "Mean", "Median", "Std Dev", "Skewness", "Min", "Max"]

        # Header row
        for col_idx, lbl in enumerate(["Distribution"] + STAT_LABELS):
            h = QLabel(lbl)
            h.setStyleSheet(f"color:{MUTED}; font-size:10px; font-weight:600;")
            h.setAlignment(Qt.AlignCenter if col_idx > 0 else Qt.AlignLeft)
            self.grid.addWidget(h, 0, col_idx)

        for row_idx, (dist, data) in enumerate(dist_data, start=1):
            col = dist["col"]
            sk  = skew(data)

            vals = {
                "n":      f"{len(data):,}",
                "mean":   fmt_val(data.mean(), col),
                "median": fmt_val(float(np.median(data)), col),
                "std":    fmt_val(data.std(), col),
                "skew":   f"{sk:.2f} ({skew_label(sk)})",
                "min":    fmt_val(data.min(), col),
                "max":    fmt_val(data.max(), col),
            }

            # Dist name label with color dot
            name_parts = [NUMERIC_COLS.get(dist["col"], dist["col"])]
            if dist["island"] != "All": name_parts.append(dist["island"])
            if dist["year"]   != "All": name_parts.append(dist["year"])
            if dist["shape"]  != "Actual data": name_parts.append(dist["shape"])
            name = " · ".join(name_parts)

            name_lbl = QLabel(f"● {name}")
            name_lbl.setStyleSheet(f"color:{dist['color']}; font-size:11px; font-weight:600;")
            self.grid.addWidget(name_lbl, row_idx, 0)

            for col_idx, key in enumerate(STAT_KEYS, start=1):
                v = QLabel(vals[key])
                v.setAlignment(Qt.AlignCenter)
                v.setStyleSheet(f"color:{TEXT}; font-size:11px;")
                self.grid.addWidget(v, row_idx, col_idx)


# ── Main window ───────────────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    def __init__(self, df):
        super().__init__()
        self.df = df
        self.setWindowTitle("DPWH Flood Control — Histogram Viewer")
        self.resize(1200, 780)
        self.setStyleSheet(f"background:{BG};")

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(10)

        # ── Title ─────────────────────────────────────────────────────────────
        title = QLabel("DPWH Flood Control Projects")
        title.setStyleSheet(f"font-size:18px; font-weight:600; color:{TEXT};")
        sub = QLabel(f"{len(df):,} projects  ·  Philippines  ·  2021–2024")
        sub.setStyleSheet(f"font-size:12px; color:{MUTED};")
        root.addWidget(title)
        root.addWidget(sub)

        # ── Controls bar ──────────────────────────────────────────────────────
        ctrl_frame = QFrame()
        ctrl_frame.setStyleSheet(
            f"background:{PANEL_BG}; border:1px solid {BORDER}; border-radius:8px;"
        )
        ctrl_layout = QVBoxLayout(ctrl_frame)
        ctrl_layout.setContentsMargins(12, 10, 12, 10)
        ctrl_layout.setSpacing(6)

        # Top bar: bins + add button
        top_bar = QHBoxLayout()
        bins_lbl = QLabel("Bins:")
        bins_lbl.setStyleSheet(f"color:{MUTED}; font-size:12px;")
        self.bin_val_lbl = QLabel("20")
        self.bin_val_lbl.setStyleSheet(f"color:{TEXT}; font-size:12px; font-weight:600; min-width:24px;")
        self.bin_slider = QSlider(Qt.Horizontal)
        self.bin_slider.setRange(5, 60)
        self.bin_slider.setValue(20)
        self.bin_slider.setFixedWidth(200)
        self.bin_slider.setStyleSheet(f"""
            QSlider::groove:horizontal {{
                height: 4px; background: {BORDER}; border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: #378ADD; border-radius: 7px;
                width: 14px; height: 14px; margin: -5px 0;
            }}
            QSlider::sub-page:horizontal {{
                background: #378ADD; border-radius: 2px;
            }}
        """)
        self.bin_slider.valueChanged.connect(self._on_bins)

        add_btn = QPushButton("+ Add distribution")
        add_btn.setStyleSheet(f"""
            QPushButton {{
                border: 1px solid {BORDER}; border-radius: 6px;
                background: {PANEL_BG}; color: {MUTED};
                font-size: 12px; padding: 5px 14px;
            }}
            QPushButton:hover {{ background: #EEF6FF; border-color: #378ADD; color: #378ADD; }}
        """)
        add_btn.clicked.connect(self._add_dist)

        top_bar.addWidget(bins_lbl)
        top_bar.addWidget(self.bin_slider)
        top_bar.addWidget(self.bin_val_lbl)
        top_bar.addSpacing(20)
        top_bar.addWidget(add_btn)
        top_bar.addStretch()
        ctrl_layout.addLayout(top_bar)

        # Distribution rows container
        self.dist_rows_layout = QVBoxLayout()
        self.dist_rows_layout.setSpacing(2)
        ctrl_layout.addLayout(self.dist_rows_layout)

        root.addWidget(ctrl_frame)

        # ── Chart ─────────────────────────────────────────────────────────────
        self.figure = Figure(facecolor=PANEL_BG, tight_layout=True)
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        root.addWidget(self.canvas, stretch=1)

        # ── Stats ─────────────────────────────────────────────────────────────
        self.stats_panel = StatsPanel()
        root.addWidget(self.stats_panel)

        # ── Init ──────────────────────────────────────────────────────────────
        self.dist_rows = []
        self._add_dist()   # start with one

    # ── Dist management ───────────────────────────────────────────────────────

    def _add_dist(self):
        if len(self.dist_rows) >= 6:
            return
        color = COLORS[len(self.dist_rows)]
        row = DistRow(color)
        row.changed.connect(self._plot)
        row.remove_requested.connect(self._remove_dist)

        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet(f"color:{BORDER};")

        self.dist_rows_layout.addWidget(sep)
        self.dist_rows_layout.addWidget(row)
        self.dist_rows.append((row, sep))
        self._plot()

    def _remove_dist(self, row_widget):
        if len(self.dist_rows) <= 1:
            return
        for i, (row, sep) in enumerate(self.dist_rows):
            if row is row_widget:
                row.deleteLater()
                sep.deleteLater()
                self.dist_rows.pop(i)
                break
        self._plot()

    # ── Bins ──────────────────────────────────────────────────────────────────

    def _on_bins(self, val):
        self.bin_val_lbl.setText(str(val))
        self._plot()

    # ── Plot ──────────────────────────────────────────────────────────────────

    def _get_data(self, dist):
        df = self.df
        if dist["island"] != "All":
            df = df[df["MainIsland"] == dist["island"]]
        if dist["year"] != "All":
            df = df[df["FundingYear"] == int(dist["year"])]
        raw = df[dist["col"]].dropna().values
        return apply_shape(raw, dist["shape"])

    def _plot(self):
        configs = [row.config() for row, _ in self.dist_rows]
        all_data = [self._get_data(c) for c in configs]

        all_vals = np.concatenate([d for d in all_data if len(d)])
        if len(all_vals) == 0:
            return

        n_bins = self.bin_slider.value()
        gmin, gmax = all_vals.min(), all_vals.max()
        edges = np.linspace(gmin, gmax, n_bins + 1)
        col0  = configs[0]["col"]

        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.set_facecolor(PANEL_BG)
        for spine in ax.spines.values():
            spine.set_linewidth(0.5)
            spine.set_color(BORDER)
        ax.tick_params(colors=MUTED, labelsize=9)
        ax.yaxis.grid(True, linewidth=0.4, color="#E8E5DE", zorder=0)
        ax.set_axisbelow(True)

        stat_data = []
        for dist, data in zip(configs, all_data):
            if len(data) == 0:
                continue
            counts, _ = np.histogram(data, bins=edges)
            width = edges[1] - edges[0]
            ax.bar(
                edges[:-1], counts, width=width * 0.92,
                align="edge", color=dist["color"] + "66",
                edgecolor=dist["color"], linewidth=1.3,
                zorder=2,
                label=self._dist_label(dist),
            )
            stat_data.append((dist, data))

        # X axis formatting
        def fmt_tick(v, _):
            return fmt_val(v, col0)
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(fmt_tick))
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(nbins=8))
        for lbl in ax.get_xticklabels():
            lbl.set_rotation(30)
            lbl.set_ha("right")
            lbl.set_fontsize(8)

        ax.set_xlabel(NUMERIC_COLS.get(col0, col0), fontsize=10, color=MUTED, labelpad=6)
        ax.set_ylabel("Number of projects", fontsize=10, color=MUTED, labelpad=6)

        if len(configs) > 1:
            ax.legend(fontsize=9, framealpha=0.9, edgecolor=BORDER,
                      loc="upper right", frameon=True)

        self.canvas.draw()
        self.stats_panel.update_stats(stat_data)

    def _dist_label(self, dist):
        parts = [NUMERIC_COLS.get(dist["col"], dist["col"])]
        if dist["island"] != "All": parts.append(dist["island"])
        if dist["year"]   != "All": parts.append(dist["year"])
        if dist["shape"]  != "Actual data": parts.append(dist["shape"])
        return " · ".join(parts)


# ── Entry point ───────────────────────────────────────────────────────────────

import matplotlib.ticker

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default=CSV_DEFAULT)
    args = parser.parse_args()

    print(f"Loading {args.csv} ...")
    try:
        df = load_csv(args.csv)
    except FileNotFoundError:
        print(f"File not found: {args.csv}")
        print("Usage: python dpwh_histogram.py --csv dpwh_flood_control_projects.csv")
        sys.exit(1)
    print(f"  Loaded {len(df):,} rows.")

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = MainWindow(df)
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()

