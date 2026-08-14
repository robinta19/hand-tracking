"""
Hand Tracking Portal Lens Engine (Enhanced Multi-Gesture AR System)
Provides real-time hand tracking, dimensional portal masking, and rich AR gestures:
1. 👐 2-Hand Portal Frame
2. ✌️👌 Ketapel (Slingshot)
3. 💥 Kamehameha / Energy Plasma Blast
4. 🧙‍♂️ Doctor Strange Eldritch Mandala Shield
5. 🔫 Finger Gun (Pew-Pew Laser)
6. 🤘 Spider-Man Web Shooter
7. 🫰 Finger Heart (Love Portal)
8. 🤏 Pinch Lens (1-Hand Circle)
"""

import cv2
import mediapipe as mp
import numpy as np
import time
import math
import random
from typing import Dict, Any, Tuple, List, Optional


class SlingshotProjectile:
    """Represents an energy projectile fired from the Ketapel / Gun gestures."""
    def __init__(self, start_pos: Tuple[int, int], velocity: Tuple[float, float], color: Tuple[int, int, int], radius: float = 16.0):
        self.x, self.y = float(start_pos[0]), float(start_pos[1])
        self.vx, self.vy = velocity
        self.color = color
        self.radius = radius
        self.life = 1.0  # 1.0 to 0.0
        self.decay = 0.035
        self.trail: List[Tuple[float, float, float]] = []  # (x, y, alpha)
        self.exploded = False
        self.particles: List[Dict[str, Any]] = []

    def update(self) -> bool:
        if not self.exploded:
            self.trail.append((self.x, self.y, self.life))
            if len(self.trail) > 10:
                self.trail.pop(0)
            self.x += self.vx
            self.y += self.vy
            self.radius = max(4.0, self.radius * 0.97)
            self.life -= self.decay
            
            # Check edge bounce or expiry
            if self.x < 15 or self.x > 1265 or self.y < 15 or self.y > 705 or self.life <= 0.15:
                self.explode()
        else:
            # Update explosion particles
            for p in self.particles:
                p["x"] += p["vx"]
                p["y"] += p["vy"]
                p["life"] -= p["decay"]
            self.particles = [p for p in self.particles if p["life"] > 0]
            if not self.particles:
                return False
        return self.life > 0 or len(self.particles) > 0

    def explode(self):
        self.exploded = True
        num_p = random.randint(25, 40)
        for _ in range(num_p):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(3, 14)
            self.particles.append({
                "x": self.x,
                "y": self.y,
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed,
                "radius": random.uniform(3, 8),
                "life": 1.0,
                "decay": random.uniform(0.04, 0.09),
                "color": self.color
            })


class FloatingHeart:
    """Represents a floating neon heart for the Finger Heart gesture."""
    def __init__(self, start_pos: Tuple[int, int]):
        self.x, self.y = float(start_pos[0]), float(start_pos[1])
        self.vx = random.uniform(-1.5, 1.5)
        self.vy = random.uniform(-3.5, -6.0)
        self.scale = random.uniform(0.6, 1.3)
        self.life = 1.0
        self.decay = random.uniform(0.02, 0.04)

    def update(self) -> bool:
        self.x += self.vx
        self.y += self.vy
        self.life -= self.decay
        return self.life > 0


