import os
import glob
import threading
import tkinter as tk
from tkinter import messagebox

from video_crowd_monitor import (
    run_video_monitor,
    SAFE_CAPACITY_DEFAULT,
    MIN_BLOB_AREA_DEFAULT,
    MOTION_CALM_DEFAULT,
    MOTION_PANIC_DEFAULT,
)


BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def list_project_videos():
    """
    Find all video files under the project folder (non-recursive in root and videos/).
    This keeps everything inside the project, no external paths.
    """
    exts = ("*.mp4", "*.avi", "*.mov", "*.mkv")
    files = []

    # Search project root
    for ext in exts:
        files.extend(glob.glob(os.path.join(BASE_DIR, ext)))

    # Search videos/ subfolder if it exists
    videos_dir = os.path.join(BASE_DIR, "videos")
    if os.path.isdir(videos_dir):
        for ext in exts:
            files.extend(glob.glob(os.path.join(videos_dir, ext)))

    return sorted(set(files))


def start_monitors():
    # Read common settings
    try:
        safe_capacity = int(capacity_var.get())
        if safe_capacity <= 0:
            raise ValueError
    except Exception:
        messagebox.showerror("Invalid value", "Safe capacity must be a positive integer.")
        return

    try:
        min_blob_area = int(blob_var.get())
        if min_blob_area <= 0:
            raise ValueError
    except Exception:
        messagebox.showerror("Invalid value", "Min blob area must be a positive integer.")
        return

    try:
        motion_calm = float(motion_calm_var.get())
        motion_panic = float(motion_panic_var.get())
        if motion_panic <= motion_calm:
            raise ValueError
    except Exception:
        messagebox.showerror(
            "Invalid value",
            "Motion thresholds must be numbers and panic > calm.",
        )
        return

    # Video sources (limited to project videos or webcam)
    srcs = []
    for var in (source1_var, source2_var):
        choice = var.get().strip()
        if choice == "Webcam (0)":
            srcs.append(0)
        elif choice in VIDEO_CHOICES:
            srcs.append(choice)  # full path to project video
        else:
            messagebox.showerror("Invalid source", "Please select a valid source for each stream.")
            return

    root.destroy()

    def launch(name, source):
        run_video_monitor(
            source=source,
            safe_capacity=safe_capacity,
            min_blob_area=min_blob_area,
            motion_calm=motion_calm,
            motion_panic=motion_panic,
            window_name=name,
        )

    threads = []
    for idx, src in enumerate(srcs, start=1):
        t = threading.Thread(
            target=launch,
            args=(f"Stream {idx}", src),
            daemon=True,
        )
        threads.append(t)
        t.start()

    for t in threads:
        t.join()


root = tk.Tk()
root.title("Multi-Video Crowd & Theft Monitor")
root.configure(bg="#111827")
root.resizable(False, False)

video_paths = list_project_videos()
VIDEO_CHOICES = ["Webcam (0)"] + video_paths

main_frame = tk.Frame(root, bg="#111827")
main_frame.pack(padx=12, pady=12)

header = tk.Label(
    main_frame,
    text="Crowd & Behaviour Monitor",
    font=("Segoe UI", 14, "bold"),
    fg="#E5E7EB",
    bg="#111827",
)
header.grid(row=0, column=0, columnspan=3, pady=(0, 10), sticky="w")

row = 1
tk.Label(
    main_frame,
    text="Stream 1 source (project videos only or webcam):",
    fg="#E5E7EB",
    bg="#111827",
).grid(row=row, column=0, sticky="w", padx=5, pady=5)
source1_var = tk.StringVar(value=VIDEO_CHOICES[0])
tk.OptionMenu(main_frame, source1_var, *VIDEO_CHOICES).grid(
    row=row, column=1, padx=5, pady=5, sticky="w"
)

row += 1
tk.Label(
    main_frame,
    text="Stream 2 source (project videos only or webcam):",
    fg="#E5E7EB",
    bg="#111827",
).grid(row=row, column=0, sticky="w", padx=5, pady=5)
source2_var = tk.StringVar(value=VIDEO_CHOICES[0])
tk.OptionMenu(main_frame, source2_var, *VIDEO_CHOICES).grid(
    row=row, column=1, padx=5, pady=5, sticky="w"
)

row += 1
tk.Label(root, text="Safe capacity (people):").grid(row=row, column=0, sticky="w", padx=5, pady=5)
capacity_var = tk.StringVar(value=str(SAFE_CAPACITY_DEFAULT))
tk.Entry(root, textvariable=capacity_var, width=10).grid(row=row, column=1, padx=5, pady=5, sticky="w")

row += 1
tk.Label(root, text="Min blob area (pixels):").grid(row=row, column=0, sticky="w", padx=5, pady=5)
blob_var = tk.StringVar(value=str(MIN_BLOB_AREA_DEFAULT))
tk.Entry(root, textvariable=blob_var, width=10).grid(row=row, column=1, padx=5, pady=5, sticky="w")

row += 1
tk.Label(root, text="Motion calm threshold:").grid(row=row, column=0, sticky="w", padx=5, pady=5)
motion_calm_var = tk.StringVar(value=str(MOTION_CALM_DEFAULT))
tk.Entry(root, textvariable=motion_calm_var, width=10).grid(row=row, column=1, padx=5, pady=5, sticky="w")

row += 1
tk.Label(root, text="Motion panic threshold:").grid(row=row, column=0, sticky="w", padx=5, pady=5)
motion_panic_var = tk.StringVar(value=str(MOTION_PANIC_DEFAULT))
tk.Entry(root, textvariable=motion_panic_var, width=10).grid(row=row, column=1, padx=5, pady=5, sticky="w")

row += 1
tk.Button(root, text="Start Both Streams", command=start_monitors).grid(
    row=row, column=0, columnspan=3, pady=10
)

root.mainloop()

