# Appointment Slot Scheduler — Cloud-Kitchen Network

Backend slot booking service supporting 12 cloud-kitchen outlets with timezone-aware slot generation, buffer management, double-booking prevention, and multi-language localisation (`English`, `Hindi`, `Gujarati`).

## Project Structure
- `DESIGN.md` — Architecture, data models, algorithms, and edge cases.
- `models.py` — Data classes for `Outlet` and `Booking`.
- `i18n.py` & `locales/` — Externalized JSON message bundles (`en`, `hi`, `gu`).
- `scheduler.py` — Core slot generation and thread-safe booking engine.
- `test_scheduler.py` — Automated test suite covering overlaps, boundaries, holidays, timezones, and localisation.

## Setup & Installation
1. Ensure **Python 3.10+** is installed.
2. Install dependencies:
   ```bash
   pip install pytest tzdata