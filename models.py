from dataclasses import dataclass, field
from datetime import date, datetime, time


@dataclass
class Outlet:
    outlet_id: str
    name: str
    timezone: str
    open_time: time
    close_time: time
    slot_duration_mins: int = 30
    buffer_mins: int = 10
    holidays: set[date] = field(default_factory=set)


@dataclass
class Booking:
    booking_id: str
    outlet_id: str
    start_utc: datetime
    end_utc: datetime
    customer_name: str