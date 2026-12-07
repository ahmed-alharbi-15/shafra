from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from ..database import get_db
from ..config import send_mail
from ..models import STAFF, Task, TaskComment, TaskItem, User
from ..schemas import CommentIn, CommentOut, ItemIn, ItemPatch, TaskCreate, TaskOut, TaskPatch
from ..security import can, require, require_staff
from ..serializers import log_activity, refresh_completion, task_out

router = APIRouter(prefix="/api/tasks", tags=["Tasks"])


def _load(task_id: int, db: Session) -> Task:
    task = db.scalar(select(Task).options(selectinload(Task.items)).where(Task.id == task_id))
    if not task:
        raise HTTPException(status_code=404, detail="المهمة غير موجودة.")
    return task


def _check_assignee(assignee_id: int | None, db: Session) -> None:
    if assignee_id is None:
        return
    u = db.get(User, assignee_id)
    if not u or u.role not in STAFF:
        raise HTTPException(status_code=400, detail="الموظف المحدد غير موجود.")


def _can_work(task: Task, user: User) -> None:
    # المسؤول عن المهمة أو الـ Owner
    if not (user.id in (task.assignee_id, task.assignee2_id) or can("assignTask", user)):
        raise HTTPException(status_code=403, detail="هذي المهمة مو لك.")


def _visible(task: Task, user: User) -> bool:
    return can("viewAllTasks", user) or task.assignee_id is None or user.id in (task.assignee_id, task.assignee2_id)


def _notify_assigned(db: Session, background: BackgroundTasks, task: Task, user_ids: list, by: User) -> None:
    """إيميل للمسؤول الجديد عن المهمة (لو الإيميل مضبوط في السيرفر)"""
    for uid in {i for i in user_ids if i}:
        u = db.get(User, uid)
        if u and u.id != by.id and u.email:
            background.add_task(
                send_mail, u.email, f"مهمة جديدة لك: {task.title}",
                f"أسندها لك {by.name}.\nالمشروع: {task.project}\nالموعد: {task.due or '—'}\n\nافتح بوابة الفريق لتفاصيل المهمة.",
            )


@router.get("", response_model=list[TaskOut])
def list_tasks(user: User = Depends(require_staff), db: Session = Depends(get_db)):
    """owner/admin/moderator: الكل — الموظف: مهامه + المفتوحة"""
    stmt = select(Task).options(selectinload(Task.items)).order_by(Task.created_at.desc(), Task.id.desc())
    if not can("viewAllTasks", user):
        stmt = stmt.where(or_(Task.assignee_id.is_(None), Task.assignee_id == user.id, Task.assignee2_id == user.id))
    return [task_out(t) for t in db.scalars(stmt).all()]


@router.post("", response_model=TaskOut, status_code=201)
def create_task(data: TaskCreate, background: BackgroundTasks, user: User = Depends(require("createTask")), db: Session = Depends(get_db)):
    _check_assignee(data.assignee, db)
    _check_assignee(data.assignee2, db)
    if data.assignee2 is not None and data.assignee2 == data.assignee:
        raise HTTPException(status_code=400, detail="المسؤول الثاني لازم يكون غير الأول.")
    task = Task(
        title=data.title.strip(),
        project=(data.project or "").strip() or "عام",
        due=data.due,
        priority=data.priority,
        assignee_id=data.assignee,
        assignee2_id=data.assignee2 if data.assignee is not None else None,
    )
    for it in data.items:
        text = (it if isinstance(it, str) else it.text).strip()
        if text:
            task.items.append(TaskItem(text=text[:300], done=False if isinstance(it, str) else it.done))
    refresh_completion(task)
    db.add(task)
    log_activity(db, user, "مهمة جديدة", task.title)
    db.commit()
    _notify_assigned(db, background, task, [task.assignee_id, task.assignee2_id], user)
    return task_out(_load(task.id, db))


