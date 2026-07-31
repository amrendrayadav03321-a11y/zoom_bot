import json
import os
import sys
import time
import subprocess
from datetime import datetime, timedelta

MEETINGS_FILE = os.path.join(os.path.dirname(__file__), "meetings.json")

def log(msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] [Scheduler] {msg}", flush=True)

def load_meetings():
    if not os.path.exists(MEETINGS_FILE):
        log(f"No {MEETINGS_FILE} found. Creating template...")
        sample_data = [
            {
                "id": "1234567890",
                "passcode": "pass123",
                "name": "Satyaa Yadav",
                "start_time": "2026-07-28 10:30",
                "duration_mins": 30
            }
        ]
        with open(MEETINGS_FILE, "w") as f:
            json.dump(sample_data, f, indent=4)
        log(f"Created template at {MEETINGS_FILE}. Please edit it with your upcoming meeting details.")
        return []
    
    try:
        with open(MEETINGS_FILE, "r") as f:
            return json.load(f)
    except Exception as e:
        log(f"Error reading {MEETINGS_FILE}: {e}")
        return []

def main():
    log("Zoom Auto-Attendance Scheduler started.")
    log(f"Monitoring '{MEETINGS_FILE}'...")

    processed_meetings = set()

    while True:
        meetings = load_meetings()
        now = datetime.now()

        for idx, m in enumerate(meetings):
            meeting_key = f"{m.get('id')}_{m.get('start_time')}"
            if meeting_key in processed_meetings:
                continue

            try:
                start_dt = datetime.strptime(m["start_time"], "%Y-%m-%d %H:%M")
            except ValueError:
                log(f"Invalid date format for meeting ID {m.get('id')}. Use 'YYYY-MM-DD HH:MM'")
                continue

            # Check if it's time to join (within 2 minutes of start time or up to 5 mins past)
            time_diff = (start_dt - now).total_seconds()

            if -300 <= time_diff <= 120:
                log(f"🚀 Launching bot for meeting ID: {m['id']} (Name: {m.get('name')})")
                cmd = [
                    sys.executable,
                    os.path.join(os.path.dirname(__file__), "zoom_bot.py"),
                    "--id", str(m["id"]),
                    "--passcode", str(m.get("passcode", "")),
                    "--name", str(m.get("name", "Attendee")),
                    "--duration", str(m.get("duration_mins", 30))
                ]
                
                # Launch asynchronously
                subprocess.Popen(cmd)
                processed_meetings.add(meeting_key)
            elif time_diff > 120:
                # Meeting is in the future
                pass
            else:
                # Meeting expired
                processed_meetings.add(meeting_key)

        time.sleep(15)

if __name__ == "__main__":
    main()
