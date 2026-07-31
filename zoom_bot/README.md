# 🎓 Universal Zoom Student Attendance & Feedback Bot

> **Engineered & Designed with ❤️ by Satyaa Yadav**

A powerful, universal, stealth Zoom meeting attendance & class automation bot. Supports **2-hour classes**, **student email logging**, **auto-fill & submission of class feedback forms**, **host early disconnect detection**, and **live screen stream previews** accessible from **any iPhone, Android phone, MacBook, Windows PC, or Linux machine**.

---

## 🌟 Key Features

- 🕵️ **Stealth Anti-Detection Mode**: Hides Playwright automation flags (`navigator.webdriver = undefined`), uses realistic Chrome user-agent, keeps mic muted & camera off. To the meeting host and participants, it looks like a real student sitting passively in class!
- 📧 **Student Email & Name Auto-Fill**: Automatically fills Student Display Name, Email Address, and Passcode on Zoom Web Client.
- ⏱️ **2-Hour Class Support**: Default duration set to 120 minutes (2 Hours), with real-time countdown timer.
- 📝 **Automated Feedback Form Submission**: Detects Zoom feedback, survey, and rating popups at the end of class, auto-selects 5-star ratings, fills positive comments, and submits the form automatically.
- 🚨 **Host Early End Detection**: If the host ends the class early before 2 hours, the bot catches the early termination, submits any post-meeting feedback, and records the exact attendance duration.
- 📱 **Mobile Remote Control**: Web UI responsive on iPhone, Android, iPads, Mac, and Windows browsers over Wi-Fi or Cloud URL.
- 📜 **Verified Attendance Receipts**: Generates JSON receipts with student name, email, meeting ID, joined/left timestamps, and attendance percentage.
- ⚡ **Universal OS Auto-Detector (`start.py`)**: Automatically detects macOS (Intel & M1/M2/M3/M4), Windows 10/11, Linux, sets up virtualenv, installs missing packages & Playwright Chromium, and opens the dashboard.
- ☁️ **Cloud Deployment Ready**: Includes `Dockerfile` and `render.yaml` for free 24/7 hosting on Render.com or Railway.app.

---

## 📁 Project Structure

```
zoom_bot/
├── start.py                # Universal Master Launcher (Auto OS & Port Detector)
├── zoom_bot.py             # Core Stealth Zoom Engine & Feedback Resolver
├── app.py                  # Flask Web API Backend Server
├── requirements.txt        # Dependencies (playwright, flask)
├── run_mac_linux.sh        # 1-Click Launcher for Mac & Linux
├── run_windows.bat         # 1-Click Launcher for Windows
├── Dockerfile              # Docker Container configuration for Cloud
├── render.yaml             # Render.com Cloud Deployment manifest
├── templates/
│   └── index.html          # Dark Mode Web Dashboard UI
└── static/
    ├── style.css           # Glassmorphism Styling & Responsive Layout
    └── app.js              # Real-Time Polling & Form Controller
```

---

## 🚀 Quick Start Instructions

### 1. Run on Mac / Linux:
```bash
cd zoom_bot
./run_mac_linux.sh
```

### 2. Run on Windows:
Double-click `run_windows.bat` or run in CMD:
```cmd
python start.py
```

### 3. Access on Mobile Phone (iPhone / Android):
Terminal will display your local network link, e.g.:
```
http://192.168.1.XX:5000
```
Open this link on your phone browser to control the bot remotely!

---

## ☁️ Cloud Deployment (24/7 Hosting)

Deploy to **Render.com** (Free):
1. Push this repository to GitHub.
2. Go to [Render.com](https://render.com) -> New Web Service.
3. Connect your repository, select **Docker** environment.
4. Click Deploy. Access your custom URL from anywhere!

---

## 📄 License & Credits

Created & Maintained by **Satyaa Yadav**.
