from datetime import date, datetime
from zoneinfo import ZoneInfo
import pytest

from scheduler import BookingError, create_default_network


@pytest.fixture
def service():
    return create_default_network()


def test_network_has_12_outlets(service):
    assert len(service.outlets) == 12


def test_slot_generation_with_buffer_and_timezone(service):
    # 09:00 to 12:00 with 30m slot + 10m buffer -> 09:00, 09:40, 10:20, 11:00 (4 slots)
    slots = service.generate_available_slots("CK-01", date(2026, 12, 22))
    assert len(slots) == 4
    assert slots[0]["start"] == "2026-12-22T09:00:00+05:30"
    assert slots[-1]["end"] == "2026-12-22T11:30:00+05:30"

    # Outlet 11 uses Asia/Dubai (+04:00)
    dubai_slots = service.generate_available_slots("CK-11", date(2026, 12, 22))
    assert dubai_slots[0]["start"] == "2026-12-22T09:00:00+04:00"


def test_double_booking_and_buffer_overlap_rejected(service):
    tz = ZoneInfo("Asia/Kolkata")
    slot_start = datetime(2026, 12, 22, 9, 0, tzinfo=tz)
    res = service.book_slot("CK-01", slot_start, "Aarav", lang="en")
    assert res["message"] == "Appointment slot successfully booked."

    # Exact double booking fails
    with pytest.raises(BookingError, match="Slot conflict"):
        service.book_slot("CK-01", slot_start, "Riya", lang="en")

    # Partial overlap inside 10-min buffer (09:35 overlaps 09:00-09:30 + 10m buffer) fails
    buffer_overlap = datetime(2026, 12, 22, 9, 35, tzinfo=tz)
    with pytest.raises(BookingError):
        service.book_slot("CK-01", buffer_overlap, "Kabir", lang="en")


def test_boundary_conditions(service):
    tz = ZoneInfo("Asia/Kolkata")
    # Exact opening boundary succeeds
    open_slot = datetime(2026, 12, 22, 9, 0, tzinfo=tz)
    assert service.book_slot("CK-02", open_slot, "Dev")["outlet_id"] == "CK-02"

    # Exact closing boundary (11:30 to 12:00 when close_time is 12:00) succeeds
    exact_close_slot = datetime(2026, 12, 22, 11, 30, tzinfo=tz)
    assert service.book_slot("CK-02", exact_close_slot, "Meera")["outlet_id"] == "CK-02"

    # Exceeding close_time by 1 minute (11:31 to 12:01) fails
    past_close_slot = datetime(2026, 12, 22, 11, 31, tzinfo=tz)
    with pytest.raises(BookingError, match="outside outlet working hours"):
        service.book_slot("CK-02", past_close_slot, "Neha", lang="en")


def test_holiday_handling(service):
    holiday_date = date(2026, 12, 25)
    assert service.generate_available_slots("CK-01", holiday_date) == []

    tz = ZoneInfo("Asia/Kolkata")
    with pytest.raises(BookingError, match="closed on this holiday"):
        service.book_slot("CK-01", datetime(2026, 12, 25, 10, 0, tzinfo=tz), "Isha", lang="en")


def test_localisation_hindi_and_gujarati(service):
    tz = ZoneInfo("Asia/Kolkata")
    holiday_dt = datetime(2026, 12, 25, 10, 0, tzinfo=tz)

    with pytest.raises(BookingError, match="इस अवकाश के दिन आउटलेट बंद है।"):
        service.book_slot("CK-01", holiday_dt, "User", lang="hi")

    with pytest.raises(BookingError, match="આ રજાના દિવસે આઉટલેટ બંધ છે."):
        service.book_slot("CK-01", holiday_dt, "User", lang="gu")