import base64
import threading
import cv2
import numpy as np
from flask import current_app


class FaceService:
    def __init__(self, model_dir):
        self.model_dir = model_dir
        self.detector = None
        self.recognizer = None
        self.lock = threading.Lock()

    def _load(self):
        if self.detector is not None:
            return
        detector_path = self.model_dir / "face_detection_yunet_2023mar.onnx"
        recognizer_path = self.model_dir / "face_recognition_sface_2021dec.onnx"
        if not detector_path.exists() or not recognizer_path.exists():
            raise RuntimeError(
                "Model wajah belum tersedia. Ikuti langkah unduh model pada README."
            )
        self.detector = cv2.FaceDetectorYN.create(
            str(detector_path), "", (320, 320), 0.60, 0.3, 5000
        )
        self.recognizer = cv2.FaceRecognizerSF.create(str(recognizer_path), "")

    def embedding(self, data_url):
        # FaceDetectorYN's input size and model instances are mutable; serialize camera requests.
        with self.lock:
            return self._embedding(data_url)

    def _embedding(self, data_url):
        self._load()
        try:
            raw = base64.b64decode(data_url.split(",", 1)[-1], validate=True)
            image = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
        except Exception as exc:
            raise ValueError("Gambar kamera tidak valid.") from exc
        if image is None or image.size == 0:
            raise ValueError("Gambar kamera kosong.")
        height, width = image.shape[:2]
        if width > 1280 or height > 1280:
            scale = min(1280 / width, 1280 / height)
            image = cv2.resize(image, (int(width * scale), int(height * scale)))
            height, width = image.shape[:2]
        self.detector.setInputSize((width, height))
        _, faces = self.detector.detect(image)
        if faces is None or len(faces) == 0:
            raise ValueError(
                "Wajah belum terdeteksi. Posisikan wajah di tengah kamera."
            )
        if len(faces) > 1:
            raise ValueError("Pastikan hanya satu wajah yang terlihat.")
        face = faces[0]
        x, y, w, h = face[:4]
        if w < 55 or h < 55:
            raise ValueError("Dekatkan wajah ke kamera.")
        aligned = self.recognizer.alignCrop(image, face)
        vector = self.recognizer.feature(aligned).flatten().astype(np.float32)
        if np.linalg.norm(vector) == 0:
            raise ValueError("Embedding wajah gagal dibuat.")
        return vector.tolist(), {
            "box": [float(x), float(y), float(w), float(h)],
            "quality": float(face[-1]),
        }

    @staticmethod
    def distance(a, b):
        # SFace's recommended L2 threshold (1.128) assumes unit-normalized features.
        left = np.asarray(a, dtype=np.float32)
        right = np.asarray(b, dtype=np.float32)
        left_norm, right_norm = np.linalg.norm(left), np.linalg.norm(right)
        if left_norm == 0 or right_norm == 0:
            return float("inf")
        return float(np.linalg.norm(left / left_norm - right / right_norm))


def get_face_service():
    if "face_service" not in current_app.extensions:
        current_app.extensions["face_service"] = FaceService(
            current_app.config["FACE_MODEL_DIR"]
        )
    return current_app.extensions["face_service"]