@router.patch("/{task_id}", response_model=TaskOut)
def patch_task(task_id: int, data: TaskPatch, background: BackgroundTasks, user: User = Depends(require("assignTask")), db: Session = Depends(get_db)):
    task = _load(task_id, db)
    before = {task.assignee_id, task.assignee2_id}
    values = data.model_dump(exclude_unset=True)
    if "assignee" in values:
        _check_assignee(values["assignee"], db)
        task.assignee_id = values.pop("assignee")
    if "assignee2" in values:
        _check_assignee(values["assignee2"], db)
        task.assignee2_id = values.pop("assignee2")
    if task.assignee_id is None:
        task.assignee2_id = None
    elif task.assignee2_id == task.assignee_id:
        raise HTTPException(status_code=400, detail="المسؤول الثاني لازم يكون غير الأول.")
    for field, value in values.items():
        if value is not None:
            setattr(task, field, value)
    log_activity(db, user, "تعديل مهمة", task.title)
    db.commit()
    _notify_assigned(db, background, task, [i for i in (task.assignee_id, task.assignee2_id) if i not in before], user)
    return task_out(_load(task_id, db))


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, user: User = Depends(require("deleteTask")), db: Session = Depends(get_db)):
    task = _load(task_id, db)
    log_activity(db, user, "حذف مهمة", task.title)
    db.delete(task)
    db.commit()


@router.post("/{task_id}/complete", response_model=TaskOut)
def complete_task(task_id: int, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    """«أنجزت المهمة»: يعلّم كل الأعمال منجزة (المسؤول عنها أو Owner/مشرف). مهمة بدون أعمال تتسجّل منجزة بعمل واحد."""
    task = _load(task_id, db)
    _can_work(task, user)
    if not task.items:
        task.items.append(TaskItem(text="إنجاز المهمة", done=True))
    for it in task.items:
        it.done = True
    refresh_completion(task)
    log_activity(db, user, "إنجاز مهمة", task.title)
    db.commit()
    return task_out(_load(task_id, db))


@router.post("/{task_id}/items", response_model=TaskOut, status_code=201)
def add_item(task_id: int, data: ItemIn, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    task = _load(task_id, db)
    _can_work(task, user)
    task.items.append(TaskItem(text=data.text.strip()))
    refresh_completion(task)
    db.commit()
    return task_out(_load(task_id, db))


@router.patch("/{task_id}/items/{index}", response_model=TaskOut)
def patch_item(task_id: int, index: int, data: ItemPatch, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    """index = ترتيب العمل في القائمة (يبدأ من 0)"""
    task = _load(task_id, db)
    _can_work(task, user)
    if not 0 <= index < len(task.items):
        raise HTTPException(status_code=404, detail="العمل غير موجود.")
    item = task.items[index]
    if data.done is not None:
        item.done = data.done
    if data.text is not None:
        item.text = data.text.strip()
    refresh_completion(task)
    db.commit()
    return task_out(_load(task_id, db))


@router.delete("/{task_id}/items/{index}", response_model=TaskOut)
def delete_item(task_id: int, index: int, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    task = _load(task_id, db)
    _can_work(task, user)
    if not 0 <= index < len(task.items):
        raise HTTPException(status_code=404, detail="العمل غير موجود.")
    task.items.pop(index)
    refresh_completion(task)
    db.commit()
    return task_out(_load(task_id, db))


@router.get("/{task_id}/comments", response_model=list[CommentOut])
def list_comments(task_id: int, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    task = _load(task_id, db)
    if not _visible(task, user):
        raise HTTPException(status_code=403, detail="هذي المهمة مو لك.")
    return db.scalars(select(TaskComment).where(TaskComment.task_id == task_id).order_by(TaskComment.id)).all()


@router.post("/{task_id}/comments", response_model=CommentOut, status_code=201)
def add_comment(task_id: int, data: CommentIn, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    task = _load(task_id, db)
    if not _visible(task, user):
        raise HTTPException(status_code=403, detail="هذي المهمة مو لك.")
    c = TaskComment(task_id=task_id, user_id=user.id, user_name=user.name, text=data.text.strip())
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@router.delete("/{task_id}/comments/{comment_id}", status_code=204)
def delete_comment(task_id: int, comment_id: int, user: User = Depends(require_staff), db: Session = Depends(get_db)):
    c = db.get(TaskComment, comment_id)
    if not c or c.task_id != task_id:
        raise HTTPException(status_code=404, detail="التعليق غير موجود.")
    if c.user_id != user.id and not can("assignTask", user):
        raise HTTPException(status_code=403, detail="تحذف تعليقك بس.")
    db.delete(c)
    db.commit()
