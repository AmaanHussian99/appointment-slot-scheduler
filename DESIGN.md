# System Design Note: Cloud-Kitchen Appointment Slot Scheduler

## 1. Data Models
- **Outlet**: Represents one of the 12 cloud-kitchen outlets (`outlet_id`, `name`, `timezone`, `open_time`, `close_time`, `slot_duration_mins`, `buffer_mins`, `holidays`).
- **Booking**: Represents a confirmed reservation (`booking_id`, `outlet_id`, `start_utc`, `end_utc`, `customer_name`). All timestamps are normalized and stored in UTC to prevent daylight saving or cross-timezone drift.

## 2. Core Algorithms
- **Slot Generation**: Converts the target date's `open_time` and `close_time` from the outlet's local timezone into timezone-aware `datetime` objects. Iterates from `open_time` in steps of `slot_duration_mins + buffer_mins`. A candidate slot is marked available only if `slot_end <= close_time` and it does not overlap any existing booking (including buffer margins).
- **Conflict Detection**: Two intervals `[A_start, A_end)` and `[B_start, B_end)` overlap if `A_start < B_end` and `A_end > B_start`. Buffer windows are enforced around existing bookings to prevent back-to-back kitchen bottlenecks.

## 3. Edge Cases Handled
- **Holidays**: Any date matching the outlet's holiday calendar returns zero slots and rejects direct booking attempts.
- **Boundary Conditions**: Slots ending exactly at `close_time` are valid; slots exceeding `close_time` by even 1 minute are excluded/rejected.
- **Invalid Inputs**: Non-existent outlet IDs, unaligned/invalid time formats, and duplicate or partially overlapping bookings raise localized `BookingError` exceptions.
- **Localisation**: All user-facing messages are decoupled into JSON locale dictionaries (`en`, `hi`, `gu`) with automatic fallback to English.