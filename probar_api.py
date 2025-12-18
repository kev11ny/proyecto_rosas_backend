import requests

# Esta es la dirección de tu servidor local
url = 'http://127.0.0.1:5000/api/process_video'

# Nombre del video que pusiste en la carpeta
video_filename = 'video_prueba.mp4'

print(f"Enviando '{video_filename}' a la IA... Paciencia, esto puede tardar unos segundos...")

# Abrimos el video y lo enviamos
with open(video_filename, 'rb') as f:
    files = {'video': f}
    try:
        response = requests.post(url, files=files)

        print("\n--- RESULTADO DEL SERVIDOR ---")
        print(f"Código de estado: {response.status_code}") # 200 es Éxito
        print("Datos recibidos:", response.json())
    except Exception as e:
        print("Error conectando:", e)