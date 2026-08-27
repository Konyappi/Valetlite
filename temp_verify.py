from backend.routers import tickets
from backend.models import Ticket, Rate
import time

class DummySession:
    def get(self, model, key):
        return Rate(vehicle_type='MOBIL', first_hour=10000, next_hour=5000, rounding_min=30, daily_cap=60000)

for seconds in [0, 1799, 1800, 3600, 5400, 7200, 10800]:
    t = Ticket(id='x', plate='ABC', vehicle_type='MOBIL', checkin_at_utc=int(time.time()) - seconds, status='PARKED')
    print(seconds, '->', tickets._calc_fee(DummySession(), t))
