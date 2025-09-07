# Campus Event Management – Prototype (FastAPI + SQLite)

This README is written personally by me, Sudhiksha Krishnan, explaining my thought process, approach, and implementation of the project.

How I Understood the Problem:

I wanted to implement a small event management system where colleges can create events, students can register, mark attendance, give feedback, and then generate reports to see which events were popular or which students were most active. The main goal for me was to track registrations, attendance, and feedback easily and see the insights in reports. I found it interesting to see how all these workflows connect, like student registration flowing into attendance and feedback, and then into reporting.

Design Summary:

I started with defining the main entities: College, Student, Event, Registration, Attendance, Feedback. Each entity has relationships—students belong to a college, events belong to a college, students register for events, and attendance & feedback are linked to registrations.

I chose FastAPI because it’s fast, modern, and makes it easy to generate Swagger docs for testing. SQLite is simple, lightweight, and perfect for this prototype demo.

I also added unique constraints like no duplicate registrations, no duplicate feedback, and ensured feedback is only allowed if attendance is marked present. I found this part a bit challenging but interesting because it made the system realistic.

How to Run:

pip install -r requirements.txt
python -m venv venv
venv\Scripts\activate 
python seed.py          
uvicorn main:app --reload

then I opened the API docs to try out the endpoints:
Server start: http://127.0.0.1:8000

Swagger UI (API playground): http://127.0.0.1:8000/docs 

My Workflow:

First I created my doc Approach and My design doc with the help of GPT structure and used Miro for visualising my Er daigram,this helped me with the start of my workflow to then move forward with the tech stack, so then I started by creating colleges, students, and events. However, I also had the option to use seed.py to quickly populate some sample data. After that, I registered students to the events using POST /register, marked their attendance with POST /attendance, and submitted feedback for the students who were present using POST /feedback.
Once all the data was in, I generated the different reports using the GET endpoints—checking event popularity, attendance percentages, average feedback scores, the top 3 most active students, and individual student participation. I found it helpful to customize JSON payloads in Swagger so I could test everything quickly and take clear screenshots for the report document.

Notes & Edge Cases:

1)Duplicate registrations are not allowed, and I enforced that students and events belong to the same college.

2)Feedback is only allowed if the student’s attendance is present.

3)Event capacity is enforced if provided.

4)Popularity report supports filters: college_id and event_type.

5)I found handling capacity, duplicate entries, and attendance checks the most challenging part, but it made the system realistic.

Future Enhancements:

1)Add authentication for admin vs student roles

2)Switch to Postgres for better scalability

3)Dockerize the app for easy deployment

4)Add QR code check-in for attendance

5)Use caching for heavy reports when scaling to more colleges
