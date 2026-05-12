"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

import os
import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

DB_PATH = current_dir / "activities.db"

activities_seed = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}


def get_db_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE NOT NULL,
            description TEXT NOT NULL,
            schedule TEXT NOT NULL,
            max_participants INTEGER NOT NULL
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS registrations (
            id INTEGER PRIMARY KEY,
            activity_id INTEGER NOT NULL,
            email TEXT NOT NULL,
            UNIQUE(activity_id, email),
            FOREIGN KEY(activity_id) REFERENCES activities(id) ON DELETE CASCADE
        )
        """
    )

    connection.commit()

    cursor.execute("SELECT COUNT(*) FROM activities")
    activity_count = cursor.fetchone()[0]

    if activity_count == 0:
        for name, details in activities_seed.items():
            cursor.execute(
                "INSERT INTO activities (name, description, schedule, max_participants) VALUES (?, ?, ?, ?)",
                (name, details["description"], details["schedule"], details["max_participants"]),
            )
            activity_id = cursor.lastrowid
            for email in details["participants"]:
                cursor.execute(
                    "INSERT INTO registrations (activity_id, email) VALUES (?, ?)",
                    (activity_id, email),
                )

        connection.commit()

    connection.close()


def get_activity_by_name(activity_name: str):
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM activities WHERE name = ?",
        (activity_name,),
    )
    activity_row = cursor.fetchone()
    if not activity_row:
        connection.close()
        return None

    cursor.execute(
        "SELECT email FROM registrations WHERE activity_id = ?",
        (activity_row["id"],),
    )
    participants = [row["email"] for row in cursor.fetchall()]
    connection.close()

    return {
        "name": activity_row["name"],
        "description": activity_row["description"],
        "schedule": activity_row["schedule"],
        "max_participants": activity_row["max_participants"],
        "participants": participants,
    }


def get_activities():
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM activities")
    rows = cursor.fetchall()

    activities = {}
    for row in rows:
        cursor.execute(
            "SELECT email FROM registrations WHERE activity_id = ?",
            (row["id"],),
        )
        participants = [participant_row["email"] for participant_row in cursor.fetchall()]

        activities[row["name"]] = {
            "description": row["description"],
            "schedule": row["schedule"],
            "max_participants": row["max_participants"],
            "participants": participants,
        }

    connection.close()
    return activities


@app.on_event("startup")
def startup_event():
    initialize_database()


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def read_activities():
    return get_activities()


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str):
    """Sign up a student for an activity"""
    activity = get_activity_by_name(activity_name)
    if not activity:
        raise HTTPException(status_code=404, detail="Activity not found")

    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute(
        "SELECT id FROM activities WHERE name = ?",
        (activity_name,),
    )
    activity_row = cursor.fetchone()
    if not activity_row:
        connection.close()
        raise HTTPException(status_code=404, detail="Activity not found")

    cursor.execute(
        "INSERT INTO registrations (activity_id, email) VALUES (?, ?)",
        (activity_row["id"], email),
    )
    connection.commit()
    connection.close()

    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(activity_name: str, email: str):
    """Unregister a student from an activity"""
    activity = get_activity_by_name(activity_name)
    if not activity:
        raise HTTPException(status_code=404, detail="Activity not found")

    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    connection = get_db_connection()
    cursor = connection.cursor()
    cursor.execute(
        "SELECT id FROM activities WHERE name = ?",
        (activity_name,),
    )
    activity_row = cursor.fetchone()
    if not activity_row:
        connection.close()
        raise HTTPException(status_code=404, detail="Activity not found")

    cursor.execute(
        "DELETE FROM registrations WHERE activity_id = ? AND email = ?",
        (activity_row["id"], email),
    )
    connection.commit()
    connection.close()

    return {"message": f"Unregistered {email} from {activity_name}"}
