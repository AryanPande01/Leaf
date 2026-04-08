from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
import tensorflow as tf
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

from app.config import MOBILENET_MODEL_PATH, UNET_MODEL_PATH


PLANTVILLAGE_CLASSES = [
    "Apple___Apple_scab",
    "Apple___Black_rot",
    "Apple___Cedar_apple_rust",
    "Apple___healthy",
    "Blueberry___healthy",
    "Cherry_(including_sour)___Powdery_mildew",
    "Cherry_(including_sour)___healthy",
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    "Corn_(maize)___Common_rust_",
    "Corn_(maize)___Northern_Leaf_Blight",
    "Corn_(maize)___healthy",
    "Grape___Black_rot",
    "Grape___Esca_(Black_Measles)",
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",
    "Grape___healthy",
    "Orange___Haunglongbing_(Citrus_greening)",
    "Peach___Bacterial_spot",
    "Peach___healthy",
    "Pepper,_bell___Bacterial_spot",
    "Pepper,_bell___healthy",
    "Potato___Early_blight",
    "Potato___Late_blight",
    "Potato___healthy",
    "Raspberry___healthy",
    "Soybean___healthy",
    "Squash___Powdery_mildew",
    "Strawberry___Leaf_scorch",
    "Strawberry___healthy",
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot",
    "Tomato___Spider_mites Two-spotted_spider_mite",
    "Tomato___Target_Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato___Tomato_mosaic_virus",
    "Tomato___healthy",
]


@dataclass
class InferenceOutput:
    disease_class: str
    confidence: float
    infection_intensity: float


class ModelService:
    def __init__(self) -> None:
        self.classifier = tf.keras.models.load_model(MOBILENET_MODEL_PATH, compile=False)
        self.segmenter = tf.keras.models.load_model(UNET_MODEL_PATH, compile=False)

    @staticmethod
    def _decode_image(image_bytes: bytes) -> np.ndarray:
        arr = np.frombuffer(image_bytes, dtype=np.uint8)
        image = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError("Could not decode uploaded image.")
        return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    @staticmethod
    def _opencv_preprocess(image_rgb: np.ndarray) -> np.ndarray:
        if min(image_rgb.shape[:2]) < 96:
            image_rgb = cv2.resize(image_rgb, (256, 256))
        image_rgb = cv2.fastNlMeansDenoisingColored(image_rgb, None, 6, 6, 7, 21)
        hsv = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2HSV)
        lower = np.array([25, 40, 40], dtype=np.uint8)
        upper = np.array([95, 255, 255], dtype=np.uint8)
        mask = cv2.inRange(hsv, lower, upper)
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            x, y, w, h = cv2.boundingRect(max(contours, key=cv2.contourArea))
            image_rgb = image_rgb[y : y + h, x : x + w]

        white_bg = np.full_like(image_rgb, 255)
        fg_mask = cv2.resize(mask, (image_rgb.shape[1], image_rgb.shape[0])) if contours else mask
        fg_mask_3d = np.stack([fg_mask > 0] * 3, axis=-1)
        cleaned = np.where(fg_mask_3d, image_rgb, white_bg)
        return cv2.normalize(cleaned, None, 0, 255, cv2.NORM_MINMAX)

    def _predict_classification(self, preprocessed: np.ndarray) -> tuple[str, float]:
        cls_img = cv2.resize(preprocessed, (224, 224)).astype(np.float32)
        cls_img = preprocess_input(cls_img)
        cls_pred = self.classifier.predict(np.expand_dims(cls_img, axis=0), verbose=0)[0]
        class_idx = int(np.argmax(cls_pred))
        confidence = float(np.max(cls_pred))
        disease_class = PLANTVILLAGE_CLASSES[class_idx]
        return disease_class, confidence

    def _predict_segmentation(self, preprocessed: np.ndarray) -> float:
        seg_img = cv2.resize(preprocessed, (128, 128)).astype(np.float32) / 255.0
        seg_pred = self.segmenter.predict(np.expand_dims(seg_img, axis=0), verbose=0)[0, :, :, 0]
        return float(np.mean(seg_pred > 0.5) * 100.0)

    def predict(self, image_bytes: bytes) -> InferenceOutput:
        image_rgb = self._decode_image(image_bytes)
        preprocessed = self._opencv_preprocess(image_rgb)
        with ThreadPoolExecutor(max_workers=2) as executor:
            cls_future = executor.submit(self._predict_classification, preprocessed)
            seg_future = executor.submit(self._predict_segmentation, preprocessed)
            disease_class, confidence = cls_future.result()
            infection_intensity = seg_future.result()

        return InferenceOutput(
            disease_class=disease_class,
            confidence=confidence,
            infection_intensity=infection_intensity,
        )
