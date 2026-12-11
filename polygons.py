"""
Интерактивный скрипт для ручной разметки полигонов на изображении.

Установка зависимостей:
    pip install opencv-python

Пример запуска:
    python polygon_annotator.py path/to/image.png living_room

Горячие клавиши:
    ЛКМ          - поставить вершину полигона
    ПКМ / 'c'    - завершить текущий полигон
    'u' / Backspace - отменить последнюю точку текущего полигона
    'q' / Esc    - выйти и сохранить результат в JSON

Результат сохраняется в файл <имя_изображения>_annotation.json рядом с исходником.
"""

import sys
import json
import argparse
from pathlib import Path

import cv2
import numpy as np


# Коэффициент масштабирования при отображении (50%)
DISPLAY_SCALE = 0.5
# Обратный коэффициент для пересчёта координат клика в оригинальный масштаб
COORD_SCALE = 1.0 / DISPLAY_SCALE  # = 2.0

WINDOW_NAME = "Polygon Annotator"


class AnnotatorState:
    """Хранит состояние разметки."""

    def __init__(self, image_path: Path, room_type: str):
        self.image_path = image_path
        self.room_type = room_type

        # Оригинальное изображение (BGR)
        self.original_image = cv2.imread(str(image_path))
        if self.original_image is None:
            raise FileNotFoundError(f"Не удалось загрузить изображение: {image_path}")

        self.orig_h, self.orig_w = self.original_image.shape[:2]

        # Отображаемое изображение (масштабированное)
        self.display_image = cv2.resize(
            self.original_image,
            None,
            fx=DISPLAY_SCALE,
            fy=DISPLAY_SCALE,
            interpolation=cv2.INTER_AREA,
        )
        self.disp_h, self.disp_w = self.display_image.shape[:2]

        # Список завершённых зон: [{"type": str, "polygon_pixel": [{"x": int, "y": int}, ...]}, ...]
        self.zones = []

        # Текущий незавершённый полигон (в координатах ОРИГИНАЛА)
        self.current_polygon = []  # list of (x, y) в оригинальном масштабе

        # Последняя позиция курсора (в координатах отображаемого окна)
        self.cursor_disp = (0, 0)

    # ---------- утилиты пересчёта координат ----------
    def disp_to_orig(self, x_disp, y_disp):
        """Переводит координаты клика из масштаба окна в оригинальные."""
        return int(round(x_disp * COORD_SCALE)), int(round(y_disp * COORD_SCALE))

    def orig_to_disp(self, x_orig, y_orig):
        """Переводит координаты из оригинала в масштаб окна."""
        return int(round(x_orig * DISPLAY_SCALE)), int(round(y_orig * DISPLAY_SCALE))

    # ---------- действия ----------
    def add_point(self, x_disp, y_disp):
        x_orig, y_orig = self.disp_to_orig(x_disp, y_disp)
        self.current_polygon.append((x_orig, y_orig))

    def undo_last_point(self):
        if self.current_polygon:
            self.current_polygon.pop()

    def close_polygon(self):
        """Завершает текущий полигон и запрашивает тип зоны в консоли."""
        if len(self.current_polygon) < 3:
            print("[!] Для полигона нужно минимум 3 точки. Закрытие отменено.")
            return

        zone_type = input("Введите тип зоны (например, walk, N, S, E, W, obstacle): ").strip()
        if not zone_type:
            zone_type = "unknown"

        polygon_pixel = [{"x": x, "y": y} for x, y in self.current_polygon]
        self.zones.append({"type": zone_type, "polygon_pixel": polygon_pixel})
        print(f"[+] Зона '{zone_type}' добавлена. Всего зон: {len(self.zones)}")

        self.current_polygon = []

    # ---------- отрисовка ----------
    def render(self):
        """Возвращает кадр для показа в окне."""
        # Базовый слой — копия отображаемого изображения
        frame = self.display_image.copy()

        # 1) Рисуем завершённые полигоны полупрозрачно
        overlay = frame.copy()
        colors = [
            (0, 200, 0),    # зелёный
            (200, 0, 0),    # синий (в BGR)
            (0, 0, 200),    # красный
            (0, 200, 200),  # жёлтый
            (200, 0, 200),  # фиолетовый
            (200, 200, 0),  # циан
        ]
        for i, zone in enumerate(self.zones):
            color = colors[i % len(colors)]
            pts_disp = np.array(
                [self.orig_to_disp(p["x"], p["y"]) for p in zone["polygon_pixel"]],
                dtype=np.int32,
            )
            # полупрозрачная заливка
            cv2.fillPoly(overlay, [pts_disp], color)
            # обводка
            cv2.polylines(frame, [pts_disp], isClosed=True, color=color, thickness=2)

            # подпись типа зоны в центре полигона
            if len(pts_disp) > 0:
                cx = int(pts_disp[:, 0].mean())
                cy = int(pts_disp[:, 1].mean())
                cv2.putText(
                    frame,
                    zone["type"],
                    (cx, cy),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    color,
                    2,
                    lineType=cv2.LINE_AA,
                )

        # смешиваем overlay с основным кадром
        alpha = 0.35
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)

        # 2) Рисуем текущий незавершённый полигон
        if self.current_polygon:
            pts_disp = [self.orig_to_disp(x, y) for x, y in self.current_polygon]
            # рёбра между поставленными точками
            for i in range(len(pts_disp) - 1):
                cv2.line(frame, pts_disp[i], pts_disp[i + 1], (0, 255, 255), 2)
            # вершины
            for p in pts_disp:
                cv2.circle(frame, p, 4, (0, 255, 255), -1)
            # линия от последней точки к курсору
            cv2.line(frame, pts_disp[-1], self.cursor_disp, (0, 255, 255), 1, lineType=cv2.LINE_AA)

        # 3) Подсказка в левом верхнем углу
        info = f"Room: {self.room_type} | Zones: {len(self.zones)} | Points: {len(self.current_polygon)}"
        cv2.putText(frame, info, (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, lineType=cv2.LINE_AA)

        return frame

    # ---------- сохранение ----------
    def save_json(self):
        out_path = self.image_path.with_name(self.image_path.stem + "_annotation.json")
        data = {"room_type": self.room_type, "zones": self.zones}
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"[✓] Результат сохранён: {out_path}")


