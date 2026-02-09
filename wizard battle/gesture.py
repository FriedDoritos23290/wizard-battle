import cv2
import numpy as np
import mediapipe as mp
import tensorflow as tf
from tensorflow.keras.models import load_model


class Gesture():
    def __init__(self):
        self.mpHands = mp.solutions.hands
        self.hands = self.mpHands.Hands(max_num_hands=1, min_detection_confidence=0.7)
        self.mpDraw = mp.solutions.drawing_utils

        # Загрузка модели
        # Убедитесь, что папка 'mp_hand_gesture' существует рядом с файлом!
        try:
            self.model = load_model('mp_hand_gesture')
        except IOError:
            print("ОШИБКА: Не найдена модель 'mp_hand_gesture'.")
            raise

        # Загрузка имен классов
        try:
            f = open('gesture.names', 'r')
            self.classNames = f.read().split('\n')
            f.close()
        except FileNotFoundError:
            print("ОШИБКА: Не найден файл 'gesture.names'.")
            self.classNames = []

        # Инициализация камеры
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            print("ОШИБКА: Камера не найдена (индекс 0).")

    def get_gesture(self):
        ret, frame = self.cap.read()
        if not ret:
            return "No Camera"

        x, y, c = frame.shape

        # Flip the frame vertically
        frame = cv2.flip(frame, 1)
        framergb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Get hand landmark prediction
        result = self.hands.process(framergb)

        className = ''

        # post process the result
        if result.multi_hand_landmarks:
            landmarks = []
            for handslms in result.multi_hand_landmarks:
                for lm in handslms.landmark:
                    lmx = int(lm.x * x)
                    lmy = int(lm.y * y)
                    landmarks.append([lmx, lmy])

                # Predict gesture
                # Модель ожидает список списков, поэтому оборачиваем в еще одни скобки
                prediction = self.model.predict([landmarks], verbose=0)
                classID = np.argmax(prediction)

                if classID < len(self.classNames):
                    className = self.classNames[classID]

        return className