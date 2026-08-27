from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlmodel import Session, select
from ..db import get_session
from ..models import (
    Ticket, TicketStatus, VehicleType, Payment, Rate, Video, CaptureCode, VideoStatus
)
from ..utils.idgen import new_id
from ..config import CAPTURE_CODE_TTL_MIN, STORAGE_DIR, TIMEZONE
from ..utils.timeutil import local_day_range_utc
from pydantic import BaseModel
from ..security import current_user, require_role
import math, os, time, secrets, string  # <--- tambah secrets & string

# Override batas upload jadi 200MB
MAX_UPLOAD_MB = 200
PARKING_SLOTS = [f"{row}{num}" for row in ("A", "B") for num in range(1, 11)]
ACTIVE_TICKET_STATUSES = (TicketStatus.PARKED, TicketStatus.PENDING_VIDEO)
MAX_BILLABLE_PERIODS = 5  # 1 periode awal + 4 kali kenaikan
BILLING_INTERVAL_SECONDS = 1800  # 30 menit per periode
INITIAL_FEE = 10000
NEXT_PERIOD_FEE = 5000

class TicketCreate(BaseModel):
    plate: str
    vehicle_type: str  # "MOBIL" atau "MOTOR"
    parking_slot: str | None = None

router = APIRouter(prefix='/api', tags=['tickets'])

# =========================
# CREATE TICKET
# =========================
@router.post('/tickets')
def create_ticket(
    plate: str,
    vehicle_type: str,
    parking_slot: str | None = None,
    session: Session = Depends(get_session),
):
    vt = vehicle_type.upper()
    if vt not in (VehicleType.MOBIL, VehicleType.MOTOR):
        raise HTTPException(400, detail='invalid_vehicle_type')

    now = int(time.time())
    plate_norm = plate.strip().upper()
    slot_norm = _normalize_slot(parking_slot)
    if slot_norm and _slot_is_occupied(session, slot_norm):
        raise HTTPException(400, detail='parking_slot_occupied')

    # Generate kode capture acak (tidak lagi sama dengan plat)
    alphabet = string.ascii_uppercase + string.digits
    code = ''.join(secrets.choice(alphabet) for _ in range(8))

    t = Ticket(
        id=new_id(),
        plate=plate_norm,
        vehicle_type=vt,
        checkin_at_utc=now,
        status=TicketStatus.PARKED,
        parking_slot=slot_norm,
    )
    session.add(t)

    cap = CaptureCode(
        code=code,
        ticket_id=t.id,
        expires_at_utc=now + CAPTURE_CODE_TTL_MIN * 60
    )
    session.add(cap)

    session.commit()
    return {
        "ticket_id": t.id,
        "capture_code": code,
        "expires_at_utc": cap.expires_at_utc,
        "plate": plate_norm,
        "vehicle_type": vt,
        "parking_slot": slot_norm,
    }

@router.post("/tickets-json")
def create_ticket_json(
    payload: TicketCreate,
    session: Session = Depends(get_session),
):
    return create_ticket(payload.plate, payload.vehicle_type, payload.parking_slot, session)

def _normalize_slot(slot: str | None) -> str | None:
    if not slot:
        return None
    slot_norm = slot.strip().upper().replace(" ", "")
    if slot_norm not in PARKING_SLOTS:
        raise HTTPException(400, detail='invalid_parking_slot')
    return slot_norm

def _slot_is_occupied(session: Session, slot: str) -> bool:
    existing = session.exec(
        select(Ticket).where(
            Ticket.parking_slot == slot,
            Ticket.status.in_(ACTIVE_TICKET_STATUSES),
        )
    ).first()
    return existing is not None

@router.get('/parking-slots')
def list_parking_slots(session: Session = Depends(get_session)):
    active = session.exec(
        select(Ticket).where(
            Ticket.parking_slot.is_not(None),
            Ticket.status.in_(ACTIVE_TICKET_STATUSES),
        )
    ).all()
    by_slot = {t.parking_slot: t for t in active}
    slots = []
    for slot in PARKING_SLOTS:
        ticket = by_slot.get(slot)
        slots.append({
            "slot": slot,
            "occupied": ticket is not None,
            "ticket_id": ticket.id if ticket else None,
            "plate": ticket.plate if ticket else None,
            "vehicle_type": ticket.vehicle_type if ticket else None,
            "checkin_at_utc": ticket.checkin_at_utc if ticket else None,
            "status": ticket.status if ticket else None,
        })
    return slots

# =========================
# LIST TICKETS
# =========================
@router.get('/tickets')
def list_tickets(
    status: str | None = None,
    plate: str | None = None,
    session: Session = Depends(get_session),
):
    stmt = select(Ticket)
    if status:
        stmt = stmt.where(Ticket.status == status.upper())
    if plate:
        stmt = stmt.where(Ticket.plate.contains(plate.strip().upper()))
    rows = session.exec(stmt.order_by(Ticket.checkin_at_utc.desc())).all()
    return rows

# =========================
# UPLOAD (Wajib Login)
# =========================
@router.post('/upload')
def upload_video(
    code: str = Query(...),
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
    user = Depends(current_user),  # <--- WAJIB LOGIN
):
    cap = session.get(CaptureCode, code)
    if not cap or cap.expires_at_utc < int(time.time()):
        raise HTTPException(400, detail='invalid_or_expired_code')

    ticket = session.get(Ticket, cap.ticket_id)
    if not ticket:
        raise HTTPException(404, detail='ticket_not_found')

    content = file.file.read()
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, detail='file_too_large')

    # simpan file
    os.makedirs(STORAGE_DIR, exist_ok=True)
    vid_id = new_id()
    path = os.path.join(STORAGE_DIR, f"{vid_id}.mp4")
    with open(path, "wb") as f:
        f.write(content)

    # simpan metadata
    v = Video(id=vid_id, ticket_id=ticket.id, path_mp4=path, size_bytes=len(content))
    session.add(v)

    # update ticket
    ticket.video_status = VideoStatus.UPLOADED
    if ticket.status == TicketStatus.PARKED:
        ticket.status = TicketStatus.PENDING_VIDEO
    session.add(ticket)
    session.commit()

    return {"ticket_id": ticket.id, "video_id": vid_id}

