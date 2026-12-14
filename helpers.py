# AI assistance: I used Claude (Anthropic) as a tutor. It explained datetime,
# zoneinfo and time zone handling, suggested the edge cases to cover, and
# reviewed my code. The code is my own.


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


def deadline_label(deadline, time_zone):
    days = days_left(deadline, time_zone)

    if days is None:
        return ""

    if days is not None:
        if days == 1:
            return "1 day left"
        elif days > 0:
            return f"{days} days left"
        elif days == 0:
            return "Due today"
        else:
            return "Deadline passed"
