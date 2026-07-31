import argparse
import json
import os
import sys
import time
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError

# Global status dictionary for Web API monitoring
current_status = {
    "is_active": False,
    "state": "IDLE", # IDLE, CONNECTING, FORM_FILLING, WAITING_ROOM, IN_MEETING, DISCONNECTED, ERROR
    "meeting_id": "",
    "display_name": "",
    "student_email": "",
    "message": "Bot is idle.",
    "start_time": None,
    "duration_mins": 120,
    "elapsed_seconds": 0,
    "has_preview": False,
    "feedback_submitted": False,
    "attendance_record": None,
    "error": None,
    "author": "Made by Satyaa Yadav"
}

stop_flag = False

def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    formatted = f"[{timestamp}] {message}"
    print(formatted, flush=True)
    current_status["message"] = message

def update_status(state, message=None):
    current_status["state"] = state
    if message:
        log(message)

def find_first_visible(page, locators, timeout=1000):
    for loc in locators:
        try:
            if loc.first.is_visible(timeout=timeout):
                return loc.first
        except Exception:
            continue
    return None

def click_first_visible(page, locators, timeout=1000):
    target = find_first_visible(page, locators, timeout)
    if target:
        try:
            target.click(force=True)
            return True
        except Exception as e:
            log(f"Failed to click visible element: {e}")
    return False

def mute_audio_and_video(page):
    log("Ensuring microphone and camera are turned off in Zoom UI...")
    
    mute_candidates = [
        page.locator("button[aria-label^='Mute']"),
        page.locator("button:has-text('Mute')")
    ]
    unmute_candidates = [
        page.locator("button[aria-label^='Unmute']"),
        page.locator("button:has-text('Unmute')")
    ]
    
    mute_btn = find_first_visible(page, mute_candidates, timeout=1000)
    if mute_btn:
        try:
            mute_btn.click(force=True)
            log("Microphone muted via Zoom UI.")
        except Exception as e:
            log(f"Failed to click Mute button: {e}")
    else:
        unmute_btn = find_first_visible(page, unmute_candidates, timeout=1000)
        if unmute_btn:
            log("Microphone is already muted.")

    stop_video_candidates = [
        page.locator("button[aria-label^='Stop Video']"),
        page.locator("button:has-text('Stop Video')")
    ]
    start_video_candidates = [
        page.locator("button[aria-label^='Start Video']"),
        page.locator("button:has-text('Start Video')")
    ]
    
    stop_video_btn = find_first_visible(page, stop_video_candidates, timeout=1000)
    if stop_video_btn:
        try:
            stop_video_btn.click(force=True)
            log("Video camera stopped via Zoom UI.")
        except Exception as e:
            log(f"Failed to click Stop Video button: {e}")
    else:
        start_video_btn = find_first_visible(page, start_video_candidates, timeout=1000)
        if start_video_btn:
            log("Video is already stopped.")

def handle_feedback_forms(page):
    """
    Detects and automatically fills & submits Zoom feedback, survey, and rating forms at the end of class.
    """
    try:
        # Check for Feedback / Survey dialogs or buttons
        survey_locators = [
            page.locator(".survey-dialog"),
            page.locator(".zoom-feedback-dialog"),
            page.locator("text='Feedback'"),
            page.locator("text='Survey'"),
            page.locator("text='Rate this class'"),
            page.locator("form[action*='survey']")
        ]
        
        if find_first_visible(page, survey_locators, timeout=500):
            log("📝 Feedback/Survey form detected! Auto-filling feedback...")
            
            # 1. Select highest rating radio buttons (5 stars / Excellent)
            radios = page.locator("input[type='radio']").all()
            for r in radios:
                try:
                    val = r.get_attribute("value") or ""
                    # Pick 5 or highest rating
                    if val in ["5", "10", "excellent", "great", "yes"] or not val:
                        r.check(force=True)
                except Exception:
                    pass

            # 2. Fill text feedback input if present
            feedback_text_selectors = [
                page.locator("textarea"),
                page.locator("input[placeholder*='feedback' i]"),
                page.locator("input[placeholder*='comment' i]"),
                page.locator("input[placeholder*='opinion' i]")
            ]
            text_field = find_first_visible(page, feedback_text_selectors, timeout=500)
            if text_field:
                text_field.fill("Excellent and very informative class! Thank you teacher.")
                log("Filled positive feedback comments.")

            # 3. Submit Feedback
            submit_candidates = [
                page.locator("button:has-text('Submit')"),
                page.locator("button:has-text('Send Feedback')"),
                page.locator("button:has-text('Submit Survey')"),
                page.locator("button[type='submit']")
            ]
            if click_first_visible(page, submit_candidates, timeout=1000):
                log("✅ Feedback Form successfully submitted!")
                current_status["feedback_submitted"] = True
                return True
    except Exception as e:
        log(f"Feedback auto-fill attempt: {e}")
    return False

def capture_preview(page, output_dir):
    try:
        os.makedirs(output_dir, exist_ok=True)
        preview_path = os.path.join(output_dir, "preview.png")
        page.screenshot(path=preview_path)
        current_status["has_preview"] = True
    except Exception:
        pass

def save_attendance_receipt(meeting_id, name, email, start_time_str, end_time_str, duration_mins, elapsed_mins, feedback_submitted=False):
    receipts_dir = os.path.join(os.path.dirname(__file__), "attendance_receipts")
    os.makedirs(receipts_dir, exist_ok=True)
    
    receipt = {
        "status": "ATTENDANCE_COMPLETED",
        "student_name": name,
        "student_email": email,
        "zoom_meeting_id": meeting_id,
        "joined_at": start_time_str,
        "left_at": end_time_str,
        "target_duration_mins": duration_mins,
        "actual_attended_mins": round(elapsed_mins, 2),
        "attendance_percentage": min(100.0, round((elapsed_mins / max(1, duration_mins)) * 100, 1)),
        "feedback_submitted": feedback_submitted,
        "author": "Made by Satyaa Yadav",
        "verified_by": "Zoom Auto-Attendee Engine by Satyaa Yadav"
    }
    
    filename = f"attendance_{meeting_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    filepath = os.path.join(receipts_dir, filename)
    
    with open(filepath, "w") as f:
        json.dump(receipt, f, indent=4)
        
    current_status["attendance_record"] = receipt
    log(f"🎓 Attendance Receipt saved to {filename} ({receipt['attendance_percentage']}% completed) - Made by Satyaa Yadav")
    return receipt

