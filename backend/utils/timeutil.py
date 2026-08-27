import datetime
from dateutil import tz

def local_day_range_utc(day_str:str, tz_name:str):
    local = tz.gettz(tz_name)
    start_local = datetime.datetime.fromisoformat(day_str).replace(tzinfo=local)
    end_local = start_local + datetime.timedelta(days=1)
    start_utc = int(start_local.astimezone(tz.UTC).timestamp())
    end_utc = int(end_local.astimezone(tz.UTC).timestamp())
    return start_utc, end_utc
