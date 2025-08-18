import os
import cv2
import numpy as np
import matplotlib

matplotlib.use("Agg")  # Non-interactive backend for servers
import matplotlib.pyplot as plt
from scipy.signal import savgol_filter
from typing import List, Optional, Tuple


# --- Configuration ---
CALIBRATION_PERCENTAGES = [0.15, 0.85]
ROI_DETECTION_DURATION_SEC = 5
DEBUG_VISUALIZATION = True


def pixel_to_ml(
    y_pixel: int,
    calibration_points: List[float],
    total_volume: int = 500,
    calib_volume_diff: int = 400,
) -> float:
    pixel_500ml, pixel_100ml = calibration_points
    pixel_range = pixel_100ml - pixel_500ml
    if pixel_range <= 0:
        return 0.0
    relative_pos = (y_pixel - pixel_500ml) / pixel_range
    volume = total_volume - (relative_pos * calib_volume_diff)
    return float(np.clip(volume, 0, 500))


def find_cylinders_automatically(frame: np.ndarray) -> Tuple[Optional[Tuple[int, int, int, int]], Optional[Tuple[int, int, int, int]]]:
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    thresh = cv2.adaptiveThreshold(
        blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2
    )
    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidate_cylinders: List[Tuple[int, int, int, int]] = []
    frame_height, frame_width = frame.shape[:2]
    for c in contours:
        x, y, w, h = cv2.boundingRect(c)
        aspect_ratio = h / float(w) if w > 0 else 0
        area = cv2.contourArea(c)
        if 2.0 < aspect_ratio < 15 and h > frame_height * 0.4 and (frame_width * frame_height * 0.025) < area:
            candidate_cylinders.append((x, y, w, h))
    if len(candidate_cylinders) < 2:
        return None, None
    candidate_cylinders.sort(key=lambda b: b[2] * b[3], reverse=True)
    top_two = candidate_cylinders[:2]
    h1, h2 = top_two[0][3], top_two[1][3]
    if abs(h1 - h2) / max(h1, h2) > 0.25:
        return None, None
    top_two.sort(key=lambda b: b[0])
    return top_two[0], top_two[1]


def find_interface_level(cylinder_roi_img: np.ndarray, calibration_points: List[float]) -> Tuple[Optional[float], Optional[int]]:
    if cylinder_roi_img is None or cylinder_roi_img.size == 0:
        return None, None
    gray = cv2.cvtColor(cylinder_roi_img, cv2.COLOR_BGR2GRAY)
    vertical_profile = np.mean(gray, axis=1)
    h = gray.shape[0]
    clear_zone_end = int(h * 0.1)
    sediment_zone_start = int(h * 0.9)
    if clear_zone_end <= 0 or sediment_zone_start >= h:
        return None, None
    clear_brightness = np.mean(vertical_profile[:clear_zone_end])
    sediment_brightness = np.mean(vertical_profile[sediment_zone_start:])
    if abs(clear_brightness - sediment_brightness) < 15:
        return None, None
    midpoint_brightness = (clear_brightness + sediment_brightness) / 2
    search_zone = vertical_profile[clear_zone_end:sediment_zone_start]
    abs_diff = np.abs(search_zone - midpoint_brightness)
    interface_y_relative = int(np.argmin(abs_diff)) + clear_zone_end
    interface_level_ml = pixel_to_ml(interface_y_relative, calibration_points)
    return interface_level_ml, interface_y_relative


