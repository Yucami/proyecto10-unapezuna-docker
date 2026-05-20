import json
import logging
import boto3
import os
from PIL import Image, ImageDraw, ImageFont
import urllib.request
import io
import uuid
from datetime import datetime

# Logger estructurado
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def log(level, message, **kwargs):
    print(json.dumps({
        "timestamp": datetime.utcnow().isoformat(),
        "level": level,
        "message": message,
        **kwargs
    }))

s3 = boto3.client("s3", region_name="us-east-1")
BUCKET = os.environ.get("S3_BUCKET", "unapezuna-fotos")
WATERMARK_PATH = "/app/watermark.png"

def process_image(image_bytes):
    img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")

    # Redimensionar máximo 1200px manteniendo proporción
    img.thumbnail((1200, 1200), Image.LANCZOS)

    # Cargar watermark
    watermark = Image.open(WATERMARK_PATH).convert("RGBA")

    # Redimensionar watermark al 20% del ancho de la imagen
    wm_width = int(img.width * 0.20)
    wm_ratio = wm_width / watermark.width
    wm_height = int(watermark.height * wm_ratio)
    watermark = watermark.resize((wm_width, wm_height), Image.LANCZOS)

    # Posición: esquina inferior derecha con margen
    margin = 20
    position = (img.width - wm_width - margin, img.height - wm_height - margin)

    # Superponer watermark
    img.paste(watermark, position, watermark)

    # Convertir a RGB para guardar como JPEG
    final = img.convert("RGB")
    output = io.BytesIO()
    final.save(output, format="JPEG", quality=85)
    output.seek(0)
    return output

def handler(image_bytes, filename):
    try:
        log("INFO", "Procesando imagen", filename=filename)
        processed = process_image(image_bytes)
        key = f"processed/{uuid.uuid4()}-{filename}"
        s3.put_object(
            Bucket=BUCKET,
            Key=key,
            Body=processed,
            ContentType="image/jpeg"
        )
        url = f"https://{BUCKET}.s3.amazonaws.com/{key}"
        log("INFO", "Imagen procesada y subida", key=key)
        return {"status": "ok", "url": url}
    except Exception as e:
        log("ERROR", "Error procesando imagen", error=str(e))
        return {"status": "error", "message": str(e)}
