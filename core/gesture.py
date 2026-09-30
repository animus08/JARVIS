"""
JARVIS AI System - Hand Gesture Engine (Tasks API version)
Uses OpenCV + MediaPipe Tasks API to detect hand gestures via webcam.
Streams camera feed and skeleton data to the UI via WebSocket.
Compatible with Python 3.13.
"""

import cv2
import base64
import time
import os
import urllib.request
import threading
import asyncio
import math
import ctypes
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


class OneEuroFilter:
    """1-Euro Filter for ultra-smooth, low-latency signal filtering.
    Adapts smoothing based on movement speed: heavy smoothing when still, light when moving fast."""

    def __init__(self, min_cutoff=1.0, beta=0.007, d_cutoff=1.0):
        self.min_cutoff = min_cutoff
        self.beta = beta
        self.d_cutoff = d_cutoff
        self.x_prev = None
        self.dx_prev = 0.0
        self.t_prev = None

    def _alpha(self, t_e, cutoff):
        r = 2 * math.pi * cutoff * t_e
        return r / (r + 1)

    def filter(self, x, t):
        if self.t_prev is None:
            self.x_prev = x
            self.t_prev = t
            return x
        t_e = t - self.t_prev
        if t_e <= 0:
            return self.x_prev
        # Derivative estimation
        a_d = self._alpha(t_e, self.d_cutoff)
        dx = (x - self.x_prev) / t_e
        dx_hat = a_d * dx + (1 - a_d) * self.dx_prev
        # Adaptive cutoff
        cutoff = self.min_cutoff + self.beta * abs(dx_hat)
        a = self._alpha(t_e, cutoff)
        x_hat = a * x + (1 - a) * self.x_prev
        # Store state
        self.x_prev = x_hat
        self.dx_prev = dx_hat
        self.t_prev = t
        return x_hat


