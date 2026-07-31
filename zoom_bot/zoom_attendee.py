import argparse
import sys
import time
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError

def log(message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}", flush=True)

def join_zoom_meeting(meeting_id, passcode, display_name, duration_mins, headless=True):
    log(f"Starting Zoom Bot for Meeting ID: {meeting_id}")
    
    with sync_playwright() as p:
        # Configure browser options to mute audio, use fake media devices, and grant permissions
        browser_args = [
            "--use-fake-ui-for-media-stream",
            "--use-fake-device-for-media-stream",
            "--mute-audio",
            "--no-sandbox",
            "--disable-setuid-sandbox",
        ]
        
        log(f"Launching browser (headless={headless})...")
        browser = p.chromium.launch(
            headless=headless,
            args=browser_args
        )
        
        # Grant permissions to camera and microphone automatically
        context = browser.new_context(
            permissions=["microphone", "camera"],
            viewport={"width": 1280, "height": 720}
        )
        
        page = context.new_page()
        
        # Construct the Zoom Web Client URL
        url = f"https://zoom.us/wc/join/{meeting_id}"
        log(f"Navigating to {url}...")
        
        try:
            page.goto(url, wait_until="networkidle", timeout=60000)
        except Exception as e:
            log(f"Initial navigation warning: {e}. Retrying or continuing...")
            
        # Give the page a moment to render scripts
        page.wait_for_timeout(3000)
        
        # Check if we are redirected or see a Cookie consent banner and accept it to clear the UI
        try:
            cookie_btn = page.get_by_role("button", name="Accept All") or page.locator("button:has-text('Accept')")
            if cookie_btn.is_visible(timeout=2000):
                cookie_btn.click()
                log("Accepted cookies banner.")
        except Exception:
            pass

        # Helper to find and interact with join fields
        # Note: Zoom WC has input fields for name and sometimes passcode.
        log("Looking for Name and Passcode input fields...")
        
        try:
            # Zoom Web Client layout selectors
            # 1. Look for Name input
            name_input_selectors = [
                "input#inputname",
                "input[name='inputname']",
                "input#input-username",
                "input[placeholder*='name']",
                "input[placeholder*='Name']",
                "input[type='text']"
            ]
            
            name_input = None
            for sel in name_input_selectors:
                try:
                    el = page.locator(sel)
                    if el.first.is_visible(timeout=1000):
                        name_input = el.first
                        log(f"Found Name input using selector: '{sel}'")
                        break
                except Exception:
                    continue
                    
            if not name_input:
                raise Exception("Could not find Display Name input field.")
                
            # 2. Fill Name
            name_input.fill(display_name)
            log(f"Filled display name: '{display_name}'")
            
            # 3. Look for Passcode input if prompted
            # Zoom sometimes prompts passcode before name, or on the same screen, or after name.
            if passcode:
                passcode_input_selectors = [
                    "input#inputpasscode",
                    "input[name='inputpasscode']",
                    "input#input-passcode",
                    "input[placeholder*='passcode']",
                    "input[placeholder*='Passcode']",
                    "input[placeholder*='password']",
                    "input[type='password']"
                ]
                
                passcode_input = None
                for sel in passcode_input_selectors:
                    try:
                        el = page.locator(sel)
                        if el.first.is_visible(timeout=1000):
                            passcode_input = el.first
                            log(f"Found Passcode input using selector: '{sel}'")
                            break
                    except Exception:
                        continue
                        
                if passcode_input:
                    passcode_input.fill(passcode)
                    log("Filled passcode.")
                else:
                    log("Passcode was provided but passcode field is not visible on first screen. It might appear later or might not be required.")
            
            # 4. Click Join Button
            join_btn_selectors = [
                "button.button-join",
                "button:has-text('Join')",
                "button[type='submit']",
                ".join-btn"
            ]
            
            join_btn = None
            for sel in join_btn_selectors:
                try:
                    el = page.locator(sel)
                    if el.first.is_visible(timeout=1000):
                        join_btn = el.first
                        log(f"Found Join button using selector: '{sel}'")
                        break
                except Exception:
                    continue
                    
            if not join_btn:
                # Try getting by role
                join_btn = page.get_by_role("button", name="Join")
                
            join_btn.click()
            log("Clicked Join button.")
            
        except Exception as e:
            log(f"Error during initial form fill: {e}")
            # Take screenshot for debugging
            page.screenshot(path="join_error.png")
            log("Saved join_error.png screenshot.")
            browser.close()
            return False

        # Wait for passcode dialog if it appears AFTER clicking join
        if passcode:
            page.wait_for_timeout(3000)
            try:
                passcode_input_selectors = [
                    "input#inputpasscode",
                    "input[name='inputpasscode']",
                    "input#input-passcode",
                    "input[type='password']"
                ]
                passcode_input = None
                for sel in passcode_input_selectors:
                    el = page.locator(sel)
                    if el.first.is_visible(timeout=1000):
                        passcode_input = el.first
                        break
                if passcode_input:
                    passcode_input.fill(passcode)
                    log("Filled passcode (on post-click prompt).")
                    join_btn = page.get_by_role("button", name="Join") or page.locator("button:has-text('Join')")
                    join_btn.click()
                    log("Clicked Join button again.")
            except Exception:
                pass

        # Handle joining flow (Waiting room, Terms of Service agreements, etc.)
        log("Monitoring meeting connection state...")
        start_time = time.time()
        end_time = start_time + (duration_mins * 60)
        
        in_meeting = False
        in_waiting_room = False
        
        while time.time() < end_time:
            page.wait_for_timeout(5000) # Check status every 5 seconds
            
            # Check for Terms of Service / Privacy Policy popup (often appears when joining)
            try:
                agree_btn = page.get_by_role("button", name="Agree") or page.locator("button:has-text('Agree')") or page.locator("button:has-text('I Agree')")
                if agree_btn.is_visible(timeout=1000):
                    agree_btn.click()
                    log("Accepted Zoom Terms of Service Popup.")
            except Exception:
                pass
                
            # Check for Preview screen video/audio prompts
            # Zoom web client often shows a preview screen asking to join with computer audio
            try:
                audio_btn = page.locator("button:has-text('Join Audio by Computer')") or page.locator("button:has-text('Join Audio')")
                if audio_btn.is_visible(timeout=1000):
                    audio_btn.click()
                    log("Clicked 'Join Audio by Computer'.")
            except Exception:
                pass
                
            # Check for waiting room state (using visible body text to avoid false positives in raw HTML JS bundles)
            waiting_room_indicators = [
                "Please wait, the meeting host will let you in soon",
                "Waiting for the host to start this meeting",
                "Please wait for the host to start",
                "The host will let you in soon",
                "Waiting for host approval"
            ]
            
            is_waiting = False
            try:
                visible_text = page.inner_text("body")
                for indicator in waiting_room_indicators:
                    if indicator.lower() in visible_text.lower():
                        is_waiting = True
                        break
            except Exception:
                pass
            
            if is_waiting:
                if not in_waiting_room:
                    log("Bot is currently in the WAITING ROOM. Waiting for host approval...")
                    in_waiting_room = True
                    in_meeting = False
                continue
                
            # Check if we are inside the meeting
            # Look for meeting controls like mic/camera icons, leave button, etc.
            leave_btn = page.locator("button:has-text('Leave')") or page.locator("button:has-text('Leave Meeting')") or page.locator(".footer-button-base__leave-btn")
            
            if leave_btn.is_visible(timeout=1000):
                if not in_meeting:
                    log("SUCCESS: Bot has successfully entered the ZOOM MEETING!")
                    in_meeting = True
                    in_waiting_room = False
                    
                    # Double check muting of mic/video
                    mute_audio_and_video(page)
            else:
                # If we were in meeting and now leave button is gone, we might have been disconnected or meeting ended
                if in_meeting:
                    log("Leave button disappeared. Bot has disconnected or host ended the meeting.")
                    break
            
            # Print periodic status
            elapsed = int(time.time() - start_time)
            log(f"Status check - Elapsed: {elapsed//60}m {elapsed%60}s / Target: {duration_mins}m. Still attending...")
            
        log("Meeting duration completed or bot disconnected. Leaving meeting...")
        try:
            leave_btn = page.locator("button:has-text('Leave')") or page.locator("button:has-text('Leave Meeting')") or page.locator(".footer-button-base__leave-btn")
            if leave_btn.is_visible(timeout=1000):
                leave_btn.click()
                log("Clicked Leave button.")
                # Confirm leave
                confirm_leave = page.locator("button:has-text('Leave Meeting')")
                if confirm_leave.is_visible(timeout=1000):
                    confirm_leave.click()
                    log("Confirmed Leave.")
        except Exception:
            pass
            
        log("Closing browser session.")
        browser.close()
        return True

