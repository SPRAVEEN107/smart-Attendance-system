import cv2
import face_recognition
import numpy as np
from pymongo import MongoClient
from datetime import datetime
import pandas as pd
import os

# --- Parameters ---
RECOGNITION_THRESHOLD = 0.55
EXCEL_FILE = "attendance.xlsx"

# --- MongoDB connection ---
client = MongoClient("mongodb://localhost:27017/")
db = client["attendance_db"]
students_collection = db["students"]

# Load all student encodings
students = list(students_collection.find(
    {"face_encoding": {"$ne": None}},
    {"name": 1, "rollNo": 1, "face_encoding": 1}
))

if not students:
    print("⚠️ No students with face encodings found in the database.")
    exit()

known_encodings = [np.array(s["face_encoding"]) for s in students]
known_names = [s["name"] for s in students]
# ✅ Use rollNo (make sure DB field is rollNo, not roll)
known_rolls = [s.get("rollNo", "-") for s in students]

print(f"✅ Loaded {len(known_encodings)} students from DB")

# --- Load or create attendance Excel ---
if os.path.exists(EXCEL_FILE):
    attendance_df = pd.read_excel(EXCEL_FILE)
else:
    attendance_df = pd.DataFrame(columns=["employee_id", "name", "date", "time_in", "status"])

# Keep a set of IDs already marked today
today_date = datetime.now().strftime("%Y-%m-%d")
marked_today = set(attendance_df[attendance_df['date'] == today_date]['employee_id'])

# --- Start webcam ---
video_capture = cv2.VideoCapture(0)
if not video_capture.isOpened():
    print("❌ Cannot open camera")
    exit()

print("🎥 Camera started. Press 'q' to stop.")

while True:
    ret, frame = video_capture.read()
    if not ret:
        print("❌ Failed to grab frame")
        break

    small_frame = cv2.resize(frame, (0, 0), fx=0.5, fy=0.5)
    rgb_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

    # Detect faces & encodings
    face_locations = face_recognition.face_locations(rgb_frame)
    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

    # --- Count faces in this frame ---
    face_count = len(face_locations)
    cv2.putText(frame, f"Faces Detected: {face_count}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2)

    # Track newly marked students in this frame
    newly_marked = []

    for face_encoding, face_location in zip(face_encodings, face_locations):
        face_distances = face_recognition.face_distance(known_encodings, face_encoding)
        best_match_index = np.argmin(face_distances)

        name = "Unknown"
        rollNo = "-"

        if face_distances[best_match_index] < RECOGNITION_THRESHOLD:
            name = known_names[best_match_index]
            rollNo = known_rolls[best_match_index]

            if rollNo not in marked_today:  # Mark attendance once per day
                time_str = datetime.now().strftime("%H:%M:%S")
                new_row = {
                    "employee_id": rollNo,
                    "name": name,
                    "date": today_date,
                    "time_in": time_str,
                    "status": "Present"
                }
                attendance_df = pd.concat([attendance_df, pd.DataFrame([new_row])], ignore_index=True)
                marked_today.add(rollNo)
                newly_marked.append((rollNo, name, time_str))

        # Draw bounding box
        top, right, bottom, left = [coord * 2 for coord in face_location]
        cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
        cv2.rectangle(frame, (left, bottom - 35), (right, bottom), (0, 0, 255), cv2.FILLED)
        cv2.putText(frame, f"{name} ({rollNo})", (left + 6, bottom - 6),
                    cv2.FONT_HERSHEY_DUPLEX, 1.0, (255, 255, 255), 1)

    # ✅ Print a summary after processing this frame
    if newly_marked:
        print(f"\n📋 {len(newly_marked)} students marked present in this frame (Total faces: {face_count}):")
        for rollNo, name, time_in in newly_marked:
            print(f"   ➜ {rollNo} - {name} at {time_in}")

    cv2.imshow("Attendance Camera", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# --- Save Excel ---
attendance_df.to_excel(EXCEL_FILE, index=False)
print(f"\n📊 Attendance saved to {EXCEL_FILE}")

# Cleanup
video_capture.release()
cv2.destroyAllWindows()