class GestureEngine:
    """Hand gesture recognition engine with webcam capture and skeleton tracking using Tasks API."""

    def __init__(self, ws_manager):
        self.ws_manager = ws_manager
        self.is_running = False
        self.last_gesture = None
        self.gesture_cooldown = 0.5  # seconds between gesture events
        self.last_gesture_time = 0
        self.loop = None
        self.detector = None
        self._frame_sending = False
        self._skel_sending = False

        # Virtual mouse control state
        self._mouse_active = False
        self._mouse_filter_x = OneEuroFilter(min_cutoff=1.5, beta=0.1)
        self._mouse_filter_y = OneEuroFilter(min_cutoff=1.5, beta=0.1)
        self._mouse_left_down = False
        self._mouse_right_down = False
        self._click_start_time = 0
        self._last_right_click_time = 0
        self._scroll_prev_y = None
        self._mouse_last_x = 960
        self._mouse_last_y = 540
        self._screen_w, self._screen_h = 1920, 1080
        try:
            user32 = ctypes.windll.user32
            self._screen_w = user32.GetSystemMetrics(0)
            self._screen_h = user32.GetSystemMetrics(1)
            self._mouse_last_x = self._screen_w // 2
            self._mouse_last_y = self._screen_h // 2
            print(f"[GESTURE] Screen resolution detected: {self._screen_w}x{self._screen_h}")
        except Exception:
            pass

        # Wrist position history for swipe speed tracking
        self.wrist_history = []

        # Hand skeleton connections
        self.connections = [
            (0, 1), (1, 2), (2, 3), (3, 4),        # thumb
            (0, 5), (5, 6), (6, 7), (7, 8),        # index
            (5, 9), (9, 10), (10, 11), (11, 12),    # middle
            (9, 13), (13, 14), (14, 15), (15, 16),  # ring
            (13, 17), (17, 18), (18, 19), (19, 20), # pinky
            (0, 17)                                 # palm
        ]

    def _init_detector(self):
        """Download model and initialize HandLandmarker."""
        if self.detector:
            try:
                self.detector.close()
            except Exception:
                pass
            self.detector = None

        model_dir = os.path.dirname(os.path.abspath(__file__))
        model_path = os.path.join(model_dir, "hand_landmarker.task")

        if not os.path.exists(model_path):
            print("[GESTURE] Downloading hand_landmarker.task model...")
            url = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
            try:
                urllib.request.urlretrieve(url, model_path)
                print("[GESTURE] Download complete!")
            except Exception as e:
                print(f"[GESTURE] ERROR downloading model: {e}")
                return False

        try:
            base_options = python.BaseOptions(model_asset_path=model_path)
            options = vision.HandLandmarkerOptions(
                base_options=base_options,
                running_mode=vision.RunningMode.IMAGE,
                num_hands=1,
                min_hand_detection_confidence=0.75,
                min_hand_presence_confidence=0.70,
                min_tracking_confidence=0.70
            )
            self.detector = vision.HandLandmarker.create_from_options(options)
            print("[GESTURE] MediaPipe HandLandmarker Tasks API initialized successfully")
            return True
        except Exception as e:
            print(f"[GESTURE] ERROR initializing HandLandmarker: {e}")
            return False

    def start(self):
        """Start the gesture engine in a background daemon thread."""
        self.is_running = True
        try:
            self.loop = asyncio.get_running_loop()
        except RuntimeError:
            self.loop = asyncio.get_event_loop()

        thread = threading.Thread(target=self._capture_loop, daemon=True)
        thread.start()
        print("[GESTURE] Gesture Engine ACTIVE -- camera starting...")

    def _is_valid_hand(self, landmarks, detection_result=None):
        """
        Multi-layer filter to ensure detection is a real human hand and not a face, mouth, or artifact:
        1. MediaPipe handedness confidence check (score >= 0.72)
        2. Bounding box area >= 1.6% of frame
        3. Anatomical palm span: distance between wrist (lm[0]) and middle MCP knuckle (lm[9]) >= 0.055
        4. Anatomical hand span: max distance between wrist (lm[0]) and any fingertip >= 0.09
        """
        # 1. MediaPipe classification confidence (handedness)
        if detection_result and hasattr(detection_result, 'handedness') and detection_result.handedness:
            try:
                score = detection_result.handedness[0][0].score
                if score < 0.72:
                    return False
            except (IndexError, AttributeError):
                pass

        # 2. Bounding box area check
        xs = [lm.x for lm in landmarks]
        ys = [lm.y for lm in landmarks]
        bbox_w = max(xs) - min(xs)
        bbox_h = max(ys) - min(ys)
        area = bbox_w * bbox_h
        if area < 0.016:
            return False

        # 3. Anatomical Palm Span (Wrist lm[0] to Middle MCP knuckle lm[9])
        # On a face, landmarks are squished onto lips/chin with tiny palm length (< 0.045)
        # On a real hand, palm length is always >= 0.055 even at distance
        wrist = landmarks[0]
        middle_mcp = landmarks[9]
        palm_len = math.hypot(middle_mcp.x - wrist.x, middle_mcp.y - wrist.y)
        if palm_len < 0.055:
            return False

        # 4. Anatomical Hand Span (Wrist to farthest fingertip)
        # Falsely detected faces have fingers collapsed into an unnatural tiny cluster (< 0.08)
        tips = [4, 8, 12, 16, 20]
        max_reach = max(math.hypot(landmarks[t].x - wrist.x, landmarks[t].y - wrist.y) for t in tips)
        if max_reach < 0.09:
            return False

        return True

    def _draw_skeleton_on_frame(self, frame, landmarks):
        """Draw hand skeleton connections and points using OpenCV."""
        h, w, _ = frame.shape
        # Connections (Cyan)
        for start_idx, end_idx in self.connections:
            pt1 = (int(landmarks[start_idx].x * w), int(landmarks[start_idx].y * h))
            pt2 = (int(landmarks[end_idx].x * w), int(landmarks[end_idx].y * h))
            cv2.line(frame, pt1, pt2, (255, 255, 0), 2)  # BGR Cyan

        # Landmark points
        for i, lm in enumerate(landmarks):
            pt = (int(lm.x * w), int(lm.y * h))
            color = (0, 102, 255) if i in [4, 8, 12, 16, 20] else (255, 255, 0)
            cv2.circle(frame, pt, 4 if i in [0, 4, 8, 12, 16, 20] else 2, color, -1)

    def _capture_loop(self):
        """Main camera capture and gesture detection loop."""
        if not self._init_detector():
            print("[GESTURE] Failed to initialize detector. Thread exiting.")
            self.is_running = False
            return

        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("[GESTURE] ERROR: Could not open camera")
            self.is_running = False
            return

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        print("[GESTURE] Camera opened successfully")

        frame_interval = 1.0 / 15  # ~15 fps smooth tracking (prevents WS buffer saturation)
        last_frame_time = 0
        self.smoothed_coords = None
        alpha = 0.35  # EMA smoothing factor

        while self.is_running:
            ret, frame = cap.read()
            if not ret:
                continue

            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

            # Perform detection safely
            detection_result = None
            try:
                if self.detector:
                    detection_result = self.detector.detect(mp_image)
                else:
                    self._init_detector()
            except Exception as e:
                print(f"[GESTURE] MediaPipe detection warning: {e}. Re-initializing detector in 1s...")
                if self.detector:
                    try:
                        self.detector.close()
                    except Exception:
                        pass
                    self.detector = None
                time.sleep(1.0)

            current_time = time.time()

            if detection_result and detection_result.hand_landmarks:
                landmarks = detection_result.hand_landmarks[0]
                if self._is_valid_hand(landmarks, detection_result):
                    # Draw skeleton directly on frame (visible in UI stream)
                    self._draw_skeleton_on_frame(frame, landmarks)

                    # Classify hand gesture
                    gesture = self._classify_gesture(landmarks)

                    # Send smoothed skeleton landmarks to UI
                    self._send_skeleton(landmarks, alpha=alpha)

                    # Mouse control: handle separately from UI gestures
                    mouse_gestures = ("mouse_move", "mouse_click", "mouse_right_click", "mouse_scroll")
                    if gesture in mouse_gestures:
                        self._handle_mouse_control(landmarks, gesture, current_time)
                        if not self._mouse_active:
                            self._mouse_active = True
                            print("[GESTURE] Mouse mode ACTIVATED")
                        self.last_gesture = gesture
                    else:
                        if self._mouse_active:
                            self._mouse_active = False
                            self._release_all_buttons()
                            self._mouse_filter_x = OneEuroFilter(min_cutoff=1.5, beta=0.1)
                            self._mouse_filter_y = OneEuroFilter(min_cutoff=1.5, beta=0.1)
                            self._scroll_prev_y = None
                            print("[GESTURE] Mouse mode DEACTIVATED")
                        # Gesture cooldown gating (simple for state changes)
                        if (
                            gesture != "idle"
                            and gesture != self.last_gesture
                            and current_time - self.last_gesture_time > self.gesture_cooldown
                        ):
                            self._send_gesture_event(gesture)
                            self.last_gesture = gesture
                            self.last_gesture_time = current_time
                        elif gesture == "idle":
                            self.last_gesture = None
                else:
                    if self._mouse_active:
                        self._mouse_active = False
                        self._release_all_buttons()
                        self._mouse_filter_x = OneEuroFilter(min_cutoff=1.5, beta=0.1)
                        self._mouse_filter_y = OneEuroFilter(min_cutoff=1.5, beta=0.1)
                        self._scroll_prev_y = None
                        print("[GESTURE] Mouse mode DEACTIVATED (hand rejected / not hand)")
                    if self.smoothed_coords is not None:
                        self.smoothed_coords = None
                        if self.loop and self.ws_manager and self.ws_manager.connections:
                            if not self._skel_sending:
                                self._skel_sending = True
                                async def send_clear_skel2():
                                    try:
                                        await self.ws_manager.broadcast({"type": "gesture_skeleton", "landmarks": []})
                                    finally:
                                        self._skel_sending = False
                                asyncio.run_coroutine_threadsafe(send_clear_skel2(), self.loop)
                    self.last_gesture = None
            else:
                if self._mouse_active:
                    self._mouse_active = False
                    self._release_all_buttons()
                    self._mouse_filter_x = OneEuroFilter(min_cutoff=1.5, beta=0.1)
                    self._mouse_filter_y = OneEuroFilter(min_cutoff=1.5, beta=0.1)
                    self._scroll_prev_y = None
                    print("[GESTURE] Mouse mode DEACTIVATED (no detection)")
                if self.smoothed_coords is not None:
                    self.smoothed_coords = None
                    if self.loop and self.ws_manager and self.ws_manager.connections:
                        if not self._skel_sending:
                            self._skel_sending = True
                            async def send_clear_skel():
                                try:
                                    await self.ws_manager.broadcast({"type": "gesture_skeleton", "landmarks": []})
                                finally:
                                    self._skel_sending = False
                            asyncio.run_coroutine_threadsafe(send_clear_skel(), self.loop)
                self.last_gesture = None

            # Stream base64 camera frame only when UI clients are connected
            if current_time - last_frame_time >= frame_interval:
                if self.loop and self.ws_manager and self.ws_manager.connections:
                    if not self._frame_sending:
                        small = cv2.resize(frame, (320, 240))
                        _, buffer = cv2.imencode(
                            ".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 50]
                        )
                        b64 = base64.b64encode(buffer).decode("utf-8")
                        
                        self._frame_sending = True
                        async def send_frame():
                            try:
                                await self.ws_manager.broadcast({"type": "camera_frame", "frame": b64})
                            finally:
                                self._frame_sending = False
                        
                        asyncio.run_coroutine_threadsafe(send_frame(), self.loop)
                last_frame_time = current_time

            time.sleep(0.01)

        cap.release()
        print("[GESTURE] Camera released")

    def _classify_gesture(self, landmarks):
        """Classify hand gesture based on finger extension states.
        
        Option 2 Scheme (Enhanced):
        - Open Palm (>= 4 fingers up): Mouse Move
        - Fist / Soft Curl (Index, Middle, Ring, Pinky folded): Mouse Left Click / Drag
        - V-Sign (Index + Middle up, Ring + Pinky folded): Mouse Right Click
        - Pointing Index (Index up alone): Mouse Scroll
        """
        tips = [4, 8, 12, 16, 20]
        pips = [3, 6, 10, 14, 18]

        fingers_up = []

        # Thumb (lateral movement check)
        if landmarks[tips[0]].x > landmarks[pips[0]].x:
            fingers_up.append(True)
        else:
            fingers_up.append(False)

        # Index, Middle, Ring, Pinky
        for i in range(1, 5):
            if landmarks[tips[i]].y < landmarks[pips[i]].y:
                fingers_up.append(True)
            else:
                fingers_up.append(False)

        count = sum(fingers_up)
        four_fingers_down = (not fingers_up[1] and not fingers_up[2]
                             and not fingers_up[3] and not fingers_up[4])

        # --- MOUSE MODE GESTURES ---

        # 1. Open Palm (at least 4 fingers extended): Move Mouse
        if count >= 4:
            return "mouse_move"

        # 2. Fist / Soft Curl (all 4 main fingers folded down): Left Click / Drag
        if four_fingers_down:
            return "mouse_click"

        # 3. V-Sign (Index + Middle up, Ring + Pinky down): Right Click
        is_v_sign = (fingers_up[1] and fingers_up[2]
                     and not fingers_up[3] and not fingers_up[4])
        if is_v_sign:
            return "mouse_right_click"

        # 4. Pointing Index (Index only up): Scroll
        is_index_only = (fingers_up[1] and not fingers_up[2]
                        and not fingers_up[3] and not fingers_up[4])
        if is_index_only:
            return "mouse_scroll"

        # --- UI FALLBACK GESTURES ---
        if count == 0:
            return "fist"
        elif count >= 4:
            return "open_palm"
        else:
            return "idle"

    def _send_skeleton(self, landmarks, alpha=0.35):
        """Send hand skeleton points directly to UI with EMA smoothing."""
        raw = [[lm.x, lm.y] for lm in landmarks]
        if self.smoothed_coords is None or len(self.smoothed_coords) != len(raw):
            self.smoothed_coords = raw
        else:
            self.smoothed_coords = [
                [
                    alpha * raw[i][0] + (1 - alpha) * self.smoothed_coords[i][0],
                    alpha * raw[i][1] + (1 - alpha) * self.smoothed_coords[i][1]
                ]
                for i in range(len(raw))
            ]
        coords = [[round(pt[0], 4), round(pt[1], 4)] for pt in self.smoothed_coords]
        if self.loop and self.ws_manager and self.ws_manager.connections:
            if not self._skel_sending:
                self._skel_sending = True
                async def send_skel():
                    try:
                        await self.ws_manager.broadcast({"type": "gesture_skeleton", "landmarks": coords})
                    finally:
                        self._skel_sending = False
                asyncio.run_coroutine_threadsafe(send_skel(), self.loop)

    def _release_all_buttons(self):
        """Release any held mouse buttons (cleanup on mode exit)."""
        try:
            if self._mouse_left_down:
                ctypes.windll.user32.mouse_event(0x0004, 0, 0, 0, 0)  # LEFTUP
                self._mouse_left_down = False
            if self._mouse_right_down:
                ctypes.windll.user32.mouse_event(0x0010, 0, 0, 0, 0)  # RIGHTUP
                self._mouse_right_down = False
        except Exception:
            pass

    def _handle_mouse_control(self, landmarks, gesture, current_time):
        """Full virtual mouse based on Option 2:
        - Open Palm = Move Cursor (tracked via stable middle MCP landmark)
        - Fist / Soft Squeeze = Left Click (position frozen) / Drag (>300ms)
        - V-Sign = Right Click (position frozen)
        - Index Finger = Vertical Scroll
        """
        # Landmark 9 (Middle MCP) is the center of the hand palm - rock-solid stability!
        palm_center = landmarks[9]
        index_tip = landmarks[8]

        # ── SCROLL MODE (Index Finger Only) ──────────────────────
        if gesture == "mouse_scroll":
            if self._scroll_prev_y is not None:
                delta_y = index_tip.y - self._scroll_prev_y
                if abs(delta_y) > 0.006:
                    # Positive delta = hand moving down = scroll down (negative wheel)
                    scroll_amount = int(-delta_y * 900)
                    try:
                        ctypes.windll.user32.mouse_event(0x0800, 0, 0, scroll_amount, 0)
                    except Exception:
                        pass
            self._scroll_prev_y = index_tip.y
            self._release_all_buttons()
            return

        self._scroll_prev_y = None  # Reset scroll tracking

        # ── RIGHT CLICK (V-Sign) ─────────────────────────────────
        if gesture == "mouse_right_click":
            # Release any left click
            if self._mouse_left_down:
                try:
                    ctypes.windll.user32.mouse_event(0x0004, 0, 0, 0, 0)
                except Exception:
                    pass
                self._mouse_left_down = False

            if current_time - self._last_right_click_time > 0.4:
                try:
                    # Right click at frozen position
                    ctypes.windll.user32.mouse_event(0x0008, 0, 0, 0, 0)  # RIGHTDOWN
                    ctypes.windll.user32.mouse_event(0x0010, 0, 0, 0, 0)  # RIGHTUP
                    self._last_right_click_time = current_time
                    print(f"[GESTURE] Mouse RIGHT CLICK at ({self._mouse_last_x}, {self._mouse_last_y})")
                except Exception:
                    pass
            return

        # ── CURSOR POSITION CALCULATION (Filtered Palm Center) ───
        ZONE_L, ZONE_R = 0.18, 0.82
        ZONE_T, ZONE_B = 0.18, 0.82

        raw_x = max(ZONE_L, min(ZONE_R, palm_center.x))
        raw_y = max(ZONE_T, min(ZONE_B, palm_center.y))
        norm_x = (raw_x - ZONE_L) / (ZONE_R - ZONE_L)
        norm_y = (raw_y - ZONE_T) / (ZONE_B - ZONE_T)

        fx = self._mouse_filter_x.filter(norm_x, current_time)
        fy = self._mouse_filter_y.filter(norm_y, current_time)

        sx = max(0, min(self._screen_w - 1, int(fx * self._screen_w)))
        sy = max(0, min(self._screen_h - 1, int(fy * self._screen_h)))

        # ── MOVE (Open Palm) ─────────────────────────────────────
        if gesture == "mouse_move":
            # If left mouse button was down (click/drag), release it when palm opens
            if self._mouse_left_down:
                try:
                    ctypes.windll.user32.mouse_event(0x0004, 0, 0, 0, 0)  # LEFTUP
                except Exception:
                    pass
                self._mouse_left_down = False
                print("[GESTURE] Mouse LEFT UP (released)")

            try:
                ctypes.windll.user32.SetCursorPos(sx, sy)
            except Exception:
                pass
            self._mouse_last_x = sx
            self._mouse_last_y = sy

        # ── LEFT CLICK / DRAG (Fist / Soft Curl) ───────────────
        elif gesture == "mouse_click":
            if not self._mouse_left_down:
                # First frame of Fist: FREEZE cursor position, press button down
                self._mouse_left_down = True
                self._click_start_time = current_time
                try:
                    ctypes.windll.user32.mouse_event(0x0002, 0, 0, 0, 0)  # LEFTDOWN
                except Exception:
                    pass
                print(f"[GESTURE] Mouse LEFT DOWN (Position Frozen at {self._mouse_last_x}, {self._mouse_last_y})")
            else:
                # Held Fist: after 300ms, enable Drag Mode (cursor unfreezes and follows palm)
                if current_time - self._click_start_time > 0.30:
                    try:
                        ctypes.windll.user32.SetCursorPos(sx, sy)
                    except Exception:
                        pass
                    self._mouse_last_x = sx
                    self._mouse_last_y = sy
                # else: cursor stays frozen (precise click)

    def _send_gesture_event(self, gesture):
        """Map gesture to UI action and broadcast."""
        action_map = {
            "open_palm": "expand_all",
            "fist": "collapse_all",
            "pinch": "select_nearest",
            "swipe_left": "prev_view",
            "swipe_right": "next_view",
        }
        action = action_map.get(gesture, "none")
        print(f"[GESTURE] Detected: {gesture} -> {action}")

        if self.loop:
            asyncio.run_coroutine_threadsafe(
                self.ws_manager.broadcast(
                    {
                        "type": "gesture_event",
                        "gesture": gesture,
                        "ui_action": action,
                    }
                ),
                self.loop,
            )

    def stop(self):
        """Stop the engine, release camera, and close MediaPipe detector."""
        self.is_running = False
        # Close MediaPipe native detector to prevent thread pool leaks
        if self.detector:
            try:
                self.detector.close()
            except Exception:
                pass
            self.detector = None
        # Clear skeleton from UI
        self.smoothed_coords = None
        if self.loop and self.ws_manager and self.ws_manager.connections:
            try:
                asyncio.run_coroutine_threadsafe(
                    self.ws_manager.broadcast({"type": "gesture_skeleton", "landmarks": []}),
                    self.loop,
                )
            except Exception:
                pass
        print("[GESTURE] Gesture Engine stopped")