def mouse_callback(event, x, y, flags, state: AnnotatorState):
    """Callback для событий мыши."""
    # Обновляем позицию курсора всегда
    state.cursor_disp = (x, y)

    if event == cv2.EVENT_LBUTTONDOWN:
        state.add_point(x, y)
    elif event == cv2.EVENT_RBUTTONDOWN:
        state.close_polygon()


def main():
    parser = argparse.ArgumentParser(description="Интерактивная разметка полигонов на изображении.")
    parser.add_argument("image", type=str, help="Путь к изображению")
    parser.add_argument("room_type", type=str, help="Имя комнаты (room_type)")
    args = parser.parse_args()

    image_path = Path(args.image)
    if not image_path.exists():
        print(f"[!] Изображение не найдено: {image_path}")
        sys.exit(1)

    try:
        state = AnnotatorState(image_path, args.room_type)
    except FileNotFoundError as e:
        print(f"[!] {e}")
        sys.exit(1)

    print(f"Оригинал: {state.orig_w}x{state.orig_h}")
    print(f"Отображение: {state.disp_w}x{state.disp_h} (scale={DISPLAY_SCALE})")
    print("ЛКМ — точка | ПКМ/c — закрыть | u/Backspace — отмена | q/Esc — выход")

    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW_NAME, state.disp_w, state.disp_h)
    cv2.setMouseCallback(WINDOW_NAME, mouse_callback, state)

    while True:
        frame = state.render()
        cv2.imshow(WINDOW_NAME, frame)

        key = cv2.waitKey(30) & 0xFFFF  # нижние 16 бит, чтобы ловить спец. клавиши

        if key == 27 or key in (ord('q'), ord('Q')):  # Esc или q
            break
        elif key in (ord('c'), ord('C')):
            state.close_polygon()
        elif key in (ord('u'), ord('U'), 8):  # 8 — Backspace
            state.undo_last_point()

    cv2.destroyAllWindows()
    state.save_json()


if __name__ == "__main__":
    main()