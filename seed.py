"""
Seed script to populate sample data.
Run: python seed.py
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from datetime import date, timedelta
from main import Base, College, Student, Event, Registration, Attendance, Feedback, engine

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

def seed():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Colleges
        c1 = College(name="REVA University", location="Bengaluru")
        c2 = College(name="XYZ Institute", location="Chennai")
        db.add_all([c1, c2])
        db.flush()

        # Students
        students = []
        for i in range(1, 11):
            students.append(Student(name=f"Student {i}", email=f"student{i}@example.com", college_id=c1.college_id if i<=6 else c2.college_id))
        db.add_all(students)
        db.flush()

        # Events
        today = date.today()
        events = [
            Event(college_id=c1.college_id, name="AI Workshop", type="Workshop", date=today + timedelta(days=1), capacity=100),
            Event(college_id=c1.college_id, name="Tech Fest", type="Fest", date=today + timedelta(days=5), capacity=200),
            Event(college_id=c2.college_id, name="Cloud Seminar", type="Seminar", date=today + timedelta(days=3), capacity=150),
        ]
        db.add_all(events)
        db.flush()

        # Registrations
        regs = []
        # Register first 5 students to first event, first 3 to second, last 4 to third
        for i in range(1, 6):
            regs.append(Registration(student_id=i, event_id=events[0].event_id))
        for i in range(1, 4):
            regs.append(Registration(student_id=i, event_id=events[1].event_id))
        for i in range(7, 11):
            regs.append(Registration(student_id=i, event_id=events[2].event_id))
        db.add_all(regs)
        db.flush()

        # Attendance (mark some present)
        atts = [
            Attendance(student_id=1, event_id=events[0].event_id, status="present"),
            Attendance(student_id=2, event_id=events[0].event_id, status="present"),
            Attendance(student_id=3, event_id=events[0].event_id, status="absent"),
            Attendance(student_id=1, event_id=events[1].event_id, status="present"),
            Attendance(student_id=2, event_id=events[1].event_id, status="no_show"),
            Attendance(student_id=7, event_id=events[2].event_id, status="present"),
            Attendance(student_id=8, event_id=events[2].event_id, status="present"),
        ]
        db.add_all(atts)
        db.flush()

        # Feedback (only for those present)
        fbs = [
            Feedback(student_id=1, event_id=events[0].event_id, rating=5),
            Feedback(student_id=2, event_id=events[0].event_id, rating=4),
            Feedback(student_id=1, event_id=events[1].event_id, rating=5),
            Feedback(student_id=7, event_id=events[2].event_id, rating=4),
            Feedback(student_id=8, event_id=events[2].event_id, rating=5),
        ]
        db.add_all(fbs)
        db.commit()
        print("Seeding complete.")
    finally:
        db.close()

if __name__ == "__main__":
    seed()
