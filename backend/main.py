from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import Column, Integer, String, Text, DateTime, func
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy import create_engine
import os
import requests


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://support_user:support_password@db:5432/support_db",
)

ML_SERVICE_URL = os.getenv("ML_SERVICE_URL", "http://ml:8001")

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    email_from = Column(String(255), nullable=False)
    subject = Column(String(512), nullable=False)
    body = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default="new")
    ai_suggested_reply = Column(Text, nullable=True)
    operator_reply = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


from pydantic import BaseModel
from typing import Optional, List


class TicketCreate(BaseModel):
    email_from: str
    subject: str
    body: str


class TicketRead(BaseModel):
    id: int
    email_from: str
    subject: str
    body: str
    status: str
    ai_suggested_reply: Optional[str]
    operator_reply: Optional[str]

    class Config:
        orm_mode = True


app = FastAPI(title="Enigma Support API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/api/health")
def health_check() -> dict:
    return {"status": "ok"}


@app.get("/api/tickets", response_model=List[TicketRead])
def list_tickets(db: Session = Depends(get_db)):
    tickets = db.query(Ticket).order_by(Ticket.created_at.desc()).all()
    return tickets


@app.post("/api/tickets", response_model=TicketRead, status_code=201)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)):
    ticket = Ticket(
        email_from=payload.email_from,
        subject=payload.subject,
        body=payload.body,
        status="new",
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


@app.post("/api/tickets/{ticket_id}/suggest-reply", response_model=TicketRead)
def suggest_reply(ticket_id: int, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    # Запрос к отдельному ML-сервису, который генерирует текст ответа.
    try:
        response = requests.post(
            f"{ML_SERVICE_URL}/suggest-reply",
            json={
                "email_from": ticket.email_from,
                "subject": ticket.subject,
                "body": ticket.body,
            },
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        suggested = data.get("suggested_reply")
    except Exception:
        # fallback, если ML-сервис недоступен
        suggested = "Спасибо за обращение! Мы получили ваше сообщение и скоро ответим."

    ticket.ai_suggested_reply = suggested
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket


@app.post("/api/tickets/{ticket_id}/reply", response_model=TicketRead)
def save_operator_reply(ticket_id: int, reply: str, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    ticket.operator_reply = reply
    ticket.status = "answered"
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket

