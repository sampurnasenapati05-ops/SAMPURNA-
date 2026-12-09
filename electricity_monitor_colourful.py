"""
Electricity Consumption and Environmental Sustainability Monitoring System
A desktop application built with Python, Tkinter, Pandas, NumPy and Regular Expressions.

Run:
    pip install pandas numpy matplotlib
    python electricity_monitor_graphics.py

Data is stored automatically in a folder named "electricity_data" beside this file.
The sample tariff is illustrative. Replace it with the applicable official tariff
before using the application for actual billing.
"""

import csv
import re
from pathlib import Path
from datetime import date, datetime

import numpy as np
import pandas as pd
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "electricity_data"
DATA_DIR.mkdir(exist_ok=True)

CONSUMERS_FILE = DATA_DIR / "consumers.csv"
READINGS_FILE = DATA_DIR / "readings.csv"
TARIFF_FILE = DATA_DIR / "tariffs.csv"
SUSTAINABILITY_FILE = DATA_DIR / "sustainability.csv"

CONSUMER_COLUMNS = ["consumer_id", "name", "phone", "building_type", "building_name", "meter_no"]
READING_COLUMNS = ["consumer_id", "meter_no", "reading_date", "previous_reading", "current_reading", "units"]
SUSTAINABILITY_COLUMNS = ["consumer_id", "report_month", "renewable_units", "notes"]

# Demonstration slab tariff in INR. Update these values for the relevant electricity provider.
DEFAULT_TARIFFS = [
    {"slab": "0-100", "limit": 100, "rate": 3.0},
    {"slab": "101-200", "limit": 100, "rate": 5.0},
    {"slab": "Above 200", "limit": float("inf"), "rate": 7.0},
]

def ensure_files():
    for path, columns in [
        (CONSUMERS_FILE, CONSUMER_COLUMNS),
        (READINGS_FILE, READING_COLUMNS),
        (SUSTAINABILITY_FILE, SUSTAINABILITY_COLUMNS),
    ]:
        if not path.exists():
            pd.DataFrame(columns=columns).to_csv(path, index=False)
    if not TARIFF_FILE.exists():
        pd.DataFrame(DEFAULT_TARIFFS).to_csv(TARIFF_FILE, index=False)

def load_data(path, columns):
    try:
        df = pd.read_csv(path)
        for col in columns:
            if col not in df.columns:
                df[col] = ""
        return df[columns]
    except (FileNotFoundError, pd.errors.EmptyDataError, pd.errors.ParserError):
        return pd.DataFrame(columns=columns)

def save_data(df, path):
    df.to_csv(path, index=False)

def valid_consumer_id(value):
    return bool(re.fullmatch(r"CON\d{3,8}", value.strip().upper()))

def valid_meter_no(value):
    return bool(re.fullmatch(r"MTR\d{4,12}", value.strip().upper()))

def calculate_bill(units, tariffs):
    remaining = float(units)
    total = 0.0
    previous_limit = 0.0
    for _, row in tariffs.iterrows():
        limit = float(row["limit"])
        rate = float(row["rate"])
        slab_units = min(remaining, limit)
        if slab_units > 0:
            total += slab_units * rate
            remaining -= slab_units
        if remaining <= 0:
            break
        previous_limit += limit
    if remaining > 0:
        total += remaining * float(tariffs.iloc[-1]["rate"])
    return round(total, 2)

class ElectricityApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Electricity Consumption & Sustainability Monitor")
        self.root.geometry("1400x980")
        self.root.minsize(1150, 820)
        self.root.configure(bg="#eef3f8")
        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass
        # Consistent colourful theme across every page (not only the dashboard).
        self.palette = {
            "navy": "#12304a", "blue": "#2563eb", "cyan": "#0891b2",
            "teal": "#0f9d8a", "green": "#16a34a", "purple": "#7c3aed",
            "orange": "#ea580c", "pink": "#db2777", "page": "#edf4fb",
            "panel": "#ffffff", "line": "#cbdced", "muted": "#52677d"
        }
        self.root.configure(bg=self.palette["page"])
        self.style.configure("TFrame", background=self.palette["page"])
        self.style.configure("TLabel", background=self.palette["page"], foreground=self.palette["navy"],
                             font=("Segoe UI", 9))
        self.style.configure("Title.TLabel", background=self.palette["page"],
                             font=("Segoe UI", 19, "bold"), foreground=self.palette["navy"])
        self.style.configure("Section.TLabel", background=self.palette["page"],
                             font=("Segoe UI", 12, "bold"), foreground=self.palette["blue"])
        self.style.configure("TLabelframe", background=self.palette["panel"],
                             bordercolor=self.palette["line"], relief="solid")
        self.style.configure("TLabelframe.Label", background=self.palette["panel"],
                             foreground=self.palette["purple"], font=("Segoe UI", 10, "bold"))
        self.style.configure("TEntry", fieldbackground="#ffffff", foreground="#17324d",
                             insertcolor=self.palette["blue"], padding=6)
        self.style.configure("TCombobox", fieldbackground="#ffffff", background="#ffffff",
                             foreground="#17324d", padding=5)
        self.style.map("TCombobox", fieldbackground=[("readonly", "#ffffff")],
                       foreground=[("readonly", "#17324d")])
        self.style.configure("TButton", padding=(11, 7), font=("Segoe UI", 9, "bold"),
                             background=self.palette["blue"], foreground="#ffffff",
                             bordercolor=self.palette["blue"])
        self.style.map("TButton", background=[("active", "#1d4ed8"), ("pressed", "#1e40af")],
                       foreground=[("disabled", "#dbeafe"), ("!disabled", "#ffffff")])
        self.style.configure("TNotebook", background=self.palette["page"], borderwidth=0,
                             tabmargins=(3, 5, 3, 0))
        self.style.configure("TNotebook.Tab", padding=(14, 9), font=("Segoe UI", 9, "bold"),
                             background="#dbeafe", foreground="#1e3a8a")
        self.style.map("TNotebook.Tab",
                       background=[("selected", self.palette["blue"]), ("active", "#bfdbfe")],
                       foreground=[("selected", "#ffffff"), ("active", "#12304a")])
        self.style.configure("Treeview", rowheight=31, font=("Segoe UI", 9),
                             background="#ffffff", fieldbackground="#ffffff",
                             foreground="#17324d", bordercolor=self.palette["line"])
        self.style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"),
                             background="#dbeafe", foreground="#12304a", relief="flat")
        self.style.map("Treeview", background=[("selected", "#bfdbfe")],
                       foreground=[("selected", "#12304a")])
        self.style.configure("Horizontal.TProgressbar", troughcolor="#dbeafe",
                             background=self.palette["teal"])
        ensure_files()
        self.build_ui()
        self.refresh_all()

    def consumers(self):
        return load_data(CONSUMERS_FILE, CONSUMER_COLUMNS)

    def readings(self):
        df = load_data(READINGS_FILE, READING_COLUMNS)
        for col in ["previous_reading", "current_reading", "units"]:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
        return df

    def tariffs(self):
        df = pd.read_csv(TARIFF_FILE)
        df["limit"] = pd.to_numeric(df["limit"], errors="coerce")
        df["rate"] = pd.to_numeric(df["rate"], errors="coerce")
        return df

    def build_ui(self):
        header = ttk.Frame(self.root, padding=(16, 12))
        header.pack(fill="x")
        ttk.Label(header, text="Electricity Consumption & Environmental Sustainability Monitoring System",
                  style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="Manage consumers • Record meter readings • Calculate bills • Analyse energy usage",
                  foreground="#0f766e").pack(anchor="w", pady=(4, 0))

        self.tabs = ttk.Notebook(self.root)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.dashboard_tab = ttk.Frame(self.tabs, padding=12)
        self.consumer_tab = ttk.Frame(self.tabs, padding=12)
        self.reading_tab = ttk.Frame(self.tabs, padding=12)
        self.bill_tab = ttk.Frame(self.tabs, padding=12)
        self.report_tab = ttk.Frame(self.tabs, padding=12)
        self.sustain_tab = ttk.Frame(self.tabs, padding=12)

        for tab, label in [
            (self.dashboard_tab, "Dashboard"),
            (self.consumer_tab, "Consumers & Buildings"),
            (self.reading_tab, "Meter Readings"),
            (self.bill_tab, "Electricity Bills"),
            (self.report_tab, "Analysis & Reports"),
            (self.sustain_tab, "Sustainability"),
        ]:
            self.tabs.add(tab, text=label)

        self.build_dashboard()
        self.build_consumers()
        self.build_readings()
        self.build_bills()
        self.build_reports()
        self.build_sustainability()

    def build_dashboard(self):
        top = tk.Frame(self.dashboard_tab, bg="#eef3f8")
        top.pack(fill="x", pady=(0, 10))
        tk.Label(top, text="Energy overview", font=("Segoe UI", 15, "bold"),
                 bg="#eef3f8", fg="#102a43").pack(side="left")
        tk.Label(top, text="Live summary of registered buildings and electricity usage",
                 font=("Segoe UI", 9), bg="#eef3f8", fg="#627d98").pack(side="left", padx=14, pady=(5, 0))

        cards = tk.Frame(self.dashboard_tab, bg="#eef3f8")
        cards.pack(fill="x", pady=(2, 12))
        self.stat_vars = {}
        card_data = [
            ("consumers", "REGISTERED CONSUMERS", "#2563eb", "♙"),
            ("readings", "READING RECORDS", "#7c3aed", "▤"),
            ("units", "TOTAL UNITS (kWh)", "#0891b2", "⚡"),
            ("average", "AVERAGE / READING", "#059669", "◷"),
        ]
        for key, title, color, symbol in card_data:
            card = tk.Frame(cards, bg=color, padx=16, pady=13, highlightthickness=0)
            card.pack(side="left", fill="both", expand=True, padx=(0, 10))
            tk.Label(card, text=symbol, font=("Segoe UI Symbol", 20, "bold"),
                     bg=color, fg="#ffffff").pack(anchor="w")
            value = tk.StringVar(value="0")
            self.stat_vars[key] = value
            tk.Label(card, textvariable=value, font=("Segoe UI", 22, "bold"),
                     bg=color, fg="#ffffff").pack(anchor="w", pady=(2, 0))
            tk.Label(card, text=title, font=("Segoe UI", 8, "bold"),
                     bg=color, fg="#eaf4ff").pack(anchor="w", pady=(2, 0))

        chart_shell = tk.Frame(self.dashboard_tab, bg="#ffffff", padx=10, pady=8,
                               highlightbackground="#d9e2ec", highlightthickness=1)
        chart_shell.pack(fill="both", expand=True, pady=(0, 10))
        self.dashboard_figure = Figure(figsize=(10, 3.3), dpi=100, facecolor="#ffffff")
        self.month_axis = self.dashboard_figure.add_subplot(121)
        self.building_axis = self.dashboard_figure.add_subplot(122)
        self.dashboard_figure.subplots_adjust(left=0.07, right=0.97, top=0.86, bottom=0.20, wspace=0.32)
        self.dashboard_canvas = FigureCanvasTkAgg(self.dashboard_figure, master=chart_shell)
        self.dashboard_canvas.get_tk_widget().pack(fill="both", expand=True)

        lower = tk.Frame(self.dashboard_tab, bg="#eef3f8")
        lower.pack(fill="both", expand=True)
        ttk.Label(lower, text="Recent meter readings", style="Section.TLabel").pack(anchor="w", pady=(2, 6))
        self.recent_tree = self.make_tree(lower, READING_COLUMNS)
        ttk.Button(self.dashboard_tab, text="↻  Refresh dashboard", command=self.refresh_all).pack(anchor="e", pady=(8, 0))

    def refresh_dashboard_charts(self):
        rdf = self.readings()
        cdf = self.consumers()
        self.month_axis.clear()
        self.building_axis.clear()
        self.month_axis.set_facecolor("#ffffff")
        self.building_axis.set_facecolor("#ffffff")
        self.month_axis.set_title("Monthly electricity consumption", fontsize=11, fontweight="bold", color="#17324d", pad=12)
        self.month_axis.set_ylabel("Energy (kWh)", color="#486581", fontsize=9)
        self.month_axis.grid(axis="y", linestyle="--", alpha=0.25)
        if not rdf.empty:
            dates = pd.to_datetime(rdf["reading_date"], errors="coerce")
            chart_data = rdf.assign(month=dates.dt.to_period("M").astype(str)).groupby("month")["units"].sum().sort_index().tail(8)
            bars = self.month_axis.bar(chart_data.index.astype(str), chart_data.values,
                                       color=["#60a5fa", "#38bdf8", "#34d399", "#a78bfa", "#fbbf24", "#fb7185", "#2dd4bf", "#818cf8"][-len(chart_data):],
                                       width=0.62, edgecolor="#ffffff", linewidth=1.2)
            self.month_axis.tick_params(axis="x", rotation=25, labelsize=8, colors="#486581")
            self.month_axis.tick_params(axis="y", labelsize=8, colors="#486581")
            for bar in bars:
                h = bar.get_height()
                self.month_axis.annotate(f"{h:g}", (bar.get_x() + bar.get_width()/2, h),
                                         xytext=(0, 4), textcoords="offset points", ha="center", fontsize=8, color="#334e68")
        else:
            self.month_axis.text(0.5, 0.5, "Add meter readings to view monthly usage", ha="center", va="center",
                                 transform=self.month_axis.transAxes, color="#829ab1", fontsize=9)
            self.month_axis.set_xticks([])
            self.month_axis.set_yticks([])

        self.building_axis.set_title("Consumption by building", fontsize=11, fontweight="bold", color="#17324d", pad=12)
        if not rdf.empty and not cdf.empty:
            joined = rdf.merge(cdf[["consumer_id", "building_name"]], on="consumer_id", how="left")
            building_data = joined.groupby("building_name")["units"].sum().sort_values(ascending=False)
            building_data = building_data[building_data > 0]
            if not building_data.empty:
                self.building_axis.pie(building_data.values, labels=building_data.index.astype(str),
                                       autopct="%1.1f%%", startangle=90, pctdistance=0.72,
                                       colors=["#2563eb", "#06b6d4", "#10b981", "#8b5cf6", "#f59e0b", "#f43f5e"],
                                       textprops={"fontsize": 8, "color": "#334e68"},
                                       wedgeprops={"linewidth": 2, "edgecolor": "white"})
            else:
                self.building_axis.text(0.5, 0.5, "No consumption data yet", ha="center", va="center",
                                        transform=self.building_axis.transAxes, color="#829ab1")
        else:
            self.building_axis.text(0.5, 0.5, "Register buildings and add readings", ha="center", va="center",
                                    transform=self.building_axis.transAxes, color="#829ab1", fontsize=9)
        self.dashboard_canvas.draw_idle()

    def build_consumers(self):
        form = ttk.LabelFrame(self.consumer_tab, text="Register a consumer and building", padding=12)
        form.pack(fill="x")
        self.consumer_vars = {k: tk.StringVar() for k in CONSUMER_COLUMNS}
        fields = [
            ("Consumer ID (CON + 3–8 digits)", "consumer_id"),
            ("Consumer name", "name"),
            ("Phone", "phone"),
            ("Building type", "building_type"),
            ("Building name", "building_name"),
            ("Meter number (MTR + 4–12 digits)", "meter_no"),
        ]
        for i, (label, key) in enumerate(fields):
            r, c = divmod(i, 3)
            ttk.Label(form, text=label).grid(row=r*2, column=c, sticky="w", padx=6, pady=(4, 1))
            if key == "building_type":
                widget = ttk.Combobox(form, textvariable=self.consumer_vars[key],
                                      values=["Residential", "Commercial"], state="readonly", width=25)
            else:
                widget = ttk.Entry(form, textvariable=self.consumer_vars[key], width=29)
            widget.grid(row=r*2+1, column=c, sticky="ew", padx=6, pady=(0, 8))
        for c in range(3):
            form.columnconfigure(c, weight=1)
        ttk.Button(form, text="Register consumer", command=self.add_consumer).grid(row=4, column=2, sticky="e", padx=6, pady=4)
        self.consumer_charts = self.make_page_charts(self.consumer_tab, "Consumer & building insights", ("Building type distribution", "Consumption by consumer"))
        ttk.Label(self.consumer_tab, text="Registered consumers", style="Section.TLabel").pack(anchor="w", pady=(10, 6))
        self.consumer_tree = self.make_tree(self.consumer_tab, CONSUMER_COLUMNS)

    def build_readings(self):
        form = ttk.LabelFrame(self.reading_tab, text="Add electricity meter reading", padding=12)
        form.pack(fill="x")
        self.reading_vars = {k: tk.StringVar() for k in ["consumer_id", "reading_date", "previous_reading", "current_reading"]}
        self.reading_vars["reading_date"].set(date.today().isoformat())
        fields = [
            ("Consumer ID", "consumer_id"),
            ("Reading date (YYYY-MM-DD)", "reading_date"),
            ("Previous meter reading", "previous_reading"),
            ("Current meter reading", "current_reading"),
        ]
        for i, (label, key) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=0, column=i, sticky="w", padx=6, pady=4)
            ttk.Entry(form, textvariable=self.reading_vars[key], width=25).grid(row=1, column=i, sticky="ew", padx=6, pady=4)
            form.columnconfigure(i, weight=1)
        ttk.Button(form, text="Save meter reading", command=self.add_reading).grid(row=2, column=3, sticky="e", padx=6, pady=8)
        self.reading_charts = self.make_page_charts(self.reading_tab, "Meter reading insights", ("Daily electricity consumption", "Reading distribution"))
        ttk.Label(self.reading_tab, text="Reading history", style="Section.TLabel").pack(anchor="w", pady=(10, 6))
        self.reading_tree = self.make_tree(self.reading_tab, READING_COLUMNS)

    def build_bills(self):
        form = ttk.LabelFrame(self.bill_tab, text="Generate electricity bill", padding=12)
        form.pack(fill="x")
        ttk.Label(form, text="Consumer ID").grid(row=0, column=0, sticky="w", padx=6)
        self.bill_consumer = tk.StringVar()
        ttk.Entry(form, textvariable=self.bill_consumer, width=25).grid(row=1, column=0, padx=6, pady=5, sticky="w")
        ttk.Label(form, text="Bill period (YYYY-MM)").grid(row=0, column=1, sticky="w", padx=6)
        self.bill_period = tk.StringVar(value=date.today().strftime("%Y-%m"))
        ttk.Entry(form, textvariable=self.bill_period, width=25).grid(row=1, column=1, padx=6, pady=5, sticky="w")
        ttk.Button(form, text="Calculate bill", command=self.generate_bill).grid(row=1, column=2, padx=8)
        self.bill_charts = self.make_page_charts(self.bill_tab, "Billing insights", ("Tariff rates by slab", "Monthly estimated charges"))
        self.bill_output = tk.Text(self.bill_tab, height=12, wrap="word", font=("Consolas", 10),
                                   bg="#f0f9ff", fg="#12304a", insertbackground="#2563eb",
                                   relief="flat", padx=12, pady=10, highlightthickness=1,
                                   highlightbackground="#93c5fd")
        self.bill_output.pack(fill="both", expand=True, pady=8)
        ttk.Button(self.bill_tab, text="Save bill as text file", command=self.save_bill).pack(anchor="e")
        self.current_bill = ""

    def build_reports(self):
        bar = ttk.Frame(self.report_tab)
        bar.pack(fill="x")
        ttk.Label(bar, text="Consumption analysis and reports", style="Section.TLabel").pack(side="left")
        ttk.Button(bar, text="Refresh analysis", command=self.refresh_analysis).pack(side="right", padx=4)
        ttk.Button(bar, text="Export full report (CSV)", command=self.export_report).pack(side="right", padx=4)
        self.report_charts = self.make_page_charts(self.report_tab, "Consumption analysis visuals", ("Monthly usage trend", "Building-wise comparison"))
        self.analysis_text = tk.Text(self.report_tab, wrap="word", font=("Segoe UI", 10), height=10,
                                     bg="#f0fdf4", fg="#14532d", insertbackground="#16a34a",
                                     relief="flat", padx=12, pady=10, highlightthickness=1,
                                     highlightbackground="#86efac")
        self.analysis_text.pack(fill="both", expand=True, pady=8)

    def build_sustainability(self):
        form = ttk.LabelFrame(self.sustain_tab, text="Record renewable energy information", padding=12)
        form.pack(fill="x")
        self.sustain_vars = {
            "consumer_id": tk.StringVar(),
            "report_month": tk.StringVar(value=date.today().strftime("%Y-%m")),
            "renewable_units": tk.StringVar(),
            "notes": tk.StringVar(),
        }
        labels = [("Consumer ID", "consumer_id"), ("Report month (YYYY-MM)", "report_month"),
                  ("Renewable energy units", "renewable_units"), ("Notes", "notes")]
        for i, (label, key) in enumerate(labels):
            ttk.Label(form, text=label).grid(row=0, column=i, sticky="w", padx=5)
            ttk.Entry(form, textvariable=self.sustain_vars[key], width=25).grid(row=1, column=i, padx=5, pady=5, sticky="ew")
        ttk.Button(form, text="Save sustainability record", command=self.add_sustainability).grid(row=2, column=3, sticky="e", padx=5, pady=5)
        self.sustain_charts = self.make_page_charts(self.sustain_tab, "Environmental performance visuals", ("Renewable energy by consumer", "Renewable vs grid energy"))
        ttk.Label(self.sustain_tab, text="Renewable energy records", style="Section.TLabel").pack(anchor="w", pady=(10, 5))
        self.sustain_tree = self.make_tree(self.sustain_tab, SUSTAINABILITY_COLUMNS)

    def make_page_charts(self, parent, heading, chart_titles):
        shell = tk.Frame(parent, bg="#e7f0ff", padx=9, pady=7,
                         highlightbackground="#93b4e8", highlightthickness=1)
        shell.pack(fill="x", pady=(10, 4))
        tk.Label(shell, text=heading, font=("Segoe UI", 10, "bold"),
                 bg="#e7f0ff", fg="#1d4ed8").pack(anchor="w", padx=5, pady=(0, 3))
        fig = Figure(figsize=(10, 2.45), dpi=95, facecolor="#f8fbff")
        ax1 = fig.add_subplot(121)
        ax2 = fig.add_subplot(122)
        fig.subplots_adjust(left=0.07, right=0.97, top=0.84, bottom=0.25, wspace=0.32)
        canvas = FigureCanvasTkAgg(fig, master=shell)
        canvas.get_tk_widget().pack(fill="x", expand=True)
        return {"figure": fig, "axes": (ax1, ax2), "canvas": canvas, "titles": chart_titles}

    def style_page_axis(self, ax, title):
        ax.clear()
        ax.set_facecolor("#f8fbff")
        ax.set_title(title, fontsize=10, fontweight="bold", color="#1d4ed8", pad=8)
        ax.tick_params(axis="both", labelsize=8, colors="#486581")
        ax.grid(axis="y", linestyle="--", alpha=0.22)

    def draw_empty(self, ax, message):
        ax.text(0.5, 0.5, message, ha="center", va="center", transform=ax.transAxes,
                color="#829ab1", fontsize=9)
        ax.set_xticks([])
        ax.set_yticks([])

    def refresh_page_charts(self):
        cdf = self.consumers()
        rdf = self.readings()
        sdf = load_data(SUSTAINABILITY_FILE, SUSTAINABILITY_COLUMNS)
        palette = ["#2563eb", "#06b6d4", "#10b981", "#8b5cf6", "#f59e0b", "#f43f5e", "#14b8a6", "#6366f1"]

        # Consumers & Buildings: building mix and consumer-level usage.
        a1, a2 = self.consumer_charts["axes"]
        self.style_page_axis(a1, self.consumer_charts["titles"][0])
        self.style_page_axis(a2, self.consumer_charts["titles"][1])
        if not cdf.empty:
            mix = cdf["building_type"].fillna("Unknown").value_counts()
            a1.pie(mix.values, labels=mix.index.astype(str), autopct="%1.0f%%", startangle=90,
                   colors=palette[:len(mix)], textprops={"fontsize": 8, "color": "#334e68"},
                   wedgeprops={"linewidth": 2, "edgecolor": "white"})
        else:
            self.draw_empty(a1, "Register consumers to view building mix")
        if not rdf.empty:
            usage = rdf.groupby("consumer_id")["units"].sum().sort_values(ascending=False).head(8)
            if not usage.empty:
                a2.bar(usage.index.astype(str), usage.values, color=palette[:len(usage)])
                a2.tick_params(axis="x", rotation=25, labelsize=7)
                a2.set_ylabel("kWh", fontsize=8, color="#486581")
            else:
                self.draw_empty(a2, "No usage records yet")
        else:
            self.draw_empty(a2, "Add meter readings to compare usage")
        self.consumer_charts["canvas"].draw_idle()

        # Meter Readings: date trend and distribution.
        a1, a2 = self.reading_charts["axes"]
        self.style_page_axis(a1, self.reading_charts["titles"][0])
        self.style_page_axis(a2, self.reading_charts["titles"][1])
        if not rdf.empty:
            dated = rdf.copy()
            dated["reading_date"] = pd.to_datetime(dated["reading_date"], errors="coerce")
            daily = dated.dropna(subset=["reading_date"]).groupby("reading_date")["units"].sum().sort_index().tail(20)
            if not daily.empty:
                a1.plot(daily.index, daily.values, color="#0891b2", marker="o", linewidth=2, markersize=4)
                a1.fill_between(daily.index, daily.values, color="#67e8f9", alpha=0.25)
                a1.tick_params(axis="x", rotation=25, labelsize=7)
                a1.set_ylabel("kWh", fontsize=8)
            values = pd.to_numeric(rdf["units"], errors="coerce").dropna()
            if not values.empty:
                a2.hist(values, bins=min(8, max(3, len(values))), color="#8b5cf6", edgecolor="white")
                a2.set_xlabel("Units per reading", fontsize=8)
                a2.set_ylabel("Records", fontsize=8)
            else:
                self.draw_empty(a2, "No reading values")
        else:
            self.draw_empty(a1, "Add meter readings to view the trend")
            self.draw_empty(a2, "No reading data yet")
        self.reading_charts["canvas"].draw_idle()

        # Electricity Bills: tariff schedule and estimated charges per month.
        a1, a2 = self.bill_charts["axes"]
        self.style_page_axis(a1, self.bill_charts["titles"][0])
        self.style_page_axis(a2, self.bill_charts["titles"][1])
        try:
            tariffs = self.tariffs()
            labels = tariffs["slab"].astype(str).tolist()
            rates = pd.to_numeric(tariffs["rate"], errors="coerce").fillna(0).to_numpy()
            if len(labels):
                a1.bar(labels, rates, color=palette[:len(labels)])
                a1.set_ylabel("INR / unit", fontsize=8)
                a1.tick_params(axis="x", rotation=15, labelsize=7)
        except Exception:
            self.draw_empty(a1, "Tariff schedule unavailable")
        if not rdf.empty:
            monthly = rdf.copy()
            monthly["month"] = pd.to_datetime(monthly["reading_date"], errors="coerce").dt.to_period("M").astype(str)
            charges = monthly.groupby("month")["units"].sum().sort_index().tail(8).apply(lambda x: calculate_bill(x, self.tariffs()))
            if not charges.empty:
                a2.bar(charges.index.astype(str), charges.values, color="#10b981")
                a2.tick_params(axis="x", rotation=25, labelsize=7)
                a2.set_ylabel("Estimated INR", fontsize=8)
            else:
                self.draw_empty(a2, "No monthly bill data")
        else:
            self.draw_empty(a2, "Add readings to estimate charges")
        self.bill_charts["canvas"].draw_idle()

        # Analysis & Reports: monthly and building comparison.
        a1, a2 = self.report_charts["axes"]
        self.style_page_axis(a1, self.report_charts["titles"][0])
        self.style_page_axis(a2, self.report_charts["titles"][1])
        if not rdf.empty:
            tmp = rdf.copy()
            tmp["month"] = pd.to_datetime(tmp["reading_date"], errors="coerce").dt.to_period("M").astype(str)
            monthly = tmp.groupby("month")["units"].sum().sort_index().tail(10)
            if not monthly.empty:
                a1.plot(monthly.index.astype(str), monthly.values, color="#2563eb", marker="o", linewidth=2)
                a1.fill_between(range(len(monthly)), monthly.values, color="#93c5fd", alpha=0.25)
                a1.set_xticks(range(len(monthly)))
                a1.set_xticklabels(monthly.index.astype(str), rotation=25, fontsize=7)
                a1.set_ylabel("kWh", fontsize=8)
            joined = rdf.merge(cdf[["consumer_id", "building_name"]], on="consumer_id", how="left") if not cdf.empty else pd.DataFrame()
            building = joined.groupby("building_name")["units"].sum().sort_values(ascending=False).head(8) if not joined.empty else pd.Series(dtype=float)
            if not building.empty:
                a2.bar(building.index.astype(str), building.values, color=palette[:len(building)])
                a2.tick_params(axis="x", rotation=25, labelsize=7)
                a2.set_ylabel("kWh", fontsize=8)
            else:
                self.draw_empty(a2, "No building usage to compare")
        else:
            self.draw_empty(a1, "Add readings to view monthly trends")
            self.draw_empty(a2, "No building data yet")
        self.report_charts["canvas"].draw_idle()

        # Sustainability: renewable records and renewable/grid split.
        a1, a2 = self.sustain_charts["axes"]
        self.style_page_axis(a1, self.sustain_charts["titles"][0])
        self.style_page_axis(a2, self.sustain_charts["titles"][1])
        if not sdf.empty:
            renewable = pd.to_numeric(sdf["renewable_units"], errors="coerce").fillna(0)
            by_consumer = sdf.assign(renewable_units=renewable).groupby("consumer_id")["renewable_units"].sum().sort_values(ascending=False).head(8)
            if not by_consumer.empty:
                a1.bar(by_consumer.index.astype(str), by_consumer.values, color="#10b981")
                a1.tick_params(axis="x", rotation=25, labelsize=7)
                a1.set_ylabel("Renewable kWh", fontsize=8)
            else:
                self.draw_empty(a1, "No renewable energy records")
            renewable_total = float(renewable.sum())
            total_usage = float(rdf["units"].sum()) if not rdf.empty else 0.0
            grid_units = max(total_usage - renewable_total, 0.0)
            if renewable_total + grid_units > 0:
                a2.pie([renewable_total, grid_units], labels=["Renewable", "Grid"], autopct="%1.1f%%",
                       startangle=90, colors=["#10b981", "#94a3b8"],
                       textprops={"fontsize": 8, "color": "#334e68"},
                       wedgeprops={"linewidth": 2, "edgecolor": "white"})
            else:
                self.draw_empty(a2, "Add consumption and renewable units")
        else:
            self.draw_empty(a1, "Save renewable energy records to view")
            self.draw_empty(a2, "No sustainability data yet")
        self.sustain_charts["canvas"].draw_idle()

    def make_tree(self, parent, columns):
        wrapper = ttk.Frame(parent)
        wrapper.pack(fill="both", expand=True)
        tree = ttk.Treeview(wrapper, columns=columns, show="headings")
        yscroll = ttk.Scrollbar(wrapper, orient="vertical", command=tree.yview)
        xscroll = ttk.Scrollbar(wrapper, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        wrapper.rowconfigure(0, weight=1)
        wrapper.columnconfigure(0, weight=1)
        tree.tag_configure("odd", background="#f1f7ff", foreground="#17324d")
        tree.tag_configure("even", background="#ffffff", foreground="#17324d")
        for col in columns:
            tree.heading(col, text=col.replace("_", " ").title())
            tree.column(col, width=145, anchor="center")
        return tree

    def fill_tree(self, tree, df):
        tree.delete(*tree.get_children())
        for index, (_, row) in enumerate(df.iterrows()):
            tree.insert("", "end", values=[row.get(c, "") for c in tree["columns"]],
                        tags=("odd" if index % 2 == 0 else "even",))

    def add_consumer(self):
        data = {k: v.get().strip() for k, v in self.consumer_vars.items()}
        data["consumer_id"] = data["consumer_id"].upper()
        data["meter_no"] = data["meter_no"].upper()
        if not valid_consumer_id(data["consumer_id"]):
            messagebox.showerror("Invalid ID", "Consumer ID must look like CON101.")
            return
        if not valid_meter_no(data["meter_no"]):
            messagebox.showerror("Invalid meter", "Meter number must look like MTR1001.")
            return
        if not all(data.values()):
            messagebox.showerror("Missing details", "Please complete all consumer fields.")
            return
        df = self.consumers()
        if data["consumer_id"] in df["consumer_id"].astype(str).values:
            messagebox.showerror("Duplicate ID", "This consumer ID is already registered.")
            return
        if data["meter_no"] in df["meter_no"].astype(str).values:
            messagebox.showerror("Duplicate meter", "This meter number is already registered.")
            return
        save_data(pd.concat([df, pd.DataFrame([data])], ignore_index=True), CONSUMERS_FILE)
        for v in self.consumer_vars.values():
            v.set("")
        messagebox.showinfo("Saved", "Consumer registered successfully.")
        self.refresh_all()

    def add_reading(self):
        cid = self.reading_vars["consumer_id"].get().strip().upper()
        if not valid_consumer_id(cid):
            messagebox.showerror("Invalid ID", "Enter a valid consumer ID, for example CON101.")
            return
        consumers = self.consumers()
        match = consumers[consumers["consumer_id"] == cid]
        if match.empty:
            messagebox.showerror("Not found", "Register this consumer before adding a reading.")
            return
        try:
            reading_date = datetime.strptime(self.reading_vars["reading_date"].get().strip(), "%Y-%m-%d").date()
            previous = float(self.reading_vars["previous_reading"].get())
            current = float(self.reading_vars["current_reading"].get())
            if previous < 0 or current < previous:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid reading", "Enter a valid date and non-negative meter readings. Current must be >= previous.")
            return
        meter = match.iloc[0]["meter_no"]
        units = current - previous
        df = self.readings()
        duplicate = df[(df["consumer_id"] == cid) & (df["reading_date"].astype(str) == reading_date.isoformat())]
        if not duplicate.empty:
            messagebox.showerror("Duplicate", "A reading already exists for this consumer on this date.")
            return
        record = {
            "consumer_id": cid, "meter_no": meter, "reading_date": reading_date.isoformat(),
            "previous_reading": previous, "current_reading": current, "units": units
        }
        save_data(pd.concat([df, pd.DataFrame([record])], ignore_index=True), READINGS_FILE)
        for key in ["previous_reading", "current_reading"]:
            self.reading_vars[key].set("")
        messagebox.showinfo("Saved", f"Reading saved. Consumption: {units:g} units.")
        self.refresh_all()

    def generate_bill(self):
        cid = self.bill_consumer.get().strip().upper()
        period = self.bill_period.get().strip()
        if not valid_consumer_id(cid) or not re.fullmatch(r"\d{4}-\d{2}", period):
            messagebox.showerror("Invalid input", "Use a valid consumer ID and billing period such as 2026-12.")
            return
        try:
            datetime.strptime(period, "%Y-%m")
        except ValueError:
            messagebox.showerror("Invalid period", "Enter a valid month in YYYY-MM format.")
            return
        cdf = self.consumers()
        person = cdf[cdf["consumer_id"] == cid]
        rdf = self.readings()
        selected = rdf[(rdf["consumer_id"] == cid) & rdf["reading_date"].astype(str).str.startswith(period)]
        if person.empty:
            messagebox.showerror("Not found", "Consumer is not registered.")
            return
        if selected.empty:
            messagebox.showwarning("No readings", "No meter readings found for this consumer and month.")
            return
        units = float(selected["units"].sum())
        amount = calculate_bill(units, self.tariffs())
        consumer = person.iloc[0]
        lines = [
            "             ELECTRICITY CONSUMPTION BILL",
            "=" * 55,
            f"Consumer ID    : {cid}",
            f"Consumer Name  : {consumer['name']}",
            f"Building       : {consumer['building_name']} ({consumer['building_type']})",
            f"Meter Number   : {consumer['meter_no']}",
            f"Billing Period : {period}",
            "-" * 55,
            f"Total Units    : {units:g} kWh",
            f"Energy Charges : Rs. {amount:,.2f}",
            "Other charges  : Not included",
            "=" * 55,
            f"TOTAL PAYABLE  : Rs. {amount:,.2f}",
            "",
            "Note: Demonstration tariff only. Confirm official rates and",
            "taxes/fees before using this bill for actual payment."
        ]
        self.current_bill = "\n".join(lines)
        self.bill_output.delete("1.0", "end")
        self.bill_output.insert("1.0", self.current_bill)

    def save_bill(self):
        if not self.current_bill:
            messagebox.showwarning("No bill", "Calculate a bill first.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")],
                                            initialfile="electricity_bill.txt")
        if path:
            Path(path).write_text(self.current_bill, encoding="utf-8")
            messagebox.showinfo("Saved", "Bill saved successfully.")

    def add_sustainability(self):
        data = {k: v.get().strip() for k, v in self.sustain_vars.items()}
        data["consumer_id"] = data["consumer_id"].upper()
        if not valid_consumer_id(data["consumer_id"]):
            messagebox.showerror("Invalid ID", "Enter a valid consumer ID, for example CON101.")
            return
        if self.consumers().query("consumer_id == @data['consumer_id']").empty:
            messagebox.showerror("Not found", "Register the consumer first.")
            return
        try:
            datetime.strptime(data["report_month"], "%Y-%m")
            renewable = float(data["renewable_units"])
            if renewable < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid data", "Enter month as YYYY-MM and renewable units as zero or more.")
            return
        data["renewable_units"] = renewable
        df = load_data(SUSTAINABILITY_FILE, SUSTAINABILITY_COLUMNS)
        save_data(pd.concat([df, pd.DataFrame([data])], ignore_index=True), SUSTAINABILITY_FILE)
        self.sustain_vars["renewable_units"].set("")
        self.sustain_vars["notes"].set("")
        messagebox.showinfo("Saved", "Sustainability record saved.")
        self.refresh_all()

    def refresh_analysis(self):
        rdf = self.readings()
        cdf = self.consumers()
        self.analysis_text.delete("1.0", "end")
        if rdf.empty:
            self.analysis_text.insert("end", "No readings available yet. Register a consumer and add meter readings first.")
            return
        rdf["reading_date"] = pd.to_datetime(rdf["reading_date"], errors="coerce")
        rdf["month"] = rdf["reading_date"].dt.to_period("M").astype(str)
        avg = float(np.mean(rdf["units"].to_numpy()))
        std = float(np.std(rdf["units"].to_numpy()))
        threshold = avg + 2 * std
        high = rdf[rdf["units"] > threshold] if std > 0 else rdf.iloc[0:0]
        joined = rdf.merge(cdf[["consumer_id", "building_type", "building_name"]], on="consumer_id", how="left")
        building = joined.groupby("building_name", dropna=False)["units"].sum().sort_values(ascending=False)
        monthly = rdf.groupby("month")["units"].sum().sort_index()
        lines = [
            "ELECTRICITY CONSUMPTION ANALYSIS",
            "=" * 58,
            f"Number of reading records : {len(rdf)}",
            f"Total electricity usage   : {rdf['units'].sum():,.2f} kWh",
            f"Average per reading       : {avg:,.2f} kWh",
            f"Standard deviation        : {std:,.2f} kWh",
            "",
            "UNUSUALLY HIGH USAGE",
            "-" * 58,
            f"Detection rule: reading > average + 2 × standard deviation ({threshold:.2f} kWh).",
        ]
        if high.empty:
            lines.append("No unusually high readings detected using this statistical rule.")
        else:
            for _, row in high.iterrows():
                lines.append(f"{row['consumer_id']} | {row['reading_date'].date()} | {row['units']:.2f} kWh")
        lines += ["", "BUILDING-WISE CONSUMPTION", "-" * 58]
        for name, units in building.items():
            lines.append(f"{name}: {units:.2f} kWh")
        lines += ["", "MONTH-WISE CONSUMPTION", "-" * 58]
        for month, units in monthly.items():
            lines.append(f"{month}: {units:.2f} kWh")
        lines += ["", "WEEKLY SUMMARY", "-" * 58]
        rdf["week"] = rdf["reading_date"].dt.to_period("W").astype(str)
        for week, units in rdf.groupby("week")["units"].sum().items():
            lines.append(f"{week}: {units:.2f} kWh")
        self.analysis_text.insert("end", "\n".join(lines))

    def export_report(self):
        rdf = self.readings()
        if rdf.empty:
            messagebox.showwarning("No data", "Add meter readings before exporting a report.")
            return
        cdf = self.consumers()
        merged = rdf.merge(cdf, on=["consumer_id", "meter_no"], how="left")
        merged["estimated_bill_inr"] = merged["units"].apply(lambda x: calculate_bill(x, self.tariffs()))
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")],
                                            initialfile="electricity_consumption_report.csv")
        if path:
            merged.to_csv(path, index=False)
            messagebox.showinfo("Exported", "Consumption report exported successfully.")

    def refresh_all(self):
        cdf = self.consumers()
        rdf = self.readings()
        self.fill_tree(self.consumer_tree, cdf)
        self.fill_tree(self.reading_tree, rdf)
        self.fill_tree(self.recent_tree, rdf.tail(10).iloc[::-1])
        sdf = load_data(SUSTAINABILITY_FILE, SUSTAINABILITY_COLUMNS)
        self.fill_tree(self.sustain_tree, sdf)
        self.stat_vars["consumers"].set(str(len(cdf)))
        self.stat_vars["readings"].set(str(len(rdf)))
        self.stat_vars["units"].set(f"{rdf['units'].sum():,.1f}")
        self.stat_vars["average"].set(f"{np.mean(rdf['units']):,.1f}" if not rdf.empty else "0")
        self.refresh_dashboard_charts()
        self.refresh_page_charts()
        self.refresh_analysis()

if __name__ == "__main__":
    root = tk.Tk()
    app = ElectricityApp(root)
    root.mainloop()
