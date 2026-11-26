from __future__ import annotations
import argparse
import csv
import re
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
VIDEOS = ROOT / 'dados' / 'videos'
OUTPUT = ROOT / 'dados' / 'revisao_deteccao'
CSV_PATH = OUTPUT / 'amostras_revisao.csv'
FIELDS = ['video', 'classe_pasta', 'qtd_a_esperada', 'qtd_b_esperada',
          'frame', 'segundo', 'marcas_detectadas', 'h_min', 's_min', 'v_min',
          'h_max', 's_max', 'v_max', 'area_min', 'area_max']


def parse_counts(path: Path):
    match = re.fullmatch(r'A(\d+)_B(\d+)', path.stem, re.IGNORECASE)
    if not match:
        raise ValueError(f'Nome fora do padrão A<n>_B<n>: {path.name}')
    return int(match.group(1)), int(match.group(2))


def noop(_):
    pass


def main():
    parser = argparse.ArgumentParser(description='Revisão visual da detecção dos adesivos azuis nos vídeos.')
    parser.add_argument('--video', help='Caminho para revisar somente um vídeo; por padrão, abre todos em dados/videos.')
    args = parser.parse_args()
    videos = [Path(args.video)] if args.video else sorted(VIDEOS.rglob('*.mp4'))
    videos = [p for p in videos if p.exists()]
    if not videos:
        raise SystemExit(f'Nenhum MP4 encontrado em {VIDEOS}')

    OUTPUT.mkdir(parents=True, exist_ok=True)
    new_csv = not CSV_PATH.exists()
    cv2.namedWindow('Revisao dos adesivos', cv2.WINDOW_NORMAL)
    cv2.resizeWindow('Revisao dos adesivos', 620, 900)
    defaults = [('H min', 80, 179), ('S min', 70, 255), ('V min', 60, 255),
                ('H max', 105, 179), ('S max', 255, 255), ('V max', 255, 255),
                ('Area min', 45, 10000), ('Area max', 5000, 50000)]
    for name, value, maximum in defaults:
        cv2.createTrackbar(name, 'Revisao dos adesivos', value, maximum, noop)

    with CSV_PATH.open('a', newline='', encoding='utf-8') as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=FIELDS)
        if new_csv:
            writer.writeheader()
        for video in videos:
            try:
                count_a, count_b = parse_counts(video)
            except ValueError as exc:
                print(f'Ignorado: {exc}')
                continue
            cap = cv2.VideoCapture(str(video))
            if not cap.isOpened():
                print(f'Falha ao abrir: {video}')
                continue
            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
            frame_no = 0
            paused = False
            print(f'Video: {video.name} | esperado no quadro (se todos visiveis): A={count_a}, B={count_b}')
            while True:
                if not paused:
                    ok, frame = cap.read()
                    if not ok:
                        break
                    frame_no = int(cap.get(cv2.CAP_PROP_POS_FRAMES)) - 1
                else:
                    ok = True
                if not ok:
                    break
                hmin = cv2.getTrackbarPos('H min', 'Revisao dos adesivos')
                smin = cv2.getTrackbarPos('S min', 'Revisao dos adesivos')
                vmin = cv2.getTrackbarPos('V min', 'Revisao dos adesivos')
                hmax = cv2.getTrackbarPos('H max', 'Revisao dos adesivos')
                smax = cv2.getTrackbarPos('S max', 'Revisao dos adesivos')
                vmax = cv2.getTrackbarPos('V max', 'Revisao dos adesivos')
                area_min = cv2.getTrackbarPos('Area min', 'Revisao dos adesivos')
                area_max = max(area_min, cv2.getTrackbarPos('Area max', 'Revisao dos adesivos'))
                hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
                mask = cv2.inRange(hsv, np.array([hmin,smin,vmin], np.uint8), np.array([hmax,smax,vmax], np.uint8))
                kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3,3))
                mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
                mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
                contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                valid = [c for c in contours if area_min <= cv2.contourArea(c) <= area_max]
                view = frame.copy()
                cv2.drawContours(view, valid, -1, (0,255,0), 2)
                for c in valid:
                    x,y,w,h = cv2.boundingRect(c)
                    cv2.rectangle(view, (x,y), (x+w,y+h), (0,255,0), 1)
                second = frame_no / fps
                cv2.putText(view, f'{video.parent.name}/{video.name}  {second:.1f}s', (8,24), cv2.FONT_HERSHEY_SIMPLEX, .48, (255,255,255), 2)
                cv2.putText(view, f'Marcas: {len(valid)} | esperado: {count_a+count_b} (se todos visiveis)', (8,48), cv2.FONT_HERSHEY_SIMPLEX, .48, (255,255,255), 2)
                cv2.putText(view, 'SPACE pausa | S salva amostra | N proximo video | Q encerra', (8,72), cv2.FONT_HERSHEY_SIMPLEX, .42, (255,255,255), 2)
                cv2.imshow('Revisao dos adesivos', view)
                key = cv2.waitKey(1 if not paused else 30) & 0xff
                if key == ord('q') or key == 27:
                    cap.release(); cv2.destroyAllWindows(); print(f'Amostras salvas em: {CSV_PATH}'); return
                if key == ord('n'):
                    break
                if key == ord(' '):
                    paused = not paused
                if key == ord('s'):
                    image_name = f'{video.stem}_f{frame_no:06d}.jpg'
                    image_path = OUTPUT / image_name
                    cv2.imwrite(str(image_path), frame)
                    writer.writerow({'video': str(video.relative_to(ROOT)), 'classe_pasta': video.parent.name,
                                     'qtd_a_esperada': count_a, 'qtd_b_esperada': count_b,
                                     'frame': frame_no, 'segundo': round(second, 3), 'marcas_detectadas': len(valid),
                                     'h_min': hmin, 's_min': smin, 'v_min': vmin,
                                     'h_max': hmax, 's_max': smax, 'v_max': vmax,
                                     'area_min': area_min, 'area_max': area_max})
                    csv_file.flush()
                    print(f'Salvo: {image_name} | detectadas={len(valid)}; confirme visualmente se todos os adesivos estavam visiveis.')
            cap.release()
    cv2.destroyAllWindows()
    print(f'Amostras salvas em: {CSV_PATH}')


if __name__ == '__main__':
    main()