def join_zoom_meeting(meeting_id, passcode="", display_name="Student", student_email="", duration_mins=120, auto_feedback=True, headless=True, static_dir=None):
    global stop_flag
    stop_flag = False
    
    meeting_id = str(meeting_id).replace(" ", "").strip()
    passcode = str(passcode).strip()
    display_name = str(display_name).strip()
    student_email = str(student_email).strip()
    
    current_status["is_active"] = True
    current_status["meeting_id"] = meeting_id
    current_status["display_name"] = display_name
    current_status["student_email"] = student_email
    current_status["duration_mins"] = duration_mins
    current_status["start_time"] = time.time()
    current_status["elapsed_seconds"] = 0
    current_status["has_preview"] = False
    current_status["feedback_submitted"] = False
    current_status["attendance_record"] = None
    current_status["error"] = None
    current_status["author"] = "Made by Satyaa Yadav"
    
    start_dt_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    if static_dir is None:
        static_dir = os.path.join(os.path.dirname(__file__), "static")

    update_status("CONNECTING", f"Starting Stealth Zoom session (Target: {duration_mins} mins / 2 Hours) - Made by Satyaa Yadav")
    
    try:
        with sync_playwright() as p:
            browser_args = [
                "--disable-blink-features=AutomationControlled",
                "--use-fake-ui-for-media-stream",
                "--use-fake-device-for-media-stream",
                "--mute-audio",
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage"
            ]
            
            user_agent = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
            
            log(f"Launching Stealth browser engine (headless={headless})...")
            browser = p.chromium.launch(
                headless=headless,
                args=browser_args
            )
            
            context = browser.new_context(
                user_agent=user_agent,
                permissions=["microphone", "camera"],
                viewport={"width": 1280, "height": 720}
            )
            
            context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
                Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
                Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
            """)
            
            page = context.new_page()
            url = f"https://zoom.us/wc/join/{meeting_id}"
            log(f"Navigating to Zoom Web Client: {url}...")
            
            try:
                page.goto(url, wait_until="networkidle", timeout=60000)
            except Exception as e:
                log(f"Initial navigation warning: {e}. Retrying/continuing...")
                
            page.wait_for_timeout(3000)
            
            # Handle Cookie Banner
            cookie_candidates = [
                page.get_by_role("button", name="Accept All"),
                page.locator("button:has-text('Accept')"),
                page.locator("button:has-text('Accept All')")
            ]
            if click_first_visible(page, cookie_candidates, timeout=2000):
                log("Accepted cookies banner.")
            
            update_status("FORM_FILLING", "Locating Passcode, Name, and Email fields...")
            
            try:
                # 1. Passcode Field
                passcode_input = None
                if passcode:
                    passcode_selectors = [
                        page.get_by_label("Meeting Passcode"),
                        page.get_by_label("Passcode"),
                        page.locator("input#inputpasscode"),
                        page.locator("input[name='inputpasscode']"),
                        page.locator("input#input-passcode"),
                        page.locator("xpath=//label[contains(translate(text(), 'PASSCODE', 'passcode'), 'passcode')]/following::input[1]"),
                        page.locator("input[placeholder*='Passcode']"),
                        page.locator("input[placeholder*='passcode']"),
                        page.locator("input[type='password']")
                    ]
                    passcode_input = find_first_visible(page, passcode_selectors, timeout=1500)
                    if passcode_input:
                        passcode_input.fill(passcode)
                        log("Filled Passcode into Passcode field.")

                # 2. Email Field
                if student_email:
                    email_selectors = [
                        page.get_by_label("Email Address"),
                        page.get_by_label("Email"),
                        page.locator("input#inputemail"),
                        page.locator("input[name='inputemail']"),
                        page.locator("input#input-email"),
                        page.locator("input[type='email']"),
                        page.locator("xpath=//label[contains(translate(text(), 'EMAIL', 'email'), 'email')]/following::input[1]"),
                        page.locator("input[placeholder*='email' i]"),
                        page.locator("input[placeholder*='Email' i]")
                    ]
                    email_input = find_first_visible(page, email_selectors, timeout=1500)
                    if email_input:
                        email_input.fill(student_email)
                        log(f"Filled student email: '{student_email}'")

                # 3. Name Field
                name_selectors = [
                    page.get_by_label("Your Name"),
                    page.get_by_label("Name"),
                    page.locator("input#inputname"),
                    page.locator("input[name='inputname']"),
                    page.locator("input#input-username"),
                    page.locator("xpath=//label[contains(translate(text(), 'NAME', 'name'), 'name')]/following::input[1]"),
                    page.locator("input[placeholder*='Name']"),
                    page.locator("input[placeholder*='name']"),
                    page.get_by_placeholder("Enter your name")
                ]
                name_input = find_first_visible(page, name_selectors, timeout=2000)
                
                if not name_input:
                    inputs = page.locator("input").all()
                    if len(inputs) >= 2:
                        name_input = inputs[1]
                    elif len(inputs) == 1:
                        name_input = inputs[0]
                        
                if not name_input:
                    raise Exception("Could not find Display Name input field.")
                    
                name_input.fill(display_name)
                log(f"Filled display name: '{display_name}'")
                
                # 4. Check for Incorrect Passcode Error
                err_loc = page.locator("text='Incorrect Password'").or_(page.locator("text='Incorrect Passcode'")).or_(page.locator(".error-message"))
                if err_loc.is_visible(timeout=1000):
                    raise Exception("Zoom returned: 'Incorrect Password'. The passcode provided for this meeting is invalid.")

                # 5. Join Button
                join_btn_selectors = [
                    page.locator("button.preview-join-button:not([disabled])"),
                    page.locator("button.button-join"),
                    page.locator("button:has-text('Join'):not([disabled])"),
                    page.locator("button:has-text('Join')"),
                    page.locator("button[type='submit']"),
                    page.get_by_role("button", name="Join")
                ]
                
                page.wait_for_timeout(1000)
                join_btn = find_first_visible(page, join_btn_selectors, timeout=3000)
                if not join_btn:
                    if err_loc.is_visible(timeout=500):
                        raise Exception("Zoom returned: 'Incorrect Password'. The passcode provided for this meeting is invalid.")
                    raise Exception("Could not locate enabled Join button. Check if Passcode or Name is missing.")
                    
                join_btn.click(force=True)
                log("Clicked Join button.")
                capture_preview(page, static_dir)
                
            except Exception as e:
                update_status("ERROR", f"{e}")
                capture_preview(page, static_dir)
                browser.close()
                current_status["is_active"] = False
                return False
                
            # Connection Monitoring Loop (Default 2 Hours)
            start_time = time.time()
            end_time = start_time + (duration_mins * 60)
            in_meeting = False
            in_waiting_room = False
            actual_attended_secs = 0
            feedback_done = False
            
            log(f"Monitoring meeting connection state (Target Duration: {duration_mins} mins / {round(duration_mins/60, 1)} hours)...")
            
            while time.time() < end_time:
                if stop_flag:
                    log("Manual stop requested from Web Dashboard. Exiting meeting...")
                    break
                    
                page.wait_for_timeout(3000)
                current_status["elapsed_seconds"] = int(time.time() - start_time)
                capture_preview(page, static_dir)
                
                # Check & Auto-Fill Feedback / Survey Forms
                if auto_feedback and not feedback_done:
                    if handle_feedback_forms(page):
                        feedback_done = True
                
                # Check for Terms of Service Popup
                agree_candidates = [
                    page.get_by_role("button", name="Agree"),
                    page.locator("button:has-text('Agree')"),
                    page.locator("button:has-text('I Agree')")
                ]
                if click_first_visible(page, agree_candidates, timeout=1000):
                    log("Accepted Zoom Terms of Service Popup.")
                    
                # Check for Audio Prompt
                audio_candidates = [
                    page.locator("button:has-text('Join Audio by Computer')"),
                    page.locator("button:has-text('Join Audio')")
                ]
                if click_first_visible(page, audio_candidates, timeout=1000):
                    log("Clicked 'Join Audio by Computer'.")
                    
                # Check for Waiting Room
                waiting_indicators = [
                    "Please wait, the meeting host will let you in soon",
                    "Waiting for the host to start this meeting",
                    "waiting-room",
                    "Waiting Room"
                ]
                is_waiting = False
                try:
                    p_content = page.content()
                    for indicator in waiting_indicators:
                        if indicator in p_content:
                            is_waiting = True
                            break
                except Exception:
                    pass
                    
                if is_waiting:
                    if not in_waiting_room:
                        update_status("WAITING_ROOM", "Bot is in the WAITING ROOM. Waiting for host approval...")
                        in_waiting_room = True
                        in_meeting = False
                    continue
                    
                # Check if Host ended meeting early
                host_ended_indicators = [
                    "This meeting has been ended by host",
                    "The host has ended this meeting",
                    "This meeting has ended",
                    "Meeting has ended",
                    "Host has ended the meeting"
                ]
                
                host_ended_early = False
                try:
                    p_text = page.content()
                    for ind in host_ended_indicators:
                        if ind in p_text:
                            host_ended_early = True
                            break
                except Exception:
                    pass
                    
                if host_ended_early:
                    log("🚨 Host ended the meeting early! Capturing final feedback form & recording attendance...")
                    update_status("HOST_ENDED_EARLY", "Host ended the meeting early before target duration.")
                    if auto_feedback and not feedback_done:
                        handle_feedback_forms(page)
                    break
                    
                # Check for Leave Button (indicates inside meeting)
                leave_candidates = [
                    page.locator("button:has-text('Leave')"),
                    page.locator("button:has-text('Leave Meeting')"),
                    page.locator(".footer-button-base__leave-btn")
                ]
                leave_btn = find_first_visible(page, leave_candidates, timeout=1000)
                
                if leave_btn:
                    actual_attended_secs += 3
                    if not in_meeting:
                        update_status("IN_MEETING", f"SUCCESS: Student '{display_name}' ({student_email}) is attending Zoom Class!")
                        in_meeting = True
                        in_waiting_room = False
                        mute_audio_and_video(page)
                else:
                    if in_meeting:
                        log("Leave button disappeared. Host ended class early or disconnected.")
                        update_status("HOST_ENDED_EARLY", "Host ended the meeting early. Recording attendance...")
                        if auto_feedback and not feedback_done:
                            handle_feedback_forms(page)
                        break
                        
            # Final check for Feedback Form before disconnecting
            if auto_feedback and not feedback_done:
                handle_feedback_forms(page)

            log("2-Hour Session duration completed or leave requested. Disconnecting browser...")
            try:
                leave_candidates = [
                    page.locator("button:has-text('Leave')"),
                    page.locator("button:has-text('Leave Meeting')")
                ]
                leave_btn = find_first_visible(page, leave_candidates, timeout=1000)
                if leave_btn:
                    leave_btn.click(force=True)
                    page.wait_for_timeout(500)
                    confirm = page.locator("button:has-text('Leave Meeting')")
                    if confirm.is_visible(timeout=1000):
                        confirm.click(force=True)
            except Exception:
                pass
                
            browser.close()
            
            end_dt_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            elapsed_mins = actual_attended_secs / 60.0
            
            # Save Attendance Record
            save_attendance_receipt(
                meeting_id=meeting_id,
                name=display_name,
                email=student_email,
                start_time_str=start_dt_str,
                end_time_str=end_dt_str,
                duration_mins=duration_mins,
                elapsed_mins=elapsed_mins,
                feedback_submitted=feedback_done
            )
            
            update_status("IDLE", f"2-Hour Attendance completed successfully for {display_name} ({round(elapsed_mins, 1)} mins attended) - Made by Satyaa Yadav.")
            current_status["is_active"] = False
            return True
            
    except Exception as ex:
        update_status("ERROR", f"Unhandled error: {ex}")
        current_status["is_active"] = False
        return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Stealth Zoom 2-Hour Attendance & Feedback Bot (Made by Satyaa Yadav)")
    parser.add_argument("--id", required=True, help="Zoom Meeting ID")
    parser.add_argument("--passcode", default="", help="Zoom Passcode")
    parser.add_argument("--name", default="Student", help="Student Display Name")
    parser.add_argument("--email", default="", help="Student Email Address")
    parser.add_argument("--duration", type=int, default=120, help="Duration in minutes (default 120 / 2 Hours)")
    parser.add_argument("--no-feedback", action="store_true", help="Disable automatic feedback form submission")
    parser.add_argument("--headed", action="store_true", help="Run in headed mode")
    
    args = parser.parse_args()
    
    join_zoom_meeting(
        meeting_id=args.id,
        passcode=args.passcode,
        display_name=args.name,
        student_email=args.email,
        duration_mins=args.duration,
        auto_feedback=not args.no_feedback,
        headless=not args.headed
    )
