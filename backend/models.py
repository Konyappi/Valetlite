from typing import Optional
from sqlmodel import SQLModel, Field
import time
class TicketStatus:
    PARKED='PARKED'; RELEASED='RELEASED'; CANCELLED='CANCELLED'; PENDING_VIDEO='PENDING_VIDEO'
class VideoStatus:
    NONE='NONE'; UPLOADED='UPLOADED'; READY='READY'; FAILED='FAILED'
class VehicleType:
    MOBIL='MOBIL'; MOTOR='MOTOR'
class Ticket(SQLModel, table=True):
    id:str=Field(primary_key=True)
    plate:str
    vehicle_type:str
    checkin_at_utc:int
    checkout_at_utc:Optional[int]=None
    status:str=Field(default=TicketStatus.PARKED)
    video_status:str=Field(default=VideoStatus.NONE)
    parking_slot:Optional[str]=None
class Payment(SQLModel, table=True):
    id:str=Field(primary_key=True)
    ticket_id:str=Field(foreign_key='ticket.id')
    amount:int
    method:str
    paid_at_utc:int
class Rate(SQLModel, table=True):
    vehicle_type:str=Field(primary_key=True)
    first_hour:int
    next_hour:int
    rounding_min:int=30
    daily_cap:Optional[int]=None
class Video(SQLModel, table=True):
    id:str=Field(primary_key=True)
    ticket_id:str=Field(foreign_key='ticket.id')
    path_mp4:str
    path_thumb:Optional[str]=None
    duration_s:Optional[int]=None
    size_bytes:Optional[int]=None
    checksum:Optional[str]=None
    created_at_utc:int=Field(default_factory=lambda:int(time.time()))
class CaptureCode(SQLModel, table=True):
    code:str=Field(primary_key=True)
    ticket_id:str=Field(foreign_key='ticket.id')
    expires_at_utc:int
class User(SQLModel, table=True):
    id: str = Field(primary_key=True)
    username: str = Field(index=True, unique=True)
    full_name: Optional[str] = None
    role: str = Field(default="OPERATOR")
    password_hash: str
    created_at_utc: int 
