import tkinter as tk
from tkinter import messagebox, filedialog

from video_crowd_monitor import (
    run_video_monitor,
    SAFE_CAPACITY_DEFAULT,
    MIN_BLOB_AREA_DEFAULT,
    MOTION_CALM_DEFAULT,
    MOTION_PANIC_DEFAULT,
)


def browse_video():
    path = filedialog.askopenfilename(
        title="Select crowd video",
        filetypes=[("Video files", "*.mp4 *.avi *.mov *.mkv"), ("All files", "*.*")],
    )
    if path:
        source_var.set(path)


def start_monitor():
    src_str = source_var.get().strip()
    if src_str == "" or src_str == "0":
        source = 0
    else:
        source = src_str  # treat as video path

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

    root.destroy()
    run_video_monitor(
        source=source,
        safe_capacity=safe_capacity,
        min_blob_area=min_blob_area,
        motion_calm=motion_calm,
        motion_panic=motion_panic,
    )


root = tk.Tk()
root.title("Crowd Monitor Settings")

tk.Label(root, text="Video source (0 = webcam, or choose/enter video path):").grid(
    row=0, column=0, sticky="w", padx=5, pady=5
)
source_var = tk.StringVar(value="0")
tk.Entry(root, textvariable=source_var, width=30).grid(row=0, column=1, padx=5, pady=5)
tk.Button(root, text="Browse...", command=browse_video).grid(row=0, column=2, padx=5, pady=5)

tk.Label(root, text="Safe capacity (people):").grid(row=1, column=0, sticky="w", padx=5, pady=5)
capacity_var = tk.StringVar(value=str(SAFE_CAPACITY_DEFAULT))
tk.Entry(root, textvariable=capacity_var, width=10).grid(row=1, column=1, padx=5, pady=5, sticky="w")

tk.Label(root, text="Min blob area (pixels):").grid(row=2, column=0, sticky="w", padx=5, pady=5)
blob_var = tk.StringVar(value=str(MIN_BLOB_AREA_DEFAULT))
tk.Entry(root, textvariable=blob_var, width=10).grid(row=2, column=1, padx=5, pady=5, sticky="w")

tk.Label(root, text="Motion calm threshold:").grid(row=3, column=0, sticky="w", padx=5, pady=5)
motion_calm_var = tk.StringVar(value=str(MOTION_CALM_DEFAULT))
tk.Entry(root, textvariable=motion_calm_var, width=10).grid(row=3, column=1, padx=5, pady=5, sticky="w")

tk.Label(root, text="Motion panic threshold:").grid(row=4, column=0, sticky="w", padx=5, pady=5)
motion_panic_var = tk.StringVar(value=str(MOTION_PANIC_DEFAULT))
tk.Entry(root, textvariable=motion_panic_var, width=10).grid(row=4, column=1, padx=5, pady=5, sticky="w")

tk.Button(root, text="Start Monitor", command=start_monitor).grid(row=5, column=0, columnspan=2, pady=10)

root.mainloop()

