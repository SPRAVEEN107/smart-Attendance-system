#!/usr/bin/env python3
import os
import argparse
import numpy as np
import face_recognition
from pymongo import MongoClient

def largest_face_index(face_locations):
    areas = [(b - t) * (r - left) for (t, r, b, left) in face_locations]
    return int(np.argmax(areas))

def safe_name_from_filename(filename, use_roll=True):
    base = os.path.splitext(filename)[0]
    parts = base.split('_')
    roll = None
    name = base
    if len(parts) >= 2 and parts[0].isdigit():
        roll = parts[0]
        name = '_'.join(parts[1:])
    return roll, name

def process_folder(images_dir, model='hog', use_roll=False, mongo_uri="mongodb://localhost:27017/"):
    # MongoDB connection
    client = MongoClient(mongo_uri)
    db = client["attendance_db"]
    students_col = db["students"]

    persons = {}

    files = sorted(os.listdir(images_dir))
    for fname in files:
        ext = os.path.splitext(fname)[1].lower()
        if ext not in ('.jpg', '.jpeg', '.png'):
            continue
        path = os.path.join(images_dir, fname)
        print(f"Processing {fname} ...", end=' ')
        try:
            img = face_recognition.load_image_file(path)
        except Exception as e:
            print(f"❌ could not load image ({e})")
            continue

        face_locations = face_recognition.face_locations(img, model=model)
        if not face_locations:
            print("➜ no faces found, skipping")
            continue

        idx = largest_face_index(face_locations)
        location = [face_locations[idx]]
        encodings = face_recognition.face_encodings(img, known_face_locations=location)
        if not encodings:
            print("➜ encoding failed, skipping")
            continue

        enc = encodings[0]
        roll, name = safe_name_from_filename(fname, use_roll=use_roll)
        key = name.strip().lower()

        if key not in persons:
            persons[key] = {'name': name, 'rollNo': roll, 'encodings': [], 'files': []}
        persons[key]['encodings'].append(enc.tolist())
        persons[key]['files'].append(fname)

        print(f"➜ face found (len={len(enc)})")

    # Insert/Update into MongoDB
    for p in persons.values():
        arr = np.array(p['encodings'])
        mean_enc = arr.mean(axis=0) if arr.shape[0] > 1 else arr[0]

        student_doc = {
            "name": p['name'],
            "rollNo": p['rollNo'],
            "email": (p['name'].lower().replace(' ','') + "@example.com"),
            "face_encoding": [float(x) for x in mean_enc.tolist()],
            "image_files": p['files']
        }

        # Upsert (update if rollNo exists, else insert new)
        query = {"rollNo": p['rollNo']} if p['rollNo'] else {"name": p['name']}
        students_col.update_one(query, {"$set": student_doc}, upsert=True)

        print(f"✔ Inserted/Updated student: {p['name']}")

    print(f"\n✅ Done! Inserted {len(persons)} students into MongoDB 'attendance_db.students'.")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--images', required=True, help='images folder path')
    parser.add_argument('--model', choices=['hog','cnn'], default='hog', help='face detection model')
    parser.add_argument('--use-filename-roll', dest='use_roll', action='store_true',
                        help='parse leading token in filename as rollNo (e.g. 001_Name.jpg)')
    parser.add_argument('--mongo-uri', default="mongodb://localhost:27017/", help="MongoDB URI")
    args = parser.parse_args()

    process_folder(args.images, model=args.model, use_roll=args.use_roll, mongo_uri=args.mongo_uri)
