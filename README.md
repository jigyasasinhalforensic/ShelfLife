# ShelfLife — Warranty, Receipt & Subscription Vault

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/UI-PySide6-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![Google Gemini](https://img.shields.io/badge/AI-Google%20Gemini%20API-4285F4?style=for-the-badge&logo=google&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)

**ShelfLife** is a standalone, local-first Windows desktop application that protects purchases, tracks warranty & return deadlines, and prevents surprise subscription renewals—powered by multimodal **Google Gemini AI** receipt extraction and **SQLite** local storage.

---

## Key Features

- **Multimodal AI Receipt & Invoice Extraction:** Select any receipt photo (`.jpg`, `.png`, `.webp`) or digital invoice (`.pdf`) to automatically extract the product/service name, vendor, purchase date, price, warranty duration, return deadline, and serial/IMEI number using Pydantic-enforced structured outputs.
- **Dual-Vault Tracking:**
  - **Products & Warranties:** Color-coded status badges (`Active`, `Expiring Soon`, `Expired`), return window countdowns, serial number indexing, and permanent local receipt archiving.
  - **Subscriptions & Free Trials:** Monitors monthly, quarterly, and yearly recurring plans, estimates monthly subscription spend, flags free trials before auto-billing, and advances billing dates in one click.
- **Native Windows Toast Notifications:** Automatically scans upcoming expirations on launch and triggers a native Windows desktop notification for any warranty, return window, or trial ending within 7 days.
- **One-Click Warranty Claim PDFs:** Generates a clean, support-ready single-page PDF (`ReportLab`) combining purchase metadata, serial number, warranty status, and the embedded proof-of-purchase image.
- **Spreadsheet Ledger Export:** Exports all tracked products and subscriptions into a timestamped `.csv` file.
- **100% Local & Private:** All records, receipts, and API keys stay locally on your machine (`data/` and `.env` are gitignored).

---

## Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Desktop GUI** | Python 3, PySide6 (Native Qt Widgets & Custom QSS Styling) |
| **Multimodal AI** | Google GenAI SDK (`gemini-2.5-flash` / `gemini-3.5-flash-lite`) + Pydantic |
| **Database & Storage** | SQLite3 + Local File Vault (`data/receipts/`) |
| **Document Generation** | ReportLab, Pillow (PDF Claim Packs), Python `csv` |
| **OS Integration** | `winotify` (Windows Toast Alerts), PyInstaller (Standalone `.exe`) |

---

## Project Structure

```text
ShelfLife/
├── main.py                  # PySide6 desktop GUI, modals, background scan worker & entry point
├── requirements.txt         # Project dependencies
├── .env.example             # Template for GEMINI_API_KEY
├── .gitignore               # Excludes .env, venv/, dist/, build/, and local data/
├── backend/
│   ├── __init__.py
│   ├── database.py          # SQLite schema, date-math countdowns & CRUD operations
│   ├── models.py            # Pydantic schemas for items, subscriptions & Gemini JSON output
│   ├── extractor.py         # Multimodal receipt/PDF parser & local receipt archiver
│   ├── exporter.py          # ReportLab Warranty Claim PDF & CSV ledger generators
│   └── notifier.py          # 7-day expiration scanner & native Windows toast notifier
└── data/                    # Auto-created at runtime (gitignored)
    ├── shelflife.db
    ├── receipts/
    └── exports/