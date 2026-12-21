import threading
import urllib.request

import cv2
import numpy as np
from ultralytics import YOLO

from config import (
    CONFIDENCE_THRESHOLD, DANGER_ZONE, ESP32_ENABLED, ESP32_TIMEOUT, ESP32_URL,
    EVENT_DEDUP_WINDOW, HELMET_CLASS, PERSON_CLASS, PERSON_MODEL_PATH,
    PPE_MODEL_PATH, VEST_CLASS, VIOLATION_SECONDS,
)


def has_ppe(person_box, ppe_boxes, y_min, y_max):
    """จุดกลางของ PPE ต้องอยู่ในกรอบคน และอยู่ในช่วงความสูง y_min..y_max (สัดส่วน)"""
    x1, y1, x2, y2 = person_box
    w, h = x2 - x1, y2 - y1
    for bx1, by1, bx2, by2 in ppe_boxes:
        cx, cy = (bx1 + bx2) / 2, (by1 + by2) / 2
        if x1 - 0.1 * w <= cx <= x2 + 0.1 * w and y1 + y_min * h <= cy <= y1 + y_max * h:
            return True
    return False


def send_alarm():
    try:
        urllib.request.urlopen(ESP32_URL, timeout=ESP32_TIMEOUT + 2).close()
    except OSError as exc:
        print(f"[ESP32] ส่งสัญญาณไม่สำเร็จ: {exc}")


class WarehouseDetector:
    def __init__(self, fps=25):
        self.person_model = YOLO(str(PERSON_MODEL_PATH))
        self.ppe_model = YOLO(str(PPE_MODEL_PATH))
        self.fps = fps or 25
        self.frame_no = 0
        self.streak = {}     # (track_id, event) -> จำนวนเฟรมที่พบต่อเนื่อง
        self.reported = {}   # (track_id, event) -> เฟรมที่แจ้งล่าสุด

    def _confirm(self, key, violated):
        """แจ้งเมื่อผิดต่อเนื่องครบเวลา และเว้นช่วงก่อนแจ้งคนเดิมซ้ำ"""
        if not violated:
            self.streak.pop(key, None)
            return False
        self.streak[key] = self.streak.get(key, 0) + 1
        if self.streak[key] < VIOLATION_SECONDS * self.fps:
            return False
        last = self.reported.get(key)
        if last is not None and self.frame_no - last < EVENT_DEDUP_WINDOW * self.fps:
            return False
        self.reported[key] = self.frame_no
        return True

    def process(self, frame):
        self.frame_no += 1
        height, width = frame.shape[:2]
        zone = np.array([(x * width, y * height) for x, y in DANGER_ZONE], np.int32)

        people = self.person_model.track(
            frame, classes=[PERSON_CLASS], conf=CONFIDENCE_THRESHOLD,
            persist=True, verbose=False,
        )[0].boxes
        ppe = self.ppe_model.predict(frame, conf=CONFIDENCE_THRESHOLD, verbose=False)[0].boxes

        items = list(zip(ppe.cls.int().tolist(), ppe.xyxy.int().tolist()))
        helmets = [box for cls, box in items if cls == HELMET_CLASS]
        vests = [box for cls, box in items if cls == VEST_CLASS]

        annotated = frame.copy()
        cv2.polylines(annotated, [zone], True, (0, 0, 255), 2)
        events = []
        ids = people.id.int().tolist() if people.id is not None else []

        for track_id, box, conf in zip(ids, people.xyxy.int().tolist(), people.conf.tolist()):
            x1, y1, x2, y2 = box
            # ใช้ตำแหน่งเท้าตัดสินว่ายืนอยู่ในพื้นที่อันตรายหรือไม่
            foot = ((x1 + x2) / 2, min(y2, height - 2))
            checks = {
                "DANGER_ZONE": cv2.pointPolygonTest(zone, foot, False) >= 0,
                "NO_HELMET": not has_ppe(box, helmets, -0.1, 0.35),
                "NO_VEST": not has_ppe(box, vests, 0.15, 0.75),
            }
            for event_type, violated in checks.items():
                if self._confirm((track_id, event_type), violated):
                    events.append({"event_type": event_type, "confidence": conf})

            color = (0, 0, 255) if any(checks.values()) else (0, 255, 0)
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)
            cv2.putText(annotated, f"ID {track_id}", (x1, max(y1 - 8, 20)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        for label, boxes, color in (("Helmet", helmets, (255, 255, 0)), ("Vest", vests, (255, 0, 255))):
            for x1, y1, x2, y2 in boxes:
                cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 1)
                cv2.putText(annotated, label, (x1, max(y1 - 4, 20)),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

        if events and ESP32_ENABLED:
            threading.Thread(target=send_alarm, daemon=True).start()

        return {
            "frame": annotated,
            "events": events,
            "counts": {"person": len(ids), "helmet": len(helmets), "vest": len(vests)},
        }
