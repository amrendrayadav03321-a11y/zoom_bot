import json
import os
import socket
import threading
from flask import Flask, render_template, request, jsonify, send_from_directory
import zoom_bot

app = Flask(__name__, static_folder="static", template_folder="templates")

MEETINGS_FILE = os.path.join(os.path.dirname(__file__), "meetings.json")
RECEIPTS_DIR = os.path.join(os.path.dirname(__file__), "attendance_receipts")

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def load_scheduled_meetings():
    if not os.path.exists(MEETINGS_FILE):
        return []
    try:
        with open(MEETINGS_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return []

def save_scheduled_meetings(meetings):
    with open(MEETINGS_FILE, "w") as f:
        json.dump(meetings, f, indent=4)

@app.route("/")
def index():
    return render_template("index.html", local_ip=get_local_ip(), port=5000)

@app.route("/api/status", methods=["GET"])
def get_status():
    return jsonify(zoom_bot.current_status)

@app.route("/api/join", methods=["POST"])
def join_meeting():
    if zoom_bot.current_status["is_active"]:
        return jsonify({"success": False, "message": "A bot session is already currently active!"}), 400
        
    data = request.json or {}
    meeting_id = str(data.get("id", "")).replace(" ", "").strip()
    passcode = str(data.get("passcode", "")).strip()
    display_name = str(data.get("name", "Satyaa Yadav")).strip()
    student_email = str(data.get("email", "")).strip()
    duration = int(data.get("duration", 120)) # Default 120 Mins (2 Hours)
    auto_feedback = bool(data.get("auto_feedback", True))
    headed = bool(data.get("headed", False))
    
    if not meeting_id:
        return jsonify({"success": False, "message": "Meeting ID is required!"}), 400
        
    def run_thread():
        static_dir = os.path.join(os.path.dirname(__file__), "static")
        zoom_bot.join_zoom_meeting(
            meeting_id=meeting_id,
            passcode=passcode,
            display_name=display_name,
            student_email=student_email,
            duration_mins=duration,
            auto_feedback=auto_feedback,
            headless=not headed,
            static_dir=static_dir
        )

    t = threading.Thread(target=run_thread, daemon=True)
    t.start()
    
    return jsonify({"success": True, "message": "2-Hour Stealth Attendance Bot initiated! Made by Satyaa Yadav"})

@app.route("/api/leave", methods=["POST"])
def leave_meeting():
    if not zoom_bot.current_status["is_active"]:
        return jsonify({"success": False, "message": "No active session to leave."}), 400
        
    zoom_bot.stop_flag = True
    return jsonify({"success": True, "message": "Leave request sent to bot."})

@app.route("/api/attendance", methods=["GET"])
def get_attendance_logs():
    if not os.path.exists(RECEIPTS_DIR):
        return jsonify([])
        
    logs = []
    for fname in sorted(os.listdir(RECEIPTS_DIR), reverse=True):
        if fname.endswith(".json"):
            try:
                with open(os.path.join(RECEIPTS_DIR, fname), "r") as f:
                    logs.append(json.load(f))
            except Exception:
                pass
    return jsonify(logs)

@app.route("/api/scheduled", methods=["GET", "POST"])
def manage_scheduled():
    if request.method == "GET":
        return jsonify(load_scheduled_meetings())
    else:
        data = request.json or []
        save_scheduled_meetings(data)
        return jsonify({"success": True, "message": "Scheduled meetings saved."})

if __name__ == "__main__":
    host_ip = get_local_ip()
    print("=" * 65)
    print("🎓 2-HOUR STEALTH STUDENT ATTENDANCE & FEEDBACK DASHBOARD")
    print("⚡ ENGINEERED & MADE BY SATYAA YADAV")
    print(f"📱 Access on iPhone/Android/Laptop: http://{host_ip}:5000")
    print("=" * 65)
    app.run(host="0.0.0.0", port=5000, debug=False)
