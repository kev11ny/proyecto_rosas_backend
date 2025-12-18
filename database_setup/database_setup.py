#%% BLOQUE 1: Importaciones y Configuración
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

# Inicializamos una app "dummy" solo para configurar la base de datos ahora
app = Flask(__name__)

# Definimos que usaremos SQLite (un archivo local .db)
# Es ligero y perfecto para desarrollo.
basedir = os.path.abspath(os.getcwd())
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'rosas_database.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Inicializamos el objeto de Base de Datos
db = SQLAlchemy(app)

print("Configuración de BD lista.")

#%% BLOQUE 2: Definición del Modelo (La Tabla)
# Esta clase representa tu tabla en la base de datos
class Video(db.Model):
    __tablename__ = 'videos'

    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(100), nullable=False) # Nombre del video (ej: video1.mp4)
    processed_date = db.Column(db.DateTime, default=datetime.utcnow) # Fecha automática
    rose_count = db.Column(db.Integer, nullable=False) # Cantidad total de rosas únicas
    report_path = db.Column(db.String(200), nullable=True) # Ruta al CSV generado

    def __repr__(self):
        return f'<Video {self.filename} - Rosas: {self.rose_count}>'

print("Modelo 'Video' definido correctamente.")

#%% BLOQUE 3: Creación de la Base de Datos
# Este bloque crea físicamente el archivo 'rosas_database.db' y la tabla.
# NOTA: Ejecuta esto una sola vez para crear la BD.

with app.app_context():
    db.create_all()
    print("¡Base de datos y tablas creadas exitosamente!")
    
    # Verificamos que se creó el archivo
    if os.path.exists('rosas_database.db'):
        print(f"Archivo BD encontrado en: {os.path.join(basedir, 'rosas_database.db')}")

#%% BLOQUE 4: Prueba de Inserción (Opcional)
# Vamos a simular que guardamos un video procesado para ver si funciona.

with app.app_context():
    # Simulamos datos
    nuevo_registro = Video(
        filename="prueba_rosas.mp4",
        rose_count=15,
        report_path="/processed/reporte_v1.csv"
    )
    
    db.session.add(nuevo_registro)
    db.session.commit()
    
    print("Registro de prueba insertado.")
    
    # Leemos para confirmar
    video_leido = Video.query.first()
    print(f"Leído de la BD: {video_leido}")