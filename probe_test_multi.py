# probe_test_multi.py (summary)
import sys
import json
import numpy as np
import face_recognition

THRESHOLD = 0.55
students = json.load(open('students.json','r'))

probe_image = face_recognition.load_image_file(sys.argv[1])
probe_encs = face_recognition.face_encodings(probe_image)
if not probe_encs:
    exit("No face found")

probe_enc = probe_encs[0]
best = None
best_d = 1.0

for s in students:
    enc_list = s.get('face_encodings') or ([s.get('face_encoding')] if s.get('face_encoding') else [])
    for enc in enc_list:
        d = face_recognition.face_distance([np.array(enc)], probe_enc)[0]
        if d < best_d:
            best_d = d
            best = s

if best and best_d <= THRESHOLD:
    print(f"MATCH: {best['name']} roll:{best.get('rollNo')} distance={best_d:.4f}")
else:
    print("No confident match. Best candidate:", best['name'] if best else None, "distance=", best_d)
