import cv2
import numpy as np
import time


SAFE_CAPACITY_DEFAULT = 30       # Estimated safe capacity (people) in this camera view
MIN_BLOB_AREA_DEFAULT = 500      # Area of a contour (pixels) to be considered a person-sized blob
MOTION_CALM_DEFAULT = 0.8        # Motion thresholds for behavior classification
MOTION_PANIC_DEFAULT = 2.0
THEFT_MOTION_THRESHOLD = 2.5     # Motion level inside ROI to flag theft-like behaviour


def analyze_frame(
    frame,
    back_sub,
    prev_gray,
    min_blob_area=MIN_BLOB_AREA_DEFAULT,
    capacity=SAFE_CAPACITY_DEFAULT,
    motion_calm=MOTION_CALM_DEFAULT,
    motion_panic=MOTION_PANIC_DEFAULT,
):
    """Return people_count, motion_level, behavior_label, crowd_risk, density_ratio, theft_flag, prev_gray."""
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # Background subtraction to get moving foreground
    fgmask = back_sub.apply(gray)
    _, fgmask = cv2.threshold(fgmask, 200, 255, cv2.THRESH_BINARY)
    fgmask = cv2.morphologyEx(fgmask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    fgmask = cv2.morphologyEx(fgmask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))

    # Approximate "people" by moving blobs
    contours, _ = cv2.findContours(
        fgmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    people_count = 0
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_blob_area:
            continue
        people_count += 1
        x, y, w, h = cv2.boundingRect(cnt)
        cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

    # Motion estimation with optical flow (if we have previous frame)
    motion_level = 0.0
    motion_roi_level = 0.0
    if prev_gray is not None:
        flow = cv2.calcOpticalFlowFarneback(
            prev_gray,
            gray,
            None,
            0.5,
            3,
            15,
            3,
            5,
            1.2,
            0,
        )
        mag, _ = cv2.cartToPolar(flow[..., 0], flow[..., 1])
        # Average motion magnitude over foreground
        if np.any(fgmask > 0):
            motion_level = float(np.mean(mag[fgmask > 0]))

        # Define a "valuable items" ROI (bottom-center of the frame)
        h, w = gray.shape
        roi_y1 = int(h * 0.5)
        roi_y2 = h
        roi_x1 = int(w * 0.3)
        roi_x2 = int(w * 0.7)
        roi_mask = np.zeros_like(fgmask, dtype=np.uint8)
        roi_mask[roi_y1:roi_y2, roi_x1:roi_x2] = 1
        roi_fg = (fgmask > 0) & (roi_mask > 0)
        if np.any(roi_fg):
            motion_roi_level = float(np.mean(mag[roi_fg]))
        # Visualize ROI
        cv2.rectangle(frame, (roi_x1, roi_y1), (roi_x2, roi_y2), (255, 0, 0), 2)

    prev_gray = gray

    # Simple behavior classification from motion
    if motion_level < motion_calm:
        behavior = "Calm"
    elif motion_level < motion_panic:
        behavior = "Active"
    else:
        behavior = "Panic-like"

    # "Stampede-like" risk: high density (vs capacity) + high motion
    density_ratio = people_count / capacity if capacity > 0 else 0.0
    if density_ratio >= 1.0 and motion_level >= motion_panic:
        crowd_risk = "STAMPede RISK"
    elif density_ratio >= 1.0:
        crowd_risk = "High density"
    else:
        crowd_risk = "Normal"

    # Simple theft-like behaviour: few people but strong motion in ROI
    theft_flag = False
    if people_count <= 5 and motion_roi_level >= THEFT_MOTION_THRESHOLD:
        theft_flag = True

    return people_count, motion_level, behavior, crowd_risk, density_ratio, theft_flag, prev_gray


def run_video_monitor(
    source=0,
    safe_capacity=SAFE_CAPACITY_DEFAULT,
    min_blob_area=MIN_BLOB_AREA_DEFAULT,
    motion_calm=MOTION_CALM_DEFAULT,
    motion_panic=MOTION_PANIC_DEFAULT,
    window_name="Crowd Monitor",
):
    """
    Live crowd monitor.

    source:
        - 0 (default): webcam
        - path/to/video.mp4: video file
    """
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        print("Could not open video source:", source)
        return

    back_sub = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=50, detectShadows=True)
    prev_gray = None

    fps_last_time = time.time()
    frame_count = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_count += 1
        now = time.time()
        if now - fps_last_time >= 1.0:
            fps = frame_count / (now - fps_last_time)
            fps_last_time = now
            frame_count = 0
        else:
            fps = 0.0

        people_count, motion_level, behavior, crowd_risk, density_ratio, theft_flag, prev_gray = analyze_frame(
            frame,
            back_sub,
            prev_gray,
            min_blob_area=min_blob_area,
            capacity=safe_capacity,
            motion_calm=motion_calm,
            motion_panic=motion_panic,
        )

        # Overlay info
        h, w, _ = frame.shape
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 90), (0, 0, 0), thickness=-1)
        alpha = 0.4
        frame = cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0)

        y = 20
        cv2.putText(
            frame,
            f"People (approx): {people_count} / {safe_capacity}",
            (10, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2,
        )
        y += 25
        cv2.putText(
            frame,
            f"Density: {density_ratio*100:.0f}% of capacity",
            (10, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 200, 255),
            2,
        )
        y += 25
        cv2.putText(
            frame,
            f"Motion level: {motion_level:.2f}",
            (10, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2,
        )
        y += 25
        color = (0, 255, 0) if crowd_risk == "Normal" else (0, 255, 255) if crowd_risk == "High density" else (0, 0, 255)
        cv2.putText(
            frame,
            f"Behavior: {behavior}   Crowd risk: {crowd_risk}",
            (10, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
        )
        y += 25
        theft_text = "Theft-like: YES" if theft_flag else "Theft-like: no"
        theft_color = (0, 0, 255) if theft_flag else (0, 255, 0)
        cv2.putText(
            frame,
            theft_text,
            (10, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            theft_color,
            2,
        )
        if fps > 0:
            cv2.putText(
                frame,
                f"FPS: {fps:.1f}",
                (w - 130, 20),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (200, 200, 200),
                2,
            )

        cv2.imshow(window_name, frame)
        key = cv2.waitKey(1) & 0xFF
        if key == ord("q") or key == 27:
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    # Default: webcam. For a file, change source below, e.g.:
    # run_video_monitor("videos/crowd_scene.mp4")
    run_video_monitor(0)

