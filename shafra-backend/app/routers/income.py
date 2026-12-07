from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Income, User
from ..schemas import IncomeIn, IncomeOut, IncomeUpdate
from ..security import require
from ..serializers import log_activity

router = APIRouter(prefix="/api/income", tags=["Income"])


@router.get("", response_model=list[IncomeOut])
def list_income(month: str | None = None, _: User = Depends(require("viewAccounts")), db: Session = Depends(get_db)):
    stmt = select(Income).order_by(Income.created_at, Income.id)
    if month:
        stmt = stmt.where(Income.month == month)
    return db.scalars(stmt).all()


@router.post("", response_model=IncomeOut, status_code=201)
def add_income(data: IncomeIn, user: User = Depends(require("viewAccounts")), db: Session = Depends(get_db)):
    entry = Income(name=data.name.strip(), cat=data.cat, amount=data.amount, month=data.month,
                   client=data.client.strip(), paid=data.paid)
    db.add(entry)
    log_activity(db, user, "دفعة جديدة", f"{entry.name} — {entry.amount:g} ر.س")
    db.commit()
    db.refresh(entry)
    return entry


@router.patch("/{entry_id}", response_model=IncomeOut)
def update_income(entry_id: int, data: IncomeUpdate, user: User = Depends(require("viewAccounts")), db: Session = Depends(get_db)):
    entry = db.get(Income, entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="الدفعة غير موجودة.")
    for field, value in data.model_dump(exclude_unset=True).items():
        if value is None:
            continue
        setattr(entry, field, value.strip() if isinstance(value, str) else value)
    log_activity(db, user, "تعديل دفعة", f"{entry.name} — {entry.amount:g} ر.س")
    db.commit()
    db.refresh(entry)
    return entry


@router.delete("/{entry_id}", status_code=204)
def delete_income(entry_id: int, user: User = Depends(require("viewAccounts")), db: Session = Depends(get_db)):
    entry = db.get(Income, entry_id)
    if not entry:
        raise HTTPException(status_code=404, detail="الدفعة غير موجودة.")
    log_activity(db, user, "حذف دفعة", f"{entry.name} — {entry.amount:g} ر.س")
    db.delete(entry)
    db.commit()
