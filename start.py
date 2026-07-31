import sys
import os
import platform
import subprocess
import webbrowser
import socket
import time

def log(msg):
    print(f"[Auto-Detect] {msg}", flush=True)

def detect_system():
    os_name = platform.system()
    arch = platform.machine()
    py_ver = platform.python_version()
    
    if os_name == "Darwin":
        readable_os = "macOS (Apple Silicon)" if "arm" in arch.lower() else "macOS (Intel)"
    elif os_name == "Windows":
        readable_os = f"Windows {platform.release()} ({arch})"
    elif os_name == "Linux":
        readable_os = f"Linux ({arch})"
    else:
        readable_os = f"{os_name} ({arch})"
        
    return os_name, arch, readable_os, py_ver

def get_venv_python(project_dir):
    os_name = platform.system()
    if os_name == "Windows":
        return os.path.join(project_dir, ".venv", "Scripts", "python.exe")
    else:
        return os.path.join(project_dir, ".venv", "bin", "python")

def ensure_virtualenv(project_dir):
    # Check if we are already inside virtualenv
    in_venv = (sys.prefix != sys.base_prefix) or ("venv" in sys.prefix.lower())
    
    venv_dir = os.path.join(project_dir, ".venv")
    venv_py = get_venv_python(project_dir)
    
    if not in_venv:
        if not os.path.exists(venv_py):
            log(f"Creating isolated Python Virtual Environment at {venv_dir}...")
            subprocess.run([sys.executable, "-m", "venv", venv_dir], check=True)
            log("Virtual environment created successfully!")
            
        log("Relaunching process inside Python Virtual Environment...")
        # Re-execute script inside virtual environment
        os.execv(venv_py, [venv_py] + sys.argv)

def ensure_dependencies(project_dir):
    log("Verifying Python dependencies (Flask, Playwright)...")
    req_file = os.path.join(project_dir, "requirements.txt")
    
    try:
        import flask
        import playwright
        log("Dependencies verified!")
    except ImportError:
        log("Installing required packages (flask, playwright)...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", req_file], check=True)
        log("Packages installed successfully!")
        
    # Check Playwright Chromium Browser
    log("Checking Chromium browser binaries for Playwright...")
    try:
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)
        log("Chromium browser binary ready!")
    except Exception as e:
        log(f"Warning during browser installation check: {e}")

def find_available_port(start_port=5000):
    port = start_port
    while port < 5050:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
            port += 1
    return start_port

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def main():
    project_dir = os.path.dirname(os.path.abspath(__file__))
    os_name, arch, readable_os, py_ver = detect_system()
    
    print("=" * 65)
    print("⚡ UNIVERSAL ZOOM AUTO-ATTENDEE BOT LAUNCHER")
    print("=" * 65)
    log(f"Detected Operating System : {readable_os}")
    log(f"Detected Python Version   : {py_ver}")
    log(f"Project Directory        : {project_dir}")
    print("=" * 65)
    
    # 1. Ensure Virtual Environment
    ensure_virtualenv(project_dir)
    
    # 2. Ensure Dependencies & Browsers
    ensure_dependencies(project_dir)
    
    # 3. Find Free Port
    port = find_available_port(5000)
    local_ip = get_local_ip()
    
    log(f"Found open network port: {port}")
    log(f"Starting Web Application Server on http://localhost:{port}...")
    
    # 4. Open Default Web Browser after 2 seconds
    def open_browser():
        time.sleep(2)
        webbrowser.open(f"http://localhost:{port}")
        
    import threading
    threading.Thread(target=open_browser, daemon=True).start()
    
    print("\n" + "🌟" * 32)
    print(f"📱 MOBILE PHONE CONTROL LINK: http://{local_ip}:{port}")
    print(f"💻 LAPTOP / MAC CONTROL LINK: http://localhost:{port}")
    print("🌟" * 32 + "\n")
    
    # 5. Launch App
    import app
    app.app.run(host="0.0.0.0", port=port, debug=False)

if __name__ == "__main__":
    main()
