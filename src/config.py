"""Shared settings. All paths are built relative to the project folder."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SQL_DIR = ROOT / "sql"
OUTPUT_DIR = ROOT / "outputs"
CHART_DIR = OUTPUT_DIR / "charts"
FESTIVAL_FILE = DATA_DIR / "festivals.csv"

SEED = 42
N_CUSTOMERS = 1000
N_TRANSACTIONS = 50_000
START_DATE = "2024-01-01"
END_DATE = "2025-12-31"   # 24 months
MAX_AMOUNT = 1_000_000    # anything above this (INR) is treated as invalid

# category -> (merchants, typical purchase amount in INR)
CATEGORIES = {
    "Groceries": (["BigBasket", "DMart", "Reliance Fresh"], 900),
    "Dining": (["Swiggy", "Zomato", "Barbeque Nation"], 600),
    "Fuel": (["Indian Oil", "HP Petrol", "Bharat Petroleum"], 1500),
    "Shopping": (["Amazon", "Flipkart", "Myntra"], 2000),
    "Travel": (["IRCTC", "MakeMyTrip", "IndiGo"], 4500),
    "Electronics": (["Croma", "Reliance Digital", "Vijay Sales"], 7000),
    "Entertainment": (["BookMyShow", "PVR INOX", "Netflix"], 500),
    "Utilities": (["Airtel", "Jio", "Electricity Board"], 1100),
}
CITIES = ["Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Chennai",
          "Kolkata", "Pune", "Ahmedabad", "Jaipur", "Bhubaneswar"]
TYPES = ["purchase", "refund"]
