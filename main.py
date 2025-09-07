from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Date, UniqueConstraint, func, select
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from sqlalchemy.exc import IntegrityError

# ---------- DB Setup ----------
DATABASE_URL = "sqlite:///./campus_events.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

# ---------- Models ----------
class College(Base):
    __tablename__ = "colleges"
    college_id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True)
    location = Column(String, nullable=True)

    events = relationship("Event", back_populates="college")
    students = relationship("Student", back_populates="college")

class Student(Base):
    __tablename__ = "students"
    student_id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True)
    college_id = Column(Integer, ForeignKey("colleges.college_id"), nullable=False)

    college = relationship("College", back_populates="students")
    registrations = relationship("Registration", back_populates="student")

class Event(Base):
    __tablename__ = "events"
    event_id = Column(Integer, primary_key=True, index=True)
    college_id = Column(Integer, ForeignKey("colleges.college_id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    type = Column(String, nullable=False)  # Workshop/Fest/Seminar
    date = Column(Date, nullable=False)
    capacity = Column(Integer, nullable=True)

    college = relationship("College", back_populates="events")
    registrations = relationship("Registration", back_populates="event")

class Registration(Base):
    __tablename__ = "registrations"
    registration_id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.student_id"), nullable=False, index=True)
    event_id = Column(Integer, ForeignKey("events.event_id"), nullable=False, index=True)

    student = relationship("Student", back_populates="registrations")
    event = relationship("Event", back_populates="registrations")

    __table_args__ = (UniqueConstraint("student_id", "event_id", name="uq_student_event"),)

class Attendance(Base):
    __tablename__ = "attendance"
    attendance_id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.student_id"), nullable=False, index=True)
    event_id = Column(Integer, ForeignKey("events.event_id"), nullable=False, index=True)
    status = Column(String, nullable=False)  # present/absent/no_show

    __table_args__ = (UniqueConstraint("student_id", "event_id", name="uq_attendance_student_event"),)

class Feedback(Base):
    __tablename__ = "feedback"
    feedback_id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.student_id"), nullable=False, index=True)
    event_id = Column(Integer, ForeignKey("events.event_id"), nullable=False, index=True)
    rating = Column(Integer, nullable=False)  # 1-5

    __table_args__ = (UniqueConstraint("student_id", "event_id", name="uq_feedback_student_event"),)

Base.metadata.create_all(bind=engine)

# ---------- Schemas ----------
class CollegeIn(BaseModel):
    name: str
    location: Optional[str] = None

class StudentIn(BaseModel):
    name: str
    email: str
    college_id: int

class EventIn(BaseModel):
    college_id: int
    name: str
    type: str = Field(pattern="^(Workshop|Fest|Seminar)$")
    date: str  # YYYY-MM-DD
    capacity: Optional[int] = None

class RegisterIn(BaseModel):
    student_id: int
    event_id: int

class AttendanceIn(BaseModel):
    student_id: int
    event_id: int
    status: str = Field(pattern="^(present|absent|no_show)$")

class FeedbackIn(BaseModel):
    student_id: int
    event_id: int
    rating: int = Field(ge=1, le=5)

# ---------- App ----------

app = FastAPI(title="Campus Event Management – Prototype", version="1.0.0")
@app.get("/")
def home():
    return {"message": "Welcome to the Event Management API!"}
# ---------- Helpers ----------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def parse_date(d: str):
    from datetime import date
    try:
        parts = [int(x) for x in d.split("-")]
        return date(parts[0], parts[1], parts[2])
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")

# ---------- CRUD Endpoints ----------
@app.post("/colleges")
def create_college(payload: CollegeIn):
    db = next(get_db())
    college = College(name=payload.name, location=payload.location)
    db.add(college)
    try:
        db.commit()
        db.refresh(college)
        return {"college_id": college.college_id, "name": college.name, "location": college.location}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="College with this name already exists.")

@app.post("/students")
def create_student(payload: StudentIn):
    db = next(get_db())
    # check college
    if not db.get(College, payload.college_id):
        raise HTTPException(status_code=404, detail="College not found.")
    student = Student(name=payload.name, email=payload.email, college_id=payload.college_id)
    db.add(student)
    try:
        db.commit()
        db.refresh(student)
        return {"student_id": student.student_id, "name": student.name, "email": student.email, "college_id": student.college_id}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email already exists.")

@app.post("/events")
def create_event(payload: EventIn):
    db = next(get_db())
    if not db.get(College, payload.college_id):
        raise HTTPException(status_code=404, detail="College not found.")
    ev = Event(
        college_id=payload.college_id,
        name=payload.name,
        type=payload.type,
        date=parse_date(payload.date),
        capacity=payload.capacity
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return {"event_id": ev.event_id}

@app.post("/register")
def register_student(payload: RegisterIn):
    db = next(get_db())
    # existence checks
    student = db.get(Student, payload.student_id)
    event = db.get(Event, payload.event_id)
    if not student or not event:
        raise HTTPException(status_code=404, detail="Student or Event not found.")
    # enforce same college
    if student.college_id != event.college_id:
        raise HTTPException(status_code=400, detail="Student and Event belong to different colleges.")
    # capacity check
    if event.capacity is not None:
        count = db.query(Registration).filter_by(event_id=event.event_id).count()
        if count >= event.capacity:
            raise HTTPException(status_code=400, detail="Event capacity reached.")
    reg = Registration(student_id=payload.student_id, event_id=payload.event_id)
    db.add(reg)
    try:
        db.commit()
        db.refresh(reg)
        return {"registration_id": reg.registration_id}
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Duplicate registration.")

@app.post("/attendance")
def mark_attendance(payload: AttendanceIn):
    db = next(get_db())
    # only registered students can have attendance
    reg_exists = db.query(Registration).filter_by(student_id=payload.student_id, event_id=payload.event_id).first()
    if not reg_exists:
        raise HTTPException(status_code=400, detail="Student not registered for this event.")
    att = Attendance(student_id=payload.student_id, event_id=payload.event_id, status=payload.status)
    db.add(att)
    try:
        db.commit()
        db.refresh(att)
        return {"attendance_id": att.attendance_id}
    except IntegrityError:
        db.rollback()
        # update if already exists
        existing = db.query(Attendance).filter_by(student_id=payload.student_id, event_id=payload.event_id).first()
        if existing:
            existing.status = payload.status
            db.commit()
            return {"attendance_id": existing.attendance_id, "updated": True}
        raise

@app.post("/feedback")
def submit_feedback(payload: FeedbackIn):
    db = next(get_db())
    # Only if attendance exists and is 'present'
    att = db.query(Attendance).filter_by(student_id=payload.student_id, event_id=payload.event_id).first()
    if not att or att.status != "present":
        raise HTTPException(status_code=400, detail="Feedback allowed only after present attendance.")
    fb = Feedback(student_id=payload.student_id, event_id=payload.event_id, rating=payload.rating)
    db.add(fb)
    try:
        db.commit()
        db.refresh(fb)
        return {"feedback_id": fb.feedback_id}
    except IntegrityError:
        db.rollback()
        # update if already exists
        existing = db.query(Feedback).filter_by(student_id=payload.student_id, event_id=payload.event_id).first()
        if existing:
            existing.rating = payload.rating
            db.commit()
            return {"feedback_id": existing.feedback_id, "updated": True}
        raise

# ---------- Reports ----------
@app.get("/reports/popularity")
def report_popularity(college_id: Optional[int] = None, event_type: Optional[str] = Query(None, pattern="^(Workshop|Fest|Seminar)$")):
    db = next(get_db())
    q = db.query(Event.event_id, Event.name, Event.type, Event.college_id, func.count(Registration.registration_id).label("registrations"))\
         .outerjoin(Registration, Event.event_id == Registration.event_id)\
         .group_by(Event.event_id)
    if college_id:
        q = q.filter(Event.college_id == college_id)
    if event_type:
        q = q.filter(Event.type == event_type)
    rows = q.order_by(func.count(Registration.registration_id).desc()).all()
    return [{"event_id": r.event_id, "name": r.name, "type": r.type, "college_id": r.college_id, "registrations": r.registrations} for r in rows]

@app.get("/reports/attendance")
def report_attendance(event_id: int):
    db = next(get_db())
    total_regs = db.query(Registration).filter_by(event_id=event_id).count()
    present = db.query(Attendance).filter_by(event_id=event_id, status="present").count()
    pct = (present / total_regs * 100.0) if total_regs > 0 else 0.0
    return {"event_id": event_id, "registrations": total_regs, "present": present, "attendance_percent": round(pct, 2)}

@app.get("/reports/feedback")
def report_feedback(event_id: Optional[int] = None):
    db = next(get_db())
    if event_id:
        avg = db.query(func.avg(Feedback.rating)).filter_by(event_id=event_id).scalar()
        return {"event_id": event_id, "average_feedback": round(float(avg), 2) if avg is not None else None}
    else:
        q = db.query(Feedback.event_id, func.avg(Feedback.rating).label("avg")).group_by(Feedback.event_id).all()
        return [{"event_id": eid, "average_feedback": round(float(avg), 2)} for eid, avg in q]

@app.get("/reports/top-students")
def report_top_students(limit: int = 3, college_id: Optional[int] = None):
    db = next(get_db())
    # count present attendances per student
    q = db.query(Attendance.student_id, func.count(Attendance.attendance_id).label("attended"))\
          .filter(Attendance.status == "present")\
          .group_by(Attendance.student_id)
    if college_id:
        q = q.join(Student, Student.student_id == Attendance.student_id).filter(Student.college_id == college_id)
    rows = q.order_by(func.count(Attendance.attendance_id).desc()).limit(limit).all()
    # attach names
    result = []
    for sid, cnt in rows:
        st = db.get(Student, sid)
        result.append({"student_id": sid, "name": st.name if st else None, "attended_events": cnt})
    return result

@app.get("/reports/student-participation")
def student_participation(student_id: int):
    db = next(get_db())
    regs = db.query(Registration).filter_by(student_id=student_id).count()
    present = db.query(Attendance).filter_by(student_id=student_id, status="present").count()
    feedbacks = db.query(Feedback).filter_by(student_id=student_id).count()
    return {"student_id": student_id, "registrations": regs, "attended": present, "feedbacks": feedbacks}

# ---------- Health ----------
@app.get("/health")
def health():
    return {"status": "ok"}
