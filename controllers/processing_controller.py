# controllers/processing_controller.py
import cv2
import pandas as pd
import numpy as np
from ultralytics import YOLO
import os

# Constantes de Configuración
RATIO_PX_CM_15 = 235.0  # Calibración a 15cm
RATIO_PX_CM_25 = 137.0  # Calibración a 25cm

def procesar_video_logica(input_path, output_video_path, output_csv_path, model_path):
    """
    Función que procesa el video, detecta rosas, dibuja y genera reporte.
    Retorna: Un diccionario con el resumen para la Base de Datos.
    """
    
    # 1. Cargar Modelo
    print(f"Cargando modelo desde: {model_path}")
    model = YOLO(model_path)
    
    # 2. Configurar Video
    cap = cv2.VideoCapture(input_path)
    if not cap.isOpened():
        raise RuntimeError("No se pudo abrir el video de entrada.")

    # Propiedades del video
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    
    # Configurar VideoWriter
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_video_path, fourcc, fps, (w, h))
    
    # Estructuras para guardar datos de rosas únicas
    # Diccionario: { id_track: { 'diam_max': 0.0, 'frames': 0 } }
    roses_data = {} 
    
    print("Iniciando procesamiento...")

    while True:
        ret, frame = cap.read()
        if not ret:
            break
            
        # 3. TRACKING (Importante: persist=True para mantener IDs)
        # Usamos conf=0.4 para filtrar detecciones malas
        results = model.track(frame, persist=True, imgsz=1024, conf=0.4, verbose=False)
        
        # Verificar si hay detecciones
        if results[0].boxes.id is not None:
            boxes = results[0].boxes.xyxy.cpu().numpy().astype(int)
            track_ids = results[0].boxes.id.int().cpu().tolist()
            
            for box, track_id in zip(boxes, track_ids):
                x1, y1, x2, y2 = box
                
                # Cálculos Geométricos
                width_px = x2 - x1
                height_px = y2 - y1
                center_x = x1 + width_px // 2
                center_y = y1 + height_px // 2
                
                # Radio y Diámetro
                radius_px = int(max(width_px, height_px) / 2)
                diam25 = 2 * (radius_px / RATIO_PX_CM_25)
                
                # --- ACTUALIZAR DATOS EN MEMORIA ---
                if track_id not in roses_data:
                    roses_data[track_id] = {'id': track_id, 'diametro_cm': diam25, 'frames': 1}
                else:
                    roses_data[track_id]['frames'] += 1
                    # Guardamos el diámetro máximo detectado (mejor enfoque)
                    if diam25 > roses_data[track_id]['diametro_cm']:
                        roses_data[track_id]['diametro_cm'] = diam25
                
                # --- DIBUJAR (Visualización) ---
                # Círculo Azul (BGR: 255, 0, 0)
                cv2.circle(frame, (center_x, center_y), radius_px, (255, 0, 0), 3)
                
                # Texto ID
                cv2.putText(frame, f"ID: {track_id}", (x1, y1 - 25), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                
                # Texto Diámetro
                cv2.putText(frame, f"D: {roses_data[track_id]['diametro_cm']:.2f}cm", (x1, y1 - 5), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)

        # Escribir frame
        out.write(frame)

    # 4. Finalizar y Guardar Reporte
    cap.release()
    out.release()
    
    # Generar CSV
    df = pd.DataFrame(list(roses_data.values()))
    if not df.empty:
        df = df.sort_values(by='id')
        df.to_csv(output_csv_path, index=False)
    
    print(f"Procesamiento finalizado. Rosas únicas detectadas: {len(roses_data)}")
    
    # Retornamos los datos necesarios para guardar en la BD
    return {
        "rose_count": len(roses_data),
        "success": True
    }