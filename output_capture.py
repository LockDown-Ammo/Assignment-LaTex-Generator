from pathlib import Path
import subprocess
import time
import win32gui
import win32con
import pyautogui
import pygetwindow as gw
from datetime import datetime
from PIL import Image
import numpy as np
import cv2

def get_window_by_title(title: str, retries=30, delay=0.2):
    for _ in range(retries):
        wins = gw.getWindowsWithTitle(title)
        if wins:
            return wins[0]
        time.sleep(delay)
    return None

def bring_to_front(hwnd):
    try:
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
    except Exception:
        pass

def crop_terminal_region(img: Image.Image, pad: int = 15):
    np_img = np.array(img)
    cv_img = cv2.cvtColor(np_img, cv2.COLOR_RGB2GRAY)
    _, thresh = cv2.threshold(cv_img, 150, 255, cv2.THRESH_BINARY_INV)
    thresh = cv2.bitwise_not(thresh)
    coords = cv2.findNonZero(thresh)
    if coords is None:
        return img
    x, y, w, h = cv2.boundingRect(coords)
    x, y = max(0, x - pad), max(0, y - pad)
    w, h = max(w + 2 * pad, 700), h + 2 * pad
    
    return img.crop((x, y, x + w, y + h))

def capture_cpp_output_text(exe_path: Path, inputs: list[str]):
    process = subprocess.Popen(
        exe_path,
        stdin = subprocess.PIPE,
        stdout = subprocess.PIPE,
        stderr = subprocess.PIPE,
        text = True,
    )
    
    for arg in inputs:
        process.stdin.write(arg + '\n')
        process.stdin.flush()
    
    output = process.stdout.read()
    errors = process.stderr.read()
    process.wait()
    
    return output, errors      

def capture_cpp_output(exe_path: Path, save_dir: Path, title="CPP_OUTPUT_CAPTURE", pause_title="Screenshot", timeout=30000):

    save_dir.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%H%M%S")
    img_path = save_dir / f"output_{timestamp}.png"

    run_cmd = f'start "{title}" cmd /c "{exe_path} & echo. & echo. & title {pause_title} & pause"'
    subprocess.Popen(run_cmd, shell=True)

    win = get_window_by_title(title)
    if not win:
        win = get_window_by_title(pause_title)
        if not win:
            raise RuntimeError("Could not find terminal window.")
    bring_to_front(win._hWnd)
    
    while timeout > 0:
        w = get_window_by_title(pause_title, retries=1, delay=0.1)
        if w: break
        timeout -= 1
        
    if timeout <= 0:
        raise RuntimeError("Timeout waiting for program to finish.")

    bring_to_front(win._hWnd)
    time.sleep(1)

    screenshot = pyautogui.screenshot(region=(win.left + 10, win.top + 51, win.width - 15, win.height - 55))
    cropped = crop_terminal_region(screenshot)
    cropped.save(img_path)

    # Close terminal
    try:
        win32gui.PostMessage(win._hWnd, win32con.WM_CLOSE, 0, 0)
    except Exception:
        pass

    return img_path
