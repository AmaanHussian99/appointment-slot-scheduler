from datetime import date, datetime, time, timedelta
from threading import Lock
from uuid import uuid4
from zoneinfo import ZoneInfo

from i18n import get_message
from models import Booking, Outlet


class BookingError(Exception):
    """Raised when a booking or query violates scheduling constraints."""


class SlotSchedulerService:
    def __init__(self, outlets: list[Outlet]):
        self.outlets: dict[str, Outlet] = {o.outlet_id: o for o in outlets}
        self.bookings: dict[str, list[Booking]] = {o.outlet_id: [] for o in outlets}
        self._lock = Lock()

    def _get_outlet(self, outlet_id: str, lang: str) -> Outlet:
        outlet = self.outlets.get(outlet_id)
        if not outlet:
            raise BookingError(get_message("ERR_OUTLET_NOT_FOUND", lang))
        return outlet

    def _has_conflict(self, outlet: Outlet, start_utc: datetime, end_utc: datetime) -> bool:
        buffer_delta = timedelta(minutes=outlet.buffer_mins)
        for existing in self.bookings[outlet.outlet_id]:
            blocked_start = existing.start_utc - buffer_delta
            blocked_end = existing.end_utc + buffer_delta
            if start_utc < blocked_end and end_utc > blocked_start:
                return True
        return False

    def generate_available_slots(
        self, outlet_id: str, target_date: date, lang: str = "en"
    ) -> list[dict[str, str]]:
        """Generate available local-time slots for an outlet on a given date."""
        outlet = self._get_outlet(outlet_id, lang)
        if target_date in outlet.holidays:
            return []

        tz = ZoneInfo(outlet.timezone)
        current_local = datetime.combine(target_date, outlet.open_time, tzinfo=tz)
        close_local = datetime.combine(target_date, outlet.close_time, tzinfo=tz)

        slot_delta = timedelta(minutes=outlet.slot_duration_mins)
        step_delta = timedelta(minutes=outlet.slot_duration_mins + outlet.buffer_mins)

        available_slots = []
        with self._lock:
            while current_local + slot_delta <= close_local:
                slot_end_local = current_local + slot_delta
                start_utc = current_local.astimezone(ZoneInfo("UTC"))
                end_utc = slot_end_local.astimezone(ZoneInfo("UTC"))

                if not self._has_conflict(outlet, start_utc, end_utc):
                    available_slots.append(
                        {
                            "start": current_local.isoformat(),
                            "end": slot_end_local.isoformat(),
                        }
                    )
                current_local += step_delta

        return available_slots

    def book_slot(
        self,
        outlet_id: str,
        start_local: datetime,
        customer_name: str,
        lang: str = "en",
    ) -> dict:
        """Book a slot if valid, within working hours, non-holiday, and conflict-free."""
        outlet = self._get_outlet(outlet_id, lang)
        tz = ZoneInfo(outlet.timezone)

        if start_local.tzinfo is None:
            start_local = start_local.replace(tzinfo=tz)
        else:
            start_local = start_local.astimezone(tz)

        booking_date = start_local.date()
        if booking_date in outlet.holidays:
            raise BookingError(get_message("ERR_HOLIDAY", lang))

        open_local = datetime.combine(booking_date, outlet.open_time, tzinfo=tz)
        close_local = datetime.combine(booking_date, outlet.close_time, tzinfo=tz)
        end_local = start_local + timedelta(minutes=outlet.slot_duration_mins)

        if start_local < open_local or end_local > close_local:
            raise BookingError(get_message("ERR_OUTSIDE_HOURS", lang))

        start_utc = start_local.astimezone(ZoneInfo("UTC"))
        end_utc = end_local.astimezone(ZoneInfo("UTC"))

        with self._lock:
            if self._has_conflict(outlet, start_utc, end_utc):
                raise BookingError(get_message("ERR_DOUBLE_BOOKING", lang))

            booking = Booking(
                booking_id=str(uuid4()),
                outlet_id=outlet_id,
                start_utc=start_utc,
                end_utc=end_utc,
                customer_name=customer_name,
            )
            self.bookings[outlet_id].append(booking)

        return {
            "booking_id": booking.booking_id,
            "outlet_id": outlet_id,
            "start": start_local.isoformat(),
            "end": end_local.isoformat(),
            "message": get_message("MSG_BOOKING_CONFIRMED", lang),
        }


def create_default_network() -> SlotSchedulerService:
    """Initialize the 12 cloud-kitchen outlets across timezones."""
    holidays = {date(2026, 12, 25)}
    outlets = [
        Outlet(
            outlet_id=f"CK-{i:02d}",
            name=f"Cloud Kitchen Outlet {i}",
            timezone="Asia/Kolkata" if i <= 10 else "Asia/Dubai",
            open_time=time(9, 0),
            close_time=time(12, 0),
            slot_duration_mins=30,
            buffer_mins=10,
            holidays=holidays,
        )
        for i in range(1, 13)
    ]
    return SlotSchedulerService(outlets)