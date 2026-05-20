from flask import Flask, request, jsonify
from main import handler
import json
from datetime import datetime

app = Flask(__name__)

def log(level, message, **kwargs):
    print(json.dumps({
        "timestamp": datetime.utcnow().isoformat(),
        "level": level,
        "message": message,
        **kwargs
    }))

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})

@app.route("/process", methods=["POST"])
def process():
    if "image" not in request.files:
        log("WARN", "Petición sin imagen")
        return jsonify({"status": "error", "message": "No se envió ninguna imagen"}), 400

    file = request.files["image"]
    image_bytes = file.read()
    filename = file.filename or "imagen.jpg"

    log("INFO", "Petición recibida", filename=filename, size_bytes=len(image_bytes))
    result = handler(image_bytes, filename)

    status_code = 200 if result["status"] == "ok" else 500
    return jsonify(result), status_code

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
