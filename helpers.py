from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def days_left(deadline, time_zone):
    if deadline is None:
        return None

    try:
        zone = ZoneInfo(time_zone) if time_zone else ZoneInfo("UTC")
    except ZoneInfoNotFoundError:
        zone = ZoneInfo("UTC")

    try:
        due = datetime.strptime(deadline, "%Y-%m-%d %H:%M")
    except ValueError:
        try:
            due = datetime.strptime(deadline, "%Y-%m-%d")
        except ValueError:
            return None

    due = due.replace(tzinfo=zone)
    now = datetime.now(zone)

    return (due - now).days