def analyze_video(
    video_path: str,
    start_time_sec: float,
    debug_filename: str,
    output_video_path: str,
):
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"Error: Could not open video {video_path}")
        return None
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    video_writer = cv2.VideoWriter(output_video_path, fourcc, fps, (frame_width, frame_height))
    time_data: List[float] = []
    level_left_data: List[float] = []
    level_right_data: List[float] = []
    rois_found = False
    roi_left = None
    roi_right = None
    calib_relative_left = None
    calib_relative_right = None
    min_level_left = 500.0
    min_level_right = 500.0
    min_y_left = None
    min_y_right = None
    frame_count = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        current_time_sec = frame_count / fps
        if not rois_found and start_time_sec <= current_time_sec < (start_time_sec + ROI_DETECTION_DURATION_SEC):
            roi_left, roi_right = find_cylinders_automatically(frame)
            if roi_left is not None and roi_right is not None:
                rois_found = True
                print(f"[{video_path}] Found left cylinder at: {roi_left}")
                print(f"[{video_path}] Found right cylinder at: {roi_right}")
                _, _, _, lh = roi_left
                calib_relative_left = [lh * p for p in CALIBRATION_PERCENTAGES]
                _, _, _, rh = roi_right
                calib_relative_right = [rh * p for p in CALIBRATION_PERCENTAGES]
                if DEBUG_VISUALIZATION:
                    debug_frame = frame.copy()
                    x, y, w, h = roi_left
                    cv2.rectangle(debug_frame, (x, y), (x + w, y + h), (0, 255, 0), 3)
                    x, y, w, h = roi_right
                    cv2.rectangle(debug_frame, (x, y), (x + w, y + h), (0, 0, 255), 3)
                    cv2.imwrite(debug_filename, debug_frame)
                    print(f"Saved debug visualization to {debug_filename}")
        if not rois_found or current_time_sec < start_time_sec:
            frame_count += 1
            video_writer.write(frame)
            continue
        lx, ly, lw, lh = roi_left
        rx, ry, rw, rh = roi_right
        roi_left_img = frame[ly : ly + lh, lx : lx + lw]
        roi_right_img = frame[ry : ry + rh, rx : rx + rw]
        level_ml_left, y_left = find_interface_level(roi_left_img, calib_relative_left)
        level_ml_right, y_right = find_interface_level(roi_right_img, calib_relative_right)
        if level_ml_left is not None and level_ml_left < min_level_left:
            min_level_left = level_ml_left
            min_y_left = y_left
        if level_ml_right is not None and level_ml_right < min_level_right:
            min_level_right = level_ml_right
            min_y_right = y_right
        current_level_left = min_level_left
        current_level_right = min_level_right
        time_data.append(current_time_sec - start_time_sec)
        level_left_data.append(float(current_level_left))
        level_right_data.append(float(current_level_right))
        cv2.rectangle(frame, (lx, ly), (lx + lw, ly + lh), (0, 255, 0), 2)
        cv2.rectangle(frame, (rx, ry), (rx + rw, ry + rh), (0, 0, 255), 2)
        if min_y_left is not None:
            cv2.line(frame, (lx, ly + min_y_left), (lx + lw, ly + min_y_left), (0, 255, 255), 2)
            cv2.putText(frame, f"{current_level_left:.1f} ml", (lx + 5, ly + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        if min_y_right is not None:
            cv2.line(frame, (rx, ry + min_y_right), (rx + rw, ry + min_y_right), (255, 0, 255), 2)
            cv2.putText(frame, f"{current_level_right:.1f} ml", (rx + 5, ry + 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 255), 2)
        video_writer.write(frame)
        frame_count += 1
    cap.release()
    video_writer.release()
    print(f"Certification video saved to {output_video_path}")
    if not rois_found:
        print(f"Error: Could not automatically detect two cylinders in {video_path}.")
        return None
    return time_data, level_left_data, level_right_data


def plot_results(
    time_values: List[float],
    level_left: List[float],
    level_right: List[float],
    title: str,
    left_label: str,
    right_label: str,
    output_filename: str,
) -> None:
    plt.figure(figsize=(12, 7))
    if len(time_values) >= 7:
        window_length = min(51, len(time_values) - 1 if len(time_values) % 2 == 0 else len(time_values) - 2)
        if window_length < 5:
            window_length = 5
        if window_length % 2 == 0:
            window_length += 1
        level_left_smooth = savgol_filter(level_left, window_length, 3)
        level_right_smooth = savgol_filter(level_right, window_length, 3)
    else:
        level_left_smooth, level_right_smooth = level_left, level_right
    plt.plot(time_values, level_left, color="lightblue", alpha=0.4)
    plt.plot(time_values, level_right, color="lightcoral", alpha=0.4)
    plt.plot(time_values, level_left_smooth, label=f"{left_label} (Smoothed)", color="blue")
    plt.plot(time_values, level_right_smooth, label=f"{right_label} (Smoothed)", color="red")
    plt.title(title, fontsize=16)
    plt.xlabel("Time (seconds)", fontsize=12)
    plt.ylabel("Interface Level (ml)", fontsize=12)
    plt.grid(True, which="both", linestyle="--", linewidth=0.5)
    plt.legend()
    plt.gca().invert_yaxis()
    plt.ylim(510, 0)
    plt.xlim(0, max(time_values) if time_values else 1)
    os.makedirs(os.path.dirname(output_filename), exist_ok=True)
    plt.savefig(output_filename)
    plt.close()
    print(f"Plot saved to {output_filename}")


def run_analysis_on_video(
    video_path: str,
    start_time: float,
    left_label: str,
    right_label: str,
    output_base_dir: str,
    job_name: str,
):
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Video file not found at {video_path}")
    output_dir = os.path.join(output_base_dir, job_name)
    os.makedirs(output_dir, exist_ok=True)
    output_graph_filename = os.path.join(output_dir, f"{job_name}_graph.png")
    output_debug_filename = os.path.join(output_dir, f"{job_name}_roi_detection.png")
    output_video_filename = os.path.join(output_dir, f"{job_name}_analysis_video.mp4")
    print(f"Processing {video_path}...")
    video_data = analyze_video(
        video_path,
        start_time,
        output_debug_filename,
        output_video_filename,
    )
    if not video_data:
        return None
    time_values, level_left_vals, level_right_vals = video_data
    plot_results(
        time_values,
        level_left_vals,
        level_right_vals,
        title=f"Flocculant Performance: {os.path.basename(video_path)}",
        left_label=left_label,
        right_label=right_label,
        output_filename=output_graph_filename,
    )
    return {
        "time": time_values,
        "level_left": list(map(float, level_left_vals)),
        "level_right": list(map(float, level_right_vals)),
        "debug_image_path": output_debug_filename,
        "analysis_video_path": output_video_filename,
        "graph_path": output_graph_filename,
        "output_dir": output_dir,
    }

