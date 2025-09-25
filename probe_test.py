# probe_test.py (simple)
import sys
import numpy as np
import face_recognition
from pymongo import MongoClient

THRESHOLD = 0.55  # adjust to your needs (0.6 is common; lower = stricter)

# --- Connect to MongoDB and load students ---
client = MongoClient("mongodb://localhost:27017/")
db = client["attendance_db"]
students = list(db["students"].find({}))

# load probe image (captured image to check)
probe_path = sys.argv[1] if len(sys.argv) > 1 else 'probe.jpg'
probe_image = face_recognition.load_image_file(probe_path)
probe_encs = face_recognition.face_encodings(probe_image)

if not probe_encs:
    print("No face found in probe image.")
    raise SystemExit(1)

probe_enc = probe_encs[0]  # take first (largest face usually)
best = None
best_d = 1.0

for s in students:
    # if your JSON uses 'face_encoding' (single vector)
    known = np.array(s.get('face_encoding') or s.get('face_encodings')[0])
    d = face_recognition.face_distance([known], probe_enc)[0]
    if d < best_d:
        best_d = d
        best = s

if best and best_d <= THRESHOLD:
    print(f"MATCH: {best.get('name')} (roll: {best.get('rollNo')})  distance={best_d:.4f}")
else:
    print(f"No confident match. Best candidate: {best.get('name') if best else 'None'} distance={best_d:.4f}")