class PortalEngine:
    def __init__(self):
        # MediaPipe Hands Setup
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.55,
            min_tracking_confidence=0.55
        )
        self.mp_draw = mp.solutions.drawing_utils

        # Configuration & State
        self.active_filter = "thermal"  # thermal, xray, matrix, cosmic, neon, pixelate, night_vision, vaporwave, fire, anime
        self.glow_color = (50, 255, 50)  # BGR default neon green
        self.glow_thickness = 4
        self.mirror_mode = True
        self.show_hud = True
        self.show_landmarks = True
        self.portal_alpha = 1.0

        # Smoothing buffer for polygon corners
        self.smooth_poly_pts: Optional[np.ndarray] = None
        self.smooth_factor = 0.45

        # Gestures State Tracking
        # 1. Slingshot (Ketapel)
        self.slingshot_active = False
        self.slingshot_charging = False
        self.slingshot_anchor_left: Optional[Tuple[int, int]] = None
        self.slingshot_anchor_right: Optional[Tuple[int, int]] = None
        self.slingshot_pouch: Optional[Tuple[int, int]] = None
        self.slingshot_pull_dist = 0.0
        self.last_pinch_state = False
        self.projectiles: List[SlingshotProjectile] = []

        # 2. Finger Gun
        self.last_gun_shot_time = 0.0

        # 3. Doctor Strange Shield
        self.mandala_angle = 0.0

        # 4. Kamehameha
        self.kamehameha_charge = 0.0

        # 5. Floating Hearts
        self.hearts: List[FloatingHeart] = []
        self.last_heart_spawn = 0.0

        # Audio Events Queue
        self.audio_event_queue: List[str] = []

        # FPS calculation
        self.prev_time = time.time()
        self.fps = 30.0
        self.frame_count = 0

        # State output for Web UI API
        self.current_state = {
            "fps": 30.0,
            "hands_detected": 0,
            "gesture": "None",
            "active_filter": self.active_filter,
            "portal_active": False,
            "portal_area": 0,
            "slingshot_active": False,
            "slingshot_power": 0,
            "audio_events": []
        }

        # Animation Phases
        self.matrix_phase = 0.0
        self.cosmic_angle = 0.0

    def set_filter(self, filter_name: str):
        valid = ["thermal", "xray", "matrix", "cosmic", "neon", "pixelate", "night_vision", "vaporwave", "fire", "anime"]
        if filter_name.lower() in valid:
            self.active_filter = filter_name.lower()
            self.audio_event_queue.append("mode_switch")

    def set_glow_color(self, hex_or_rgb: str):
        try:
            if hex_or_rgb.startswith("#"):
                hex_val = hex_or_rgb.lstrip("#")
                r = int(hex_val[0:2], 16)
                g = int(hex_val[2:4], 16)
                b = int(hex_val[4:6], 16)
                self.glow_color = (b, g, r)
        except Exception:
            pass

    def _is_finger_extended(self, landmarks, tip_idx: int, pip_idx: int) -> bool:
        wrist = landmarks[0]
        tip = landmarks[tip_idx]
        pip = landmarks[pip_idx]
        dist_tip_wrist = (tip.x - wrist.x)**2 + (tip.y - wrist.y)**2
        dist_pip_wrist = (pip.x - wrist.x)**2 + (pip.y - wrist.y)**2
        return dist_tip_wrist > dist_pip_wrist

    def _is_pinch(self, pt1: Tuple[int, int], pt2: Tuple[int, int], threshold: float = 45.0) -> bool:
        return math.hypot(pt1[0] - pt2[0], pt1[1] - pt2[1]) < threshold

    def _is_peace_gesture(self, landmarks) -> bool:
        idx_ext = self._is_finger_extended(landmarks, 8, 6)
        mid_ext = self._is_finger_extended(landmarks, 12, 10)
        ring_ext = self._is_finger_extended(landmarks, 16, 14)
        pnk_ext = self._is_finger_extended(landmarks, 20, 18)
        return idx_ext and mid_ext and not ring_ext and not pnk_ext

    def _is_rock_spiderman(self, landmarks) -> bool:
        """Index & Pinky extended, Middle & Ring folded down."""
        idx_ext = self._is_finger_extended(landmarks, 8, 6)
        mid_ext = self._is_finger_extended(landmarks, 12, 10)
        ring_ext = self._is_finger_extended(landmarks, 16, 14)
        pnk_ext = self._is_finger_extended(landmarks, 20, 18)
        return idx_ext and pnk_ext and not mid_ext and not ring_ext

    def _is_finger_gun(self, landmarks) -> bool:
        """Index extended, Thumb extended upwards, Middle, Ring, Pinky folded."""
        idx_ext = self._is_finger_extended(landmarks, 8, 6)
        thumb_ext = self._is_finger_extended(landmarks, 4, 2)
        mid_ext = self._is_finger_extended(landmarks, 12, 10)
        ring_ext = self._is_finger_extended(landmarks, 16, 14)
        pnk_ext = self._is_finger_extended(landmarks, 20, 18)
        return idx_ext and thumb_ext and not mid_ext and not ring_ext and not pnk_ext

    def _is_finger_heart(self, landmarks, w: int, h: int) -> bool:
        """Thumb tip and index tip crossed closely with other fingers folded."""
        thumb = (int(landmarks[4].x * w), int(landmarks[4].y * h))
        index = (int(landmarks[8].x * w), int(landmarks[8].y * h))
        dist = math.hypot(thumb[0] - index[0], thumb[1] - index[1])
        mid_ext = self._is_finger_extended(landmarks, 12, 10)
        ring_ext = self._is_finger_extended(landmarks, 16, 14)
        return dist < 35 and not mid_ext and not ring_ext

    def _is_all_fingers_open(self, landmarks) -> bool:
        return (self._is_finger_extended(landmarks, 4, 2) and
                self._is_finger_extended(landmarks, 8, 6) and
                self._is_finger_extended(landmarks, 12, 10) and
                self._is_finger_extended(landmarks, 16, 14) and
                self._is_finger_extended(landmarks, 20, 18))

    def _apply_portal_shader(self, frame: np.ndarray, filter_name: str) -> np.ndarray:
        h, w = frame.shape[:2]

        if filter_name == "thermal":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
            contrasted = clahe.apply(gray)
            thermal = cv2.applyColorMap(contrasted, cv2.COLORMAP_JET)
            return cv2.convertScaleAbs(thermal, alpha=1.15, beta=10)

        elif filter_name == "xray":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            inv = 255 - gray
            lap = cv2.Laplacian(gray, cv2.CV_8U, ksize=3)
            combined = cv2.addWeighted(inv, 0.7, lap, 0.9, 0)
            xray = np.zeros_like(frame)
            xray[:, :, 0] = np.clip(combined * 1.2, 0, 255)
            xray[:, :, 1] = np.clip(combined * 0.95, 0, 255)
            xray[:, :, 2] = np.clip(combined * 0.3, 0, 255)
            return xray

        elif filter_name == "matrix":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 60, 140)
            matrix = np.zeros_like(frame)
            matrix[:, :, 1] = np.clip(gray * 0.7 + edges * 1.5, 0, 255)
            matrix[:, :, 0] = np.clip(gray * 0.15, 0, 255)
            matrix[:, :, 2] = np.clip(gray * 0.1, 0, 255)
            scanline_step = 6
            shift = int(self.matrix_phase * 15) % scanline_step
            matrix[shift::scanline_step, :, :] = (matrix[shift::scanline_step, :, :] * 0.4).astype(np.uint8)
            return matrix

        elif filter_name == "cosmic":
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype(np.float32)
            hsv[:, :, 0] = (hsv[:, :, 0] + 120 + int(self.cosmic_angle * 30)) % 180
            hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.6 + 40, 0, 255)
            hsv[:, :, 2] = np.clip(hsv[:, :, 2] * 1.2, 0, 255)
            cosmic = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
            sparkle_mask = np.random.rand(h, w) > 0.994
            cosmic[sparkle_mask] = (255, 255, 255)
            return cosmic

        elif filter_name == "neon":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 40, 120)
            kernel = np.ones((3, 3), np.uint8)
            dilated = cv2.dilate(edges, kernel, iterations=1)
            neon = np.zeros_like(frame)
            y_indices = np.linspace(0, 1, h)[:, None]
            neon[:, :, 0] = (dilated * (1.0 - y_indices * 0.5)).astype(np.uint8)
            neon[:, :, 1] = (dilated * (y_indices * 0.9)).astype(np.uint8)
            neon[:, :, 2] = (dilated * (1.0 - y_indices * 0.2)).astype(np.uint8)
            return cv2.addWeighted(frame, 0.25, neon, 1.4, 0)

        elif filter_name == "pixelate":
            pixel_size = 14
            small = cv2.resize(frame, (max(1, w // pixel_size), max(1, h // pixel_size)), interpolation=cv2.INTER_LINEAR)
            pixelated = cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)
            return (pixelated // 32) * 32

        elif filter_name == "night_vision":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            nv = np.zeros_like(frame)
            nv[:, :, 1] = np.clip(gray * 1.5 + 30, 0, 255)
            nv[:, :, 0] = np.clip(gray * 0.2, 0, 255)
            nv[:, :, 2] = np.clip(gray * 0.2, 0, 255)
            noise = np.random.normal(0, 18, (h, w)).astype(np.int16)
            nv[:, :, 1] = np.clip(nv[:, :, 1].astype(np.int16) + noise, 0, 255).astype(np.uint8)
            return nv

        elif filter_name == "vaporwave":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
            vapor = np.zeros_like(frame)
            vapor[:, :, 0] = np.clip(gray * 255 * 1.2, 0, 255).astype(np.uint8)
            vapor[:, :, 1] = np.clip(gray * 160, 0, 255).astype(np.uint8)
            vapor[:, :, 2] = np.clip((1.0 - gray) * 255 * 1.1 + gray * 180, 0, 255).astype(np.uint8)
            return vapor

        elif filter_name == "fire":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            fire = cv2.applyColorMap(gray, cv2.COLORMAP_HOT)
            return cv2.convertScaleAbs(fire, alpha=1.3, beta=20)

        elif filter_name == "anime":
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray_blur = cv2.medianBlur(gray, 5)
            edges = cv2.adaptiveThreshold(gray_blur, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 9, 9)
            color = cv2.bilateralFilter(frame, 9, 250, 250)
            return cv2.bitwise_and(color, color, mask=edges)

        return frame

    def _draw_glowing_polygon(self, frame: np.ndarray, pts: np.ndarray, color: Tuple[int, int, int]):
        cv2.polylines(frame, [pts], isClosed=True, color=color, thickness=self.glow_thickness * 3, lineType=cv2.LINE_AA)
        glow_mid = tuple(min(255, int(c * 0.8 + 80)) for c in color)
        cv2.polylines(frame, [pts], isClosed=True, color=glow_mid, thickness=self.glow_thickness + 2, lineType=cv2.LINE_AA)
        cv2.polylines(frame, [pts], isClosed=True, color=(255, 255, 255), thickness=max(1, self.glow_thickness - 2), lineType=cv2.LINE_AA)

        pulse = 1.0 + 0.2 * math.sin(time.time() * 8.0)
        base_radius = int(8 * pulse)
        for pt in pts:
            x, y = int(pt[0]), int(pt[1])
            cv2.circle(frame, (x, y), base_radius + 6, color, thickness=-1, lineType=cv2.LINE_AA)
            cv2.circle(frame, (x, y), base_radius + 2, glow_mid, thickness=-1, lineType=cv2.LINE_AA)
            cv2.circle(frame, (x, y), max(3, base_radius - 3), (255, 255, 255), thickness=-1, lineType=cv2.LINE_AA)

    def _draw_doctor_strange_shield(self, frame: np.ndarray, center: Tuple[int, int], radius: int = 140):
        """Draws Doctor Strange Eldritch Magic Mandala Shield with glowing geometric circles and runes."""
        self.mandala_angle += 0.04
        ang = self.mandala_angle
        cx, cy = center
        gold = (0, 180, 255)  # BGR Glowing orange/gold
        bright_gold = (100, 230, 255)

        # Outer glowing boundary circles
        cv2.circle(frame, (cx, cy), radius, gold, 3, cv2.LINE_AA)
        cv2.circle(frame, (cx, cy), radius - 15, bright_gold, 2, cv2.LINE_AA)
        cv2.circle(frame, (cx, cy), int(radius * 0.45), gold, 2, cv2.LINE_AA)
        cv2.circle(frame, (cx, cy), int(radius * 0.2), (255, 255, 255), -1, cv2.LINE_AA)

        # Rotating Square 1 & Square 2 (8-point star)
        sq_rad = int(radius * 0.75)
        for rot in [ang, ang + math.pi / 4]:
            pts = []
            for i in range(4):
                a = rot + i * (math.pi / 2)
                px = int(cx + sq_rad * math.cos(a))
                py = int(cy + sq_rad * math.sin(a))
                pts.append((px, py))
            cv2.polylines(frame, [np.array(pts, dtype=np.int32)], isClosed=True, color=gold, thickness=2, lineType=cv2.LINE_AA)

        # Rotating 12-point runic sparks on outer ring
        for i in range(12):
            a = -ang * 1.5 + i * (2 * math.pi / 12)
            px = int(cx + (radius - 7) * math.cos(a))
            py = int(cy + (radius - 7) * math.sin(a))
            cv2.circle(frame, (px, py), 4, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(frame, (px, py), 7, gold, 1, cv2.LINE_AA)

    def _draw_kamehameha_blast(self, frame: np.ndarray, center: Tuple[int, int], charge: float):
        """Draws pulsing Kamehameha / Energy Plasma Blast sphere and lightning bolts."""
        cx, cy = center
        rad = int(30 + min(90, charge * 100))
        cyan_glow = (255, 240, 0)  # BGR Cyan

        # Pulsing plasma ball layers
        cv2.circle(frame, (cx, cy), rad + 20, (255, 150, 0), 4, cv2.LINE_AA)
        cv2.circle(frame, (cx, cy), rad + 8, cyan_glow, -1, cv2.LINE_AA)
        cv2.circle(frame, (cx, cy), int(rad * 0.7), (255, 255, 255), -1, cv2.LINE_AA)

        # Lightning arcs
        for _ in range(6):
            start_ang = random.uniform(0, 2 * math.pi)
            lx, ly = cx, cy
            points = [(lx, ly)]
            for step in range(4):
                dist = (rad + 30) * (step + 1) / 4.0
                curr_a = start_ang + random.uniform(-0.5, 0.5)
                nx = int(cx + dist * math.cos(curr_a))
                ny = int(cy + dist * math.sin(curr_a))
                points.append((nx, ny))
            cv2.polylines(frame, [np.array(points, dtype=np.int32)], isClosed=False, color=(255, 255, 255), thickness=2, lineType=cv2.LINE_AA)

    def _draw_heart(self, frame: np.ndarray, x: int, y: int, scale: float, alpha: float):
        """Draws a stylized neon love heart."""
        pts = []
        num_pts = 24
        col = (int(147 * alpha), int(20 * alpha), int(255 * alpha))  # Neon Pink BGR
        for i in range(num_pts):
            t = i * (2 * math.pi / num_pts)
            # Parametric heart equations
            hx = 16 * (math.sin(t)**3)
            hy = -(13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t))
            px = int(x + hx * scale)
            py = int(y + hy * scale)
            pts.append((px, py))
        if pts:
            poly = np.array(pts, dtype=np.int32)
            cv2.fillPoly(frame, [poly], col)
            cv2.polylines(frame, [poly], True, (255, 255, 255), 1, cv2.LINE_AA)

    def _draw_spiderman_web(self, frame: np.ndarray, wrist_pt: Tuple[int, int]):
        """Draws animated neon web lines firing from wrist."""
        wx, wy = wrist_pt
        target = (frame.shape[1] // 2, 100)
        
        # Web strand lines
        cv2.line(frame, (wx, wy), target, (255, 255, 255), 3, cv2.LINE_AA)
        cv2.line(frame, (wx, wy), target, (0, 240, 255), 6, cv2.LINE_AA)
        
        # Cross web ripples
        for i in range(1, 6):
            t = i / 6.0
            mx = int(wx + (target[0] - wx) * t)
            my = int(wy + (target[1] - wy) * t)
            spread = int(25 * math.sin(t * math.pi))
            cv2.line(frame, (mx - spread, my + spread // 2), (mx + spread, my - spread // 2), (255, 255, 255), 2, cv2.LINE_AA)

    def _render_hud(self, frame: np.ndarray, gesture_name: str, portal_active: bool):
        h, w = frame.shape[:2]
        
        # Top Title Header
        title_text = f"PORTAL: {self.active_filter.upper()}"
        font = cv2.FONT_HERSHEY_DUPLEX
        font_scale = 0.95
        thickness = 2
        text_size = cv2.getTextSize(title_text, font, font_scale, thickness)[0]
        text_x = (w - text_size[0]) // 2
        text_y = 52

        cv2.putText(frame, title_text, (text_x, text_y), font, font_scale, (0, 0, 0), thickness + 4, cv2.LINE_AA)
        cv2.putText(frame, title_text, (text_x, text_y), font, font_scale, self.glow_color, thickness, cv2.LINE_AA)
        
        pulse_color = self.glow_color if portal_active else (80, 80, 80)
        cv2.circle(frame, (text_x - 18, text_y - 8), 6, pulse_color, -1, cv2.LINE_AA)

        # Bottom Instructions HUD
        guide_text = "2 Tangan -> PORTAL | Kiri Peace + Kanan Cubit -> KETAPEL | Pistol -> TEMBAK | Hati -> HEART"
        sub_scale = 0.50
        sub_size = cv2.getTextSize(guide_text, cv2.FONT_HERSHEY_SIMPLEX, sub_scale, 1)[0]
        sub_x = (w - sub_size[0]) // 2
        sub_y = h - 22

        overlay = frame.copy()
        cv2.rectangle(overlay, (sub_x - 15, sub_y - 20), (sub_x + sub_size[0] + 15, sub_y + 10), (10, 15, 20), -1)
        cv2.addWeighted(overlay, 0.65, frame, 0.35, 0, frame)

        cv2.putText(frame, guide_text, (sub_x, sub_y), cv2.FONT_HERSHEY_SIMPLEX, sub_scale, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(frame, guide_text, (sub_x, sub_y), cv2.FONT_HERSHEY_SIMPLEX, sub_scale, (70, 255, 120), 1, cv2.LINE_AA)

        # FPS & Gesture Badge
        fps_text = f"FPS: {int(self.fps)}"
        cv2.putText(frame, fps_text, (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 1, cv2.LINE_AA)

        if gesture_name != "None":
            gest_text = f"GESTURE: {gesture_name}"
            cv2.putText(frame, gest_text, (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 200, 50), 1, cv2.LINE_AA)

    def process_frame(self, frame: np.ndarray) -> np.ndarray:
        self.frame_count += 1
        now = time.time()
        dt = now - self.prev_time
        if dt > 0:
            self.fps = 0.9 * self.fps + 0.1 * (1.0 / dt)
        self.prev_time = now

        self.matrix_phase += 0.08
        self.cosmic_angle += 0.04

        h, w = frame.shape[:2]
        if self.mirror_mode:
            frame = cv2.flip(frame, 1)

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb_frame)

        portal_active = False
        gesture_detected = "None"
        current_poly_pts = None
        portal_area = 0

        hand_landmarks_list = []
        hand_handedness_list = []

        if results.multi_hand_landmarks:
            for idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
                hand_landmarks_list.append(hand_landmarks)
                label = "Right"
                if results.multi_handedness and idx < len(results.multi_handedness):
                    label = results.multi_handedness[idx].classification[0].label
                hand_handedness_list.append(label)

        num_hands = len(hand_landmarks_list)

        # =========================================================================
        # GESTURE RECOGNITION & MULTI-AR LOGIC
        # =========================================================================

        # --- SCENARIO A: 2 HANDS DETECTED ---
        if num_hands >= 2:
            h1, h2 = hand_landmarks_list[0].landmark, hand_landmarks_list[1].landmark
            
            # Key coordinates
            h1_wrist = (int(h1[0].x * w), int(h1[0].y * h))
            h1_thumb = (int(h1[4].x * w), int(h1[4].y * h))
            h1_index = (int(h1[8].x * w), int(h1[8].y * h))
            h1_middle = (int(h1[12].x * w), int(h1[12].y * h))

            h2_wrist = (int(h2[0].x * w), int(h2[0].y * h))
            h2_thumb = (int(h2[4].x * w), int(h2[4].y * h))
            h2_index = (int(h2[8].x * w), int(h2[8].y * h))
            h2_middle = (int(h2[12].x * w), int(h2[12].y * h))

            # Left vs Right by X-coordinate
            if h1_index[0] < h2_index[0]:
                left_wrist, left_thumb, left_index, left_middle, left_h = h1_wrist, h1_thumb, h1_index, h1_middle, h1
                right_wrist, right_thumb, right_index, right_middle, right_h = h2_wrist, h2_thumb, h2_index, h2_middle, h2
            else:
                left_wrist, left_thumb, left_index, left_middle, left_h = h2_wrist, h2_thumb, h2_index, h2_middle, h2
                right_wrist, right_thumb, right_index, right_middle, right_h = h1_wrist, h1_thumb, h1_index, h1_middle, h1

            # 1. KAMEHAMEHA / PLASMA BLAST (Wrists close, palms facing each other)
            wrist_dist = math.hypot(left_wrist[0] - right_wrist[0], left_wrist[1] - right_wrist[1])
            if wrist_dist < 140 and (self._is_all_fingers_open(left_h) or self._is_finger_extended(left_h, 8, 6)):
                gesture_detected = "💥 KAMEHAMEHA / PLASMA BLAST"
                mid_point = ((left_wrist[0] + right_wrist[0]) // 2, (left_wrist[1] + right_wrist[1]) // 2 - 40)
                self.kamehameha_charge = min(1.0, self.kamehameha_charge + 0.05)
                self._draw_kamehameha_blast(frame, mid_point, self.kamehameha_charge)
                if self.kamehameha_charge > 0.3 and int(self.frame_count) % 15 == 0:
                    self.audio_event_queue.append("slingshot_stretch")
            else:
                self.kamehameha_charge = max(0.0, self.kamehameha_charge - 0.1)

                # 2. KETAPEL (SLINGSHOT) GESTURE
                is_left_peace = self._is_peace_gesture(left_h)
                is_right_pinch = self._is_pinch(right_thumb, right_index, threshold=55.0)

                is_right_peace = self._is_peace_gesture(right_h)
                is_left_pinch = self._is_pinch(left_thumb, left_index, threshold=55.0)

                if (is_left_peace and is_right_pinch) or (is_right_peace and is_left_pinch):
                    gesture_detected = "KETAPEL (SLINGSHOT)"
                    self.slingshot_active = True
                    
                    if is_left_peace:
                        anchor1 = left_index
                        anchor2 = left_middle
                        pouch = right_index
                    else:
                        anchor1 = right_index
                        anchor2 = right_middle
                        pouch = left_index

                    self.slingshot_anchor_left = anchor1
                    self.slingshot_anchor_right = anchor2
                    self.slingshot_pouch = pouch
                    
                    mid_anchor = ((anchor1[0] + anchor2[0]) // 2, (anchor1[1] + anchor2[1]) // 2)
                    pull_vec = (mid_anchor[0] - pouch[0], mid_anchor[1] - pouch[1])
                    self.slingshot_pull_dist = math.hypot(pull_vec[0], pull_vec[1])
                    self.slingshot_charging = self.slingshot_pull_dist > 40.0

                    if self.slingshot_charging and not self.last_pinch_state:
                        self.audio_event_queue.append("slingshot_stretch")
                    self.last_pinch_state = True

                else:
                    if self.slingshot_active and self.slingshot_charging and self.slingshot_anchor_left and self.slingshot_pouch:
                        if self.slingshot_pull_dist > 50.0:
                            mid_anchor = (
                                (self.slingshot_anchor_left[0] + self.slingshot_anchor_right[0]) // 2,
                                (self.slingshot_anchor_left[1] + self.slingshot_anchor_right[1]) // 2
                            )
                            pull_dx = mid_anchor[0] - self.slingshot_pouch[0]
                            pull_dy = mid_anchor[1] - self.slingshot_pouch[1]
                            dist = max(1.0, math.hypot(pull_dx, pull_dy))
                            speed = min(42.0, max(12.0, dist * 0.18))
                            vx = (pull_dx / dist) * speed
                            vy = (pull_dy / dist) * speed
                            
                            self.projectiles.append(SlingshotProjectile(
                                start_pos=self.slingshot_pouch,
                                velocity=(vx, vy),
                                color=self.glow_color
                            ))
                            self.audio_event_queue.append("slingshot_fire")
                    
                    self.slingshot_active = False
                    self.slingshot_charging = False
                    self.last_pinch_state = False

                    # 3. 2-HAND PORTAL FRAME (Default Screenshot Pose)
                    pts = np.array([left_thumb, left_index, right_index, right_thumb], dtype=np.int32)
                    portal_area = cv2.contourArea(pts)
                    
                    if portal_area > 3000:
                        portal_active = True
                        gesture_detected = "2-HAND PORTAL FRAME"
                        current_poly_pts = pts

        # --- SCENARIO B: 1 HAND DETECTED ---
        elif num_hands == 1:
            self.slingshot_active = False
            self.slingshot_charging = False
            self.last_pinch_state = False
            
            h1 = hand_landmarks_list[0].landmark
            thumb_tip = (int(h1[4].x * w), int(h1[4].y * h))
            index_tip = (int(h1[8].x * w), int(h1[8].y * h))
            middle_tip = (int(h1[12].x * w), int(h1[12].y * h))
            wrist = (int(h1[0].x * w), int(h1[0].y * h))

            # 1. FINGER GUN 🔫 (Index straight, Thumb up, other fingers folded)
            if self._is_finger_gun(h1):
                gesture_detected = "🔫 FINGER GUN (PEW-PEW)"
                # Crosshair reticle at index tip
                cv2.circle(frame, index_tip, 16, (0, 255, 255), 2, cv2.LINE_AA)
                cv2.circle(frame, index_tip, 4, (0, 0, 255), -1, cv2.LINE_AA)
                cv2.line(frame, (index_tip[0] - 22, index_tip[1]), (index_tip[0] + 22, index_tip[1]), (0, 255, 255), 1, cv2.LINE_AA)
                cv2.line(frame, (index_tip[0], index_tip[1] - 22), (index_tip[0], index_tip[1] + 22), (0, 255, 255), 1, cv2.LINE_AA)
                
                # Rapid fire laser bullets
                if now - self.last_gun_shot_time > 0.28:
                    # Calculate direction from wrist to index tip
                    dx = index_tip[0] - wrist[0]
                    dy = index_tip[1] - wrist[1]
                    dist = max(1.0, math.hypot(dx, dy))
                    speed = 28.0
                    vx = (dx / dist) * speed
                    vy = (dy / dist) * speed
                    self.projectiles.append(SlingshotProjectile(
                        start_pos=index_tip,
                        velocity=(vx, vy),
                        color=(0, 255, 255),
                        radius=10.0
                    ))
                    self.audio_event_queue.append("slingshot_fire")
                    self.last_gun_shot_time = now

            # 2. SPIDER-MAN WEB 🤘 (Rock on gesture)
            elif self._is_rock_spiderman(h1):
                gesture_detected = "🤘 SPIDER-MAN WEB SHOOTER"
                self._draw_spiderman_web(frame, wrist)
                if int(self.frame_count) % 20 == 0:
                    self.audio_event_queue.append("slingshot_stretch")

            # 3. FINGER HEART 🫰 (Thumb & Index crossed)
            elif self._is_finger_heart(h1, w, h):
                gesture_detected = "🫰 FINGER HEART (LOVE PORTAL)"
                mid_heart = ((thumb_tip[0] + index_tip[0]) // 2, (thumb_tip[1] + index_tip[1]) // 2 - 20)
                if now - self.last_heart_spawn > 0.18:
                    self.hearts.append(FloatingHeart(mid_heart))
                    self.last_heart_spawn = now

            # 4. DOCTOR STRANGE MANDALA 🧙‍♂️ (Open palm facing camera)
            elif self._is_all_fingers_open(h1):
                gesture_detected = "🧙‍♂️ DOCTOR STRANGE SHIELD"
                palm_center = ((wrist[0] + middle_tip[0]) // 2, (wrist[1] + middle_tip[1]) // 2)
                self._draw_doctor_strange_shield(frame, palm_center, radius=135)
                if int(self.frame_count) % 40 == 0:
                    self.audio_event_queue.append("portal_open")

            # 5. PINCH LENS 🤏 (Thumb & Index close circle)
            else:
                pinch_dist = math.hypot(thumb_tip[0] - index_tip[0], thumb_tip[1] - index_tip[1])
                if pinch_dist < 65:
                    gesture_detected = "PINCH LENS PORTAL"
                    center = ((thumb_tip[0] + index_tip[0]) // 2, (thumb_tip[1] + index_tip[1]) // 2)
                    radius = int(max(40, pinch_dist * 2.2))
                    num_seg = 24
                    circle_pts = []
                    for i in range(num_seg):
                        ang = i * (2 * math.pi / num_seg)
                        cx = int(center[0] + radius * math.cos(ang))
                        cy = int(center[1] + radius * math.sin(ang))
                        circle_pts.append((cx, cy))
                    current_poly_pts = np.array(circle_pts, dtype=np.int32)
                    portal_active = True
                    portal_area = math.pi * (radius**2)

        # =========================================================================
        # UPDATE & DRAW FLOATING HEARTS
        # =========================================================================
        active_hearts = []
        for heart in self.hearts:
            if heart.update():
                active_hearts.append(heart)
                self._draw_heart(frame, int(heart.x), int(heart.y), heart.scale, heart.life)
        self.hearts = active_hearts

        # =========================================================================
        # PORTAL MASKING & SHADER COMPOSITING
        # =========================================================================
        if portal_active and current_poly_pts is not None:
            if self.smooth_poly_pts is None or len(self.smooth_poly_pts) != len(current_poly_pts):
                self.smooth_poly_pts = current_poly_pts.astype(np.float32)
                self.audio_event_queue.append("portal_open")
            else:
                self.smooth_poly_pts = (
                    self.smooth_factor * current_poly_pts.astype(np.float32) +
                    (1.0 - self.smooth_factor) * self.smooth_poly_pts
                )
            
            draw_pts = self.smooth_poly_pts.astype(np.int32)
            shader_frame = self._apply_portal_shader(frame, self.active_filter)

            mask = np.zeros((h, w), dtype=np.uint8)
            cv2.fillPoly(mask, [draw_pts], 255)
            mask_blur = cv2.GaussianBlur(mask, (7, 7), 2.5)
            alpha_mask = (mask_blur.astype(np.float32) / 255.0)[:, :, None]

            composed = (shader_frame.astype(np.float32) * alpha_mask +
                        frame.astype(np.float32) * (1.0 - alpha_mask)).astype(np.uint8)
            frame = composed
            self._draw_glowing_polygon(frame, draw_pts, self.glow_color)
        else:
            self.smooth_poly_pts = None

        # =========================================================================
        # SLINGSHOT DRAWING & PROJECTILES
        # =========================================================================
        if self.slingshot_active and self.slingshot_anchor_left and self.slingshot_anchor_right and self.slingshot_pouch:
            a1 = self.slingshot_anchor_left
            a2 = self.slingshot_anchor_right
            pouch = self.slingshot_pouch

            band_color = (0, 255, 255) if self.slingshot_charging else (0, 200, 100)
            cv2.line(frame, a1, pouch, band_color, 4, cv2.LINE_AA)
            cv2.line(frame, a2, pouch, band_color, 4, cv2.LINE_AA)
            cv2.line(frame, a1, a2, (255, 255, 255), 2, cv2.LINE_AA)
            
            charge_radius = int(8 + min(18, self.slingshot_pull_dist * 0.12))
            cv2.circle(frame, pouch, charge_radius + 4, (0, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(frame, pouch, charge_radius, (255, 255, 255), -1, cv2.LINE_AA)

            cv2.circle(frame, a1, 8, (50, 255, 50), -1, cv2.LINE_AA)
            cv2.circle(frame, a2, 8, (50, 255, 50), -1, cv2.LINE_AA)

        active_proj = []
        for proj in self.projectiles:
            alive = proj.update()
            if alive:
                active_proj.append(proj)
                if not proj.exploded:
                    for tx, ty, ta in proj.trail:
                        t_rad = max(2, int(proj.radius * ta * 0.7))
                        cv2.circle(frame, (int(tx), int(ty)), t_rad, proj.color, -1, cv2.LINE_AA)
                    cv2.circle(frame, (int(proj.x), int(proj.y)), int(proj.radius + 4), proj.color, -1, cv2.LINE_AA)
                    cv2.circle(frame, (int(proj.x), int(proj.y)), int(proj.radius), (255, 255, 255), -1, cv2.LINE_AA)
                else:
                    for p in proj.particles:
                        alpha = p["life"]
                        rad = max(1, int(p["radius"] * alpha))
                        col = tuple(min(255, int(c * alpha)) for c in p["color"])
                        cv2.circle(frame, (int(p["x"]), int(p["y"])), rad, col, -1, cv2.LINE_AA)
        self.projectiles = active_proj

        # Draw hand skeletons
        if self.show_landmarks and results.multi_hand_landmarks:
            for hand_lms in results.multi_hand_landmarks:
                self.mp_draw.draw_landmarks(
                    frame,
                    hand_lms,
                    self.mp_hands.HAND_CONNECTIONS,
                    self.mp_draw.DrawingSpec(color=(0, 255, 200), thickness=1, circle_radius=2),
                    self.mp_draw.DrawingSpec(color=(0, 150, 255), thickness=1, circle_radius=1)
                )

        if self.show_hud:
            self._render_hud(frame, gesture_detected, portal_active)

        audio_events_to_send = list(self.audio_event_queue)
        self.audio_event_queue.clear()

        self.current_state = {
            "fps": round(self.fps, 1),
            "hands_detected": num_hands,
            "gesture": gesture_detected,
            "active_filter": self.active_filter,
            "portal_active": portal_active,
            "portal_area": int(portal_area),
            "slingshot_active": self.slingshot_active,
            "slingshot_power": int(min(100, (self.slingshot_pull_dist / 200.0) * 100)),
            "audio_events": audio_events_to_send
        }

        return frame

    def generate_demo_frame(self) -> np.ndarray:
        h, w = 720, 1280
        t = time.time()
        canvas = np.zeros((h, w, 3), dtype=np.uint8)
        grid_size = 40
        offset_y = int((t * 20) % grid_size)
        canvas[offset_y::grid_size, :, 0] = 30
        canvas[:, ::grid_size, 0] = 30
        
        head_center = (w // 2, int(h * 0.38 + 5 * math.sin(t * 1.5)))
        cv2.circle(canvas, head_center, 75, (45, 45, 55), -1, cv2.LINE_AA)
        torso_pts = np.array([
            (w // 2 - 140, h),
            (w // 2 - 90, int(h * 0.52)),
            (w // 2 + 90, int(h * 0.52)),
            (w // 2 + 140, h)
        ])
        cv2.fillPoly(canvas, [torso_pts], (35, 35, 45))

        lh_x = int(w * 0.18 + 25 * math.sin(t * 1.2))
        lh_y = int(h * 0.65 + 30 * math.cos(t * 1.0))
        rh_x = int(w * 0.82 + 25 * math.cos(t * 1.1))
        rh_y = int(h * 0.35 + 30 * math.sin(t * 0.9))

        p1 = (lh_x, lh_y)
        p2 = (lh_x + 80, lh_y - 120)
        p3 = (rh_x - 30, rh_y - 90)
        p4 = (rh_x, rh_y + 40)

        pts = np.array([p1, p2, p3, p4], dtype=np.int32)
        shader = self._apply_portal_shader(canvas, self.active_filter)
        mask = np.zeros((h, w), dtype=np.uint8)
        cv2.fillPoly(mask, [pts], 255)
        mask_blur = cv2.GaussianBlur(mask, (7, 7), 2.0)
        alpha = (mask_blur.astype(np.float32) / 255.0)[:, :, None]

        canvas = (shader.astype(np.float32) * alpha + canvas.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)
        self._draw_glowing_polygon(canvas, pts, self.glow_color)

        cv2.putText(canvas, "[DEMO MODE ACTIVE - CONNECT WEBCAM FOR LIVE TRACKING]", (w // 2 - 280, h - 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 1, cv2.LINE_AA)

        self._render_hud(canvas, "2-HAND PORTAL (SIMULATED)", True)
        return canvas
