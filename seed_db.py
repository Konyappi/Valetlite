import os
import random
import sqlite3
import string
import time
import uuid
from pathlib import Path

DB_FILE = Path(os.getenv("DATABASE_FILE", "./valetlite.db"))
SCHEMA_FILE = Path(os.getenv("SCHEMA_FILE", "./backend/schema.sql"))
RATE_CONFIG = {
    "MOBIL": {"first_hour": 10000, "next_hour": 5000, "daily_cap": 60000},
    "MOTOR": {"first_hour": 10000, "next_hour": 5000, "daily_cap": 30000},
}
STATUS_DISTRIBUTION = [
    ("RELEASED", 0.30),
    ("PARKED", 0.30),
    ("PENDING_VIDEO", 0.20),
    ("CANCELLED", 0.20),
]
VIDEO_STATUS_FOR_STATUS = {
    "PARKED": ["NONE", "NONE", "NONE", "UPLOADED"],
    "PENDING_VIDEO": ["UPLOADED", "READY", "FAILED"],
    "RELEASED": ["NONE", "NONE", "UPLOADED", "READY", "FAILED"],
    "CANCELLED": ["NONE", "NONE", "FAILED"],
}
PARKING_SLOTS = [f"P{i}" for i in range(1, 51)]
CAPTURE_CODE_ALPHABET = string.ascii_uppercase + string.digits


def weighted_choice(choices):
    total = sum(weight for _, weight in choices)
    r = random.random() * total
    upto = 0.0
    for value, weight in choices:
        if upto + weight >= r:
            return value
        upto += weight
    return choices[-1][0]


def random_plate():
    prefix = random.choice(string.ascii_uppercase)
    digits = random.randint(1, 4)
    middle = ''.join(random.choices(string.digits, k=digits))
    suffix = ''.join(random.choices(string.ascii_uppercase, k=random.randint(1, 2)))
    return f"{prefix}{middle}{suffix}"


def random_parking_slot():
    if random.random() < 0.15:
        return None
    return random.choice(PARKING_SLOTS)


def random_capture_code():
    return ''.join(random.choices(CAPTURE_CODE_ALPHABET, k=6))


def round_to_minutes(seconds, minute_block=30):
    minutes = (seconds + 59) // 60
    return ((minutes + minute_block - 1) // minute_block) * minute_block


def compute_fee(vehicle_type, elapsed_seconds):
    rate = RATE_CONFIG[vehicle_type]
    if elapsed_seconds <= 0:
        return rate["first_hour"]
    rounded_minutes = round_to_minutes(elapsed_seconds, 30)
    if rounded_minutes <= 60:
        fee = rate["first_hour"]
    else:
        extra_blocks = (rounded_minutes - 60) // 30
        fee = rate["first_hour"] + extra_blocks * rate["next_hour"]
    if rate["daily_cap"] is not None:
        fee = min(fee, rate["daily_cap"])
    return fee


def init_schema(con):
    if not SCHEMA_FILE.exists():
        raise FileNotFoundError(f"Schema file not found: {SCHEMA_FILE}")
    con.executescript(SCHEMA_FILE.read_text())


def seed_database(con, ticket_count=250):
    now = int(time.time())
    insert_ticket = "INSERT OR IGNORE INTO ticket (id, plate, vehicle_type, checkin_at_utc, checkout_at_utc, status, video_status, parking_slot) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
    insert_payment = "INSERT OR IGNORE INTO payment (id, ticket_id, amount, method, paid_at_utc) VALUES (?, ?, ?, ?, ?)"
    insert_video = "INSERT OR IGNORE INTO video (id, ticket_id, path_mp4, path_thumb, duration_s, size_bytes, checksum, created_at_utc) VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
    insert_capturecode = "INSERT OR IGNORE INTO capturecode (code, ticket_id, expires_at_utc) VALUES (?, ?, ?)"

    ticket_ids = []
    for _ in range(ticket_count):
        ticket_id = str(uuid.uuid4())
        vehicle_type = random.choice(["MOBIL", "MOTOR"])
        status = weighted_choice(STATUS_DISTRIBUTION)
        video_status = random.choice(VIDEO_STATUS_FOR_STATUS[status])
        age_days = random.uniform(0, 60)
        checkin_at_utc = now - int(age_days * 24 * 60 * 60)
        checkout_at_utc = None
        if status in ("RELEASED", "CANCELLED"):
            min_duration = 10 * 60
            max_duration = min(48 * 60 * 60, (now - checkin_at_utc))
            duration = random.randint(min_duration, max(60, max_duration))
            checkout_at_utc = checkin_at_utc + duration
            if checkout_at_utc > now:
                checkout_at_utc = now - random.randint(0, 300)
        parking_slot = random_parking_slot()

        con.execute(insert_ticket, (ticket_id, random_plate(), vehicle_type, checkin_at_utc, checkout_at_utc, status, video_status, parking_slot))
        ticket_ids.append((ticket_id, vehicle_type, status, video_status, checkin_at_utc, checkout_at_utc))

    for ticket_id, vehicle_type, status, video_status, checkin_at_utc, checkout_at_utc in ticket_ids:
        if status == "RELEASED":
            elapsed_seconds = max(0, (checkout_at_utc or now) - checkin_at_utc)
            amount = compute_fee(vehicle_type, elapsed_seconds)
            paid_at_utc = checkout_at_utc or now
            method = random.choice(["CASH", "NONCASH"])
            con.execute(insert_payment, (str(uuid.uuid4()), ticket_id, amount, method, paid_at_utc))

        if video_status != "NONE":
            created_at_utc = int(time.time())
            duration_s = random.randint(30, 180)
            size_bytes = random.randint(800_000, 7_000_000)
            path_mp4 = f"storage/videos/{time.strftime('%Y/%m')}/{ticket_id}.mp4"
            path_thumb = f"storage/videos/{time.strftime('%Y/%m')}/{ticket_id}.jpg"
            checksum = uuid.uuid4().hex
            con.execute(insert_video, (str(uuid.uuid4()), ticket_id, path_mp4, path_thumb, duration_s, size_bytes, checksum, created_at_utc))

        if status in ("PARKED", "PENDING_VIDEO"):
            code = random_capture_code()
            expires_at_utc = now + random.randint(5 * 60, 30 * 60)
            con.execute(insert_capturecode, (code, ticket_id, expires_at_utc))

    con.commit()
    print(f"Seeded {ticket_count} tickets into {DB_FILE}")


def main():
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(DB_FILE)) as con:
        init_schema(con)
        seed_database(con)


if __name__ == "__main__":
    main()