def mute_audio_and_video(page):
    """
    Attempts to click the mute microphone and stop video buttons in the Zoom web client UI.
    This acts as a second layer of defense alongside the browser permission settings.
    """
    log("Ensuring microphone and camera are turned off in Zoom UI...")
    
    # 1. Handle Microphone
    # The button text or aria-label changes depending on whether muted or unmuted
    try:
        # If it says 'Mute', it means we are active. Click it to mute.
        mute_btn = page.locator("button[aria-label^='Mute']") or page.locator("button:has-text('Mute')")
        if mute_btn.is_visible(timeout=1000):
            mute_btn.click()
            log("Microphone muted via Zoom UI.")
        else:
            # Check if it already says 'Unmute' (meaning it is muted)
            unmute_btn = page.locator("button[aria-label^='Unmute']") or page.locator("button:has-text('Unmute')")
            if unmute_btn.is_visible(timeout=1000):
                log("Microphone is already muted (UI shows Unmute).")
    except Exception as e:
        log(f"Failed to mute audio in UI (might be already muted or layout mismatch): {e}")

    # 2. Handle Video
    try:
        # If it says 'Stop Video', it means camera is active. Click it to stop.
        stop_video_btn = page.locator("button[aria-label^='Stop Video']") or page.locator("button:has-text('Stop Video')")
        if stop_video_btn.is_visible(timeout=1000):
            stop_video_btn.click()
            log("Video camera stopped via Zoom UI.")
        else:
            # Check if it already says 'Start Video' (meaning it is off)
            start_video_btn = page.locator("button[aria-label^='Start Video']") or page.locator("button:has-text('Start Video')")
            if start_video_btn.is_visible(timeout=1000):
                log("Video is already stopped (UI shows Start Video).")
    except Exception as e:
        log(f"Failed to stop video in UI: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Zoom Online Meeting Attendee Bot in Python")
    parser.add_argument("--id", required=True, help="Zoom Meeting ID (numbers only, e.g., 1234567890)")
    parser.add_argument("--passcode", default="", help="Zoom Meeting Passcode / Password")
    parser.add_argument("--name", default="Attendee Bot", help="Display Name for the bot in the meeting")
    parser.add_argument("--duration", type=int, default=30, help="Duration to stay in the meeting (in minutes)")
    parser.add_argument("--headed", action="store_true", help="Run browser in headed mode (visible window)")
    
    args = parser.parse_args()
    
    # Clean meeting_id (keep digits only to remove quotes, spaces, hyphens)
    meeting_id = ''.join(c for c in args.id if c.isdigit())
    passcode = args.passcode.strip('\'" ')
    name = args.name.strip('\'" ')
    
    if not meeting_id:
        log("ERROR: Invalid Meeting ID provided. Meeting ID must contain numbers.")
        sys.exit(1)
    
    success = join_zoom_meeting(
        meeting_id=meeting_id,
        passcode=passcode,
        display_name=name,
        duration_mins=args.duration,
        headless=not args.headed
    )
    
    if success:
        log("Zoom bot session completed successfully.")
        sys.exit(0)
    else:
        log("Zoom bot session failed.")
        sys.exit(1)
