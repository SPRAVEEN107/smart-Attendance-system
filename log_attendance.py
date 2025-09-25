# log_attendance.py
import pandas as pd
from datetime import datetime
import os

excel_file = "attendance.xlsx"

def log_attendance(roll_no, name):
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%H:%M:%S")

    if os.path.exists(excel_file):
        df = pd.read_excel(excel_file)
    else:
        df = pd.DataFrame(columns=["employee_id", "name", "date", "time_in", "status"])

    # Avoid duplicates for the same person on the same day
    if not ((df['employee_id'] == roll_no) & (df['date'] == date_str)).any():
        new_row = {
            "employee_id": roll_no,
            "name": name,
            "date": date_str,
            "time_in": time_str,
            "status": "Present"
        }
        df = df.append(new_row, ignore_index=True)
        df.to_excel(excel_file, index=False)
        print(f"✅ Attendance logged for {name} at {time_str}")
    else:
        print(f"⚠️ Attendance already logged for {name} today.")
