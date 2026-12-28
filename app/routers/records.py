"""数据管理路由：问诊记录、农资价格的增删改查（CRUD）。"""

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from database import get_session, SessionLocal
from models import AgriPrice, Consult
from schemas import ConsultUpdate, PriceIn

records = APIRouter()


# ============ 问诊记录 ============

@records.get("/api/consults")
def list_consults(limit: int = 50, session: Session = Depends(get_session)):
    rows = session.exec(select(Consult).order_by(Consult.consult_id.desc()).limit(limit)).all()
    return [
        {
            "consult_id": r.consult_id,
            "crop": r.crop,
            "question": r.question,
            "reply": r.reply,
            "status": r.status,
            "image_url": r.image_url,
            "created_at": str(r.created_at) if r.created_at else None,
        }
        for r in rows
    ]


@records.get("/api/consults/{consult_id}")
def get_consult(consult_id: int, session: Session = Depends(get_session)):
    row = session.get(Consult, consult_id)
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    return row


@records.put("/api/consults/{consult_id}")
def update_consult(consult_id: int, data: ConsultUpdate, session: Session = Depends(get_session)):
    row = session.get(Consult, consult_id)
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(row, field, value)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


@records.delete("/api/consults/{consult_id}")
def delete_consult(consult_id: int, session: Session = Depends(get_session)):
    row = session.get(Consult, consult_id)
    if not row:
        raise HTTPException(status_code=404, detail="记录不存在")
    session.delete(row)
    session.commit()
    return {"message": "successful", "consult_id": consult_id}


# ============ 农资价格 ============

@records.get("/api/prices")
def list_prices(keyword: str | None = None, session: Session = Depends(get_session)):
    query = select(AgriPrice)
    rows = session.exec(query).all()
    if keyword:
        rows = [p for p in rows if keyword in (p.name or "") or keyword in (p.spec or "")]
    return [
        {
            "price_id": p.price_id,
            "category": p.category,
            "name": p.name,
            "spec": p.spec,
            "price": p.price,
            "unit": p.unit,
            "region": p.region,
        }
        for p in rows
    ]


@records.post("/api/prices")
def create_price(data: PriceIn, session: Session = Depends(get_session)):
    row = AgriPrice(**data.model_dump())
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


@records.put("/api/prices/{price_id}")
def update_price(price_id: int, data: PriceIn, session: Session = Depends(get_session)):
    row = session.get(AgriPrice, price_id)
    if not row:
        raise HTTPException(status_code=404, detail="价格记录不存在")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(row, field, value)
    session.add(row)
    session.commit()
    session.refresh(row)
    return row


@records.delete("/api/prices/{price_id}")
def delete_price(price_id: int, session: Session = Depends(get_session)):
    row = session.get(AgriPrice, price_id)
    if not row:
        raise HTTPException(status_code=404, detail="价格记录不存在")
    session.delete(row)
    session.commit()
    return {"message": "successful", "price_id": price_id}
