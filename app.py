# app.py
import os
from flask import Flask, request, jsonify, send_file
from werkzeug.utils import secure_filename
from datetime import datetime

# Importamos la configuración de BD y el Modelo (que hicimos en el paso anterior)
from flask_sqlalchemy import SQLAlchemy

# Importamos nuestro controlador (la lógica YOLO)
from controllers.processing_controller import procesar_video_logica

app = Flask(__name__)

# --- CONFIGURACIÓN ---
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
PROCESSED_FOLDER = os.path.join(BASE_DIR, 'processed')
MODEL_PATH = os.path.join(BASE_DIR, 'best.pt') # ASEGÚRATE DE PONER TU MODELO AQUÍ
DB_PATH = os.path.join(BASE_DIR, 'rosas_database.db')

# Crear carpetas si no existen
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PROCESSED_FOLDER, exist_ok=True)

# Config BD
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + DB_PATH
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Definición del Modelo (Misma que usamos en el setup, necesaria aquí)
class Video(db.Model):
    __tablename__ = 'videos'
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(100), nullable=False)
    processed_date = db.Column(db.DateTime, default=datetime.utcnow)
    rose_count = db.Column(db.Integer, nullable=False)
    report_path = db.Column(db.String(200), nullable=True)

# --- ENDPOINTS ---

@app.route('/api/process_video', methods=['POST'])
def upload_video():
    # 1. Validar que envíen archivo
    if 'video' not in request.files:
        return jsonify({'error': 'No se encontró el archivo de video'}), 400
    
    file = request.files['video']
    if file.filename == '':
        return jsonify({'error': 'Nombre de archivo vacío'}), 400

    if file:
        try:
            # 2. Guardar Video Entrada
            filename = secure_filename(file.filename)
            # Agregamos timestamp para que no se sobreescriban archivos con el mismo nombre
            unique_name = f"{int(datetime.now().timestamp())}_{filename}"
            input_path = os.path.join(UPLOAD_FOLDER, unique_name)
            file.save(input_path)
            
            # Definir rutas de salida
            output_video_name = f"proc_{unique_name}"
            output_csv_name = f"report_{unique_name}.csv"
            
            output_video_path = os.path.join(PROCESSED_FOLDER, output_video_name)
            output_csv_path = os.path.join(PROCESSED_FOLDER, output_csv_name)

            # 3. LLAMAR AL CONTROLADOR (YOLO)
            # Aquí es donde tu lógica trabaja
            stats = procesar_video_logica(
                input_path=input_path,
                output_video_path=output_video_path,
                output_csv_path=output_csv_path,
                model_path=MODEL_PATH
            )

            # 4. GUARDAR EN BASE DE DATOS
            nuevo_video = Video(
                filename=unique_name,
                rose_count=stats['rose_count'],
                report_path=output_csv_name # Guardamos solo el nombre para referencia
            )
            db.session.add(nuevo_video)
            db.session.commit()

            # 5. RESPONDER AL CLIENTE
            return jsonify({
                'message': 'Video procesado exitosamente',
                'video_id': nuevo_video.id,
                'rosas_detectadas': stats['rose_count'],
                'download_url_csv': f"/api/download/{output_csv_name}",
                'download_url_video': f"/api/download/{output_video_name}"
            }), 200

        except Exception as e:
            print(f"Error procesando: {str(e)}")
            return jsonify({'error': str(e)}), 500

@app.route('/api/download/<filename>', methods=['GET'])
def download_file(filename):
    """Endpoint auxiliar para descargar los resultados"""
    return send_file(os.path.join(PROCESSED_FOLDER, filename))

if __name__ == '__main__':
    # Creamos la tabla si no existe al arrancar
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)