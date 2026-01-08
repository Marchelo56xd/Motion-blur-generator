import shutil
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
import subprocess
import threading

filename = ""
ffmpeg_process = None  # global reference to the running process


def get_base_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

def ensure_folders():
    base_dir = get_base_dir()
    os.makedirs(os.path.join(base_dir, "files", "input"), exist_ok=True)
    os.makedirs(os.path.join(base_dir, "files", "output"), exist_ok=True)

def get_unique_output_path(base_dir):
    output_dir = os.path.join(base_dir, "files", "output")
    base_name = "output"
    ext = ".mp4"
    counter = 1
    output_path = os.path.join(output_dir, f"{base_name}{ext}")

    while os.path.exists(output_path):
        counter += 1
        output_path = os.path.join(output_dir, f"{base_name}{counter}{ext}")

    return output_path


def select_file():
    global filename
    filename = filedialog.askopenfilename(
        filetypes=(("Video Files", "*.mp4"), ("All Files", "*.*"))
    )
    if not filename:
        return
    label_file.config(text=os.path.basename(filename))
    ensure_folders()

    base_dir = get_base_dir()
    input_path = os.path.join(base_dir, "files", "input", "input.mp4")
    shutil.copy2(filename, input_path)


def run_ffmpeg(frames, codec):
    global ffmpeg_process
    base_dir = get_base_dir()
    ffmpeg_path = os.path.join(base_dir, "files", "ffmpeg.exe")
    input_path = os.path.join(base_dir, "files", "input", "input.mp4")
    output_path = get_unique_output_path(base_dir)

    ffmpeg_cmd = [
        ffmpeg_path,
        "-y",
        "-i", input_path,
        "-vf", f"tmix=frames={frames}:weights='1 1 1 1',fps=60",
        "-c:v", codec,
        "-preset", "slow",
        "-rc", "vbr_hq" if codec.endswith("nvenc") else None,
        "-cq", "19" if codec.endswith("nvenc") else None,
        "-b:v", "0",
        "-c:a", "aac",
        "-b:a", "320k",
        output_path
    ]
    ffmpeg_cmd = [arg for arg in ffmpeg_cmd if arg is not None]

    try:
        ffmpeg_process = subprocess.Popen(ffmpeg_cmd)
        ffmpeg_process.wait()  # wait until process finishes
        ffmpeg_process = None
        label_status.config(text=f"Rendering complete!\nOutput: {output_path}", fg="green")
        messagebox.showinfo("Done", f"Rendering complete!\nOutput: {output_path}")
    except FileNotFoundError:
        messagebox.showerror("Error", f"FFmpeg not found:\n{ffmpeg_path}")
        ffmpeg_process = None
    except subprocess.CalledProcessError as e:
        messagebox.showerror("Error", f"FFmpeg failed:\n{e}")
        ffmpeg_process = None

def run_ffmpeg_thread(frames):
    selected_codec = codec_var.get()
    threading.Thread(target=lambda: run_ffmpeg(frames, selected_codec), daemon=True).start()


def stop_ffmpeg():
    global ffmpeg_process
    if ffmpeg_process and ffmpeg_process.poll() is None:
        ffmpeg_process.terminate()
        label_status.config(text="Rendering stopped by user.", fg="red")
        ffmpeg_process = None
        messagebox.showinfo("Stopped", "FFmpeg process has been terminated.")
    else:
        messagebox.showinfo("Info", "No FFmpeg process is running.")


root = tk.Tk()
root.title("Motion Blur Generator")
root.geometry("750x550")
root.resizable(False, False)
root.configure(bg="#1e1e1e")

# Fonts
font_title = ("Segoe UI", 16, "bold")
font_label = ("Segoe UI", 12)
font_button = ("Segoe UI", 12, "bold")

# Title
title_label = tk.Label(root, text="Motion Blur Generator", font=font_title, bg="#1e1e1e", fg="#ffffff")
title_label.pack(pady=15)

# Input Frame
frame_input = tk.Frame(root, bg="#2e2e2e", padx=10, pady=10)
frame_input.pack(pady=10, fill="x", padx=20)

tk.Label(frame_input, text="Step 1: Choose input file", font=font_label, bg="#2e2e2e", fg="#ffffff").grid(row=0, column=0, sticky="w")
btn_browse = tk.Button(frame_input, text="Browse", font=font_button, bg="#4caf50", fg="white", command=select_file)
btn_browse.grid(row=0, column=1, padx=10)
label_file = tk.Label(frame_input, text="No file selected", font=font_label, bg="#2e2e2e", fg="#ffffff")
label_file.grid(row=1, column=0, columnspan=2, sticky="w", pady=5)

# Codec selection
tk.Label(frame_input, text="Select Codec:", font=font_label, bg="#2e2e2e", fg="#ffffff").grid(row=2, column=0, sticky="w", pady=5)
codec_var = tk.StringVar(value="h264_nvenc")
codec_menu = tk.OptionMenu(frame_input, codec_var, "h264_nvenc", "libx264")
codec_menu.config(font=font_label, bg="#3e3e3e", fg="white", width=12)
codec_menu.grid(row=2, column=1, sticky="w")

# Render Options Frame
frame_render = tk.Frame(root, bg="#2e2e2e", padx=10, pady=10)
frame_render.pack(pady=10, fill="x", padx=20)

tk.Label(frame_render, text="Step 2: Choose render option", font=font_label, bg="#2e2e2e", fg="#ffffff").grid(row=0, column=0, columnspan=4, sticky="w", pady=5)

btn_option2 = tk.Button(frame_render, text="120 → 60 FPS", font=font_button, bg="#2196f3", fg="white", width=15, command=lambda: run_ffmpeg_thread(2))
btn_option2.grid(row=1, column=0, padx=5, pady=5)

btn_option4 = tk.Button(frame_render, text="240 → 60 FPS", font=font_button, bg="#ff9800", fg="white", width=15, command=lambda: run_ffmpeg_thread(4))
btn_option4.grid(row=1, column=1, padx=5, pady=5)

btn_option6 = tk.Button(frame_render, text="360 → 60 FPS", font=font_button, bg="#f44336", fg="white", width=15, command=lambda: run_ffmpeg_thread(6))
btn_option6.grid(row=1, column=2, padx=5, pady=5)

# Stop Button
btn_stop = tk.Button(frame_render, text="STOP", font=font_button, bg="#f44336", fg="white", width=15, command=stop_ffmpeg)
btn_stop.grid(row=1, column=3, padx=5, pady=5)

# Status Label
label_status = tk.Label(root, text="", font=font_label, bg="#1e1e1e", fg="white")
label_status.pack(pady=20)

root.mainloop()