# =========================
# PERHITUNGAN FEE (30 menit awal 10.000, lalu +5.000 per 30 menit sampai 4 kali kenaikan)
# =========================
def _calc_fee(session: Session, ticket: Ticket) -> int:
    rate = session.get(Rate, ticket.vehicle_type)
    if not rate:
        raise HTTPException(500, detail='rate_not_configured')
    elapsed_seconds = max(0, int(time.time()) - ticket.checkin_at_utc)
    elapsed_periods = max(1, elapsed_seconds // BILLING_INTERVAL_SECONDS + 1)
    billable_periods = min(elapsed_periods, MAX_BILLABLE_PERIODS)
    initial_fee = rate.first_hour or INITIAL_FEE
    increment_fee = rate.next_hour or NEXT_PERIOD_FEE
    return initial_fee + max(0, billable_periods - 1) * increment_fee

# =========================
# CHECKOUT (Konfirmasi Kepemilikan Wajib)
# =========================
@router.post('/checkout/{ticket_id}')
def checkout(
    ticket_id: str,
    method: str = Query(..., pattern="^(?i)(CASH|NONCASH)$"),
    confirm_code: str = Query(...),  # tak lagi dibatasi 6 digit
    session: Session = Depends(get_session),
):
    ticket = session.get(Ticket, ticket_id)
    if not ticket:
        raise HTTPException(404, detail='ticket_not_found')
    if ticket.status not in (TicketStatus.PARKED, TicketStatus.PENDING_VIDEO):
        raise HTTPException(400, detail='invalid_status')

    # Pastikan confirm_code = kode capture milik tiket (acak, tidak sama dengan plat)
    cap = session.get(CaptureCode, confirm_code.strip().upper())
    if not cap or cap.ticket_id != ticket.id:
        raise HTTPException(400, detail='invalid_confirm_code')

    amount = _calc_fee(session, ticket)
    pay = Payment(
        id=new_id(),
        ticket_id=ticket.id,
        amount=amount,
        method=method.upper(),
        paid_at_utc=int(time.time()),
    )
    ticket.checkout_at_utc = pay.paid_at_utc
    ticket.status = TicketStatus.RELEASED
    session.add(pay)
    session.add(ticket)
    session.commit()

    return {
        'ticket_id': ticket.id,
        'amount': amount,
        'method': pay.method,
        'paid_at_utc': pay.paid_at_utc,
        'parking_slot': ticket.parking_slot,
    }

# =========================
# REPORT HARIAN (Detail + Ringkasan)
# =========================
@router.get('/reports/daily')
def report_daily(
    date: str,  # "YYYY-MM-DD"
    session: Session = Depends(get_session),
):
    start_utc, end_utc = local_day_range_utc(date, TIMEZONE)

    # Join Payment + Ticket untuk ambil plat & tipe
    rows = session.exec(
        select(Payment, Ticket)
        .join(Ticket, Ticket.id == Payment.ticket_id)
        .where(Payment.paid_at_utc >= start_utc, Payment.paid_at_utc < end_utc)
        .order_by(Payment.paid_at_utc.asc())
    ).all()

    payments = []
    total_sum = 0
    by_vehicle = {
        VehicleType.MOBIL: {"count": 0, "sum": 0},
        VehicleType.MOTOR: {"count": 0, "sum": 0},
    }
    plates_mobil = []
    plates_motor = []

    for pay, t in rows:
        item = {
            "ticket_id": t.id,
            "plate": t.plate,
            "vehicle_type": t.vehicle_type,
            "amount": pay.amount,
            "method": pay.method,
            "paid_at_utc": pay.paid_at_utc,
        }
        payments.append(item)
        total_sum += pay.amount
        by_vehicle[t.vehicle_type]["count"] += 1
        by_vehicle[t.vehicle_type]["sum"] += pay.amount
        if t.vehicle_type == VehicleType.MOBIL:
            plates_mobil.append(t.plate)
        else:
            plates_motor.append(t.plate)

    result = {
        "date": date,
        "summary": {
            "count": len(payments),
            "sum": total_sum,
            "by_vehicle": by_vehicle,
            "plates": {
                VehicleType.MOBIL: plates_mobil,
                VehicleType.MOTOR: plates_motor,
            },
        },
        "payments": payments,  # daftar detail untuk pembuatan PDF/Word
        "window_utc": {"start": start_utc, "end": end_utc},
    }
    return result

# =========================
# DELETE TICKET (opsional)
# =========================
@router.delete("/tickets/{ticket_id}")
def delete_ticket(
    ticket_id: str,
    hard: bool = False,
    session: Session = Depends(get_session),
    _=Depends(require_role("MANAGER"))
):
    t = session.get(Ticket, ticket_id)
    if not t:
        raise HTTPException(404, "not_found")
    if hard:
        vids = session.exec(select(Video).where(Video.ticket_id == t.id)).all()
        for v in vids:
            try:
                if v.path_mp4 and os.path.exists(v.path_mp4):
                    os.remove(v.path_mp4)
            except:
                pass
            session.delete(v)
        session.delete(t)
    else:
        t.status = TicketStatus.CANCELLED
        session.add(t)
    session.commit()
    return {"ok": True}
