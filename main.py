import cv2
import numpy as np
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse

app = FastAPI(
    title="Macchina Gialla Detector API",
    description="Backend per verificare se un punto selezionato in una foto appartiene all'ellisse del giallo nello spazio HSV.",
    version="1.0.0"
)

# Abilita CORS per consentire richieste dal frontend (smartphone su rete locale)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- PARAMETRI DELL'ELLISSE DI TOLLERANZA HSV (I tuoi valori calibrati) ---
H0 = 26.0   # Centro del giallo in scala OpenCV (0-180)
S0 = 200.0  # Centro della saturazione in scala OpenCV (0-255)
A_H = 8.0   # Semi-asse orizzontale (tolleranza sulla Tonalità/Hue)
B_S = 80.0  # Semi-asse verticale (tolleranza sulla Saturazione)

# Serviamo la cartella static per l'interfaccia frontend HTML/JS
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def read_root():
    """Ritorna l'interfaccia utente web."""
    return FileResponse("static/index.html")

@app.post("/predict")
async def check_yellow(
    file: UploadFile = File(...),
    x: int = Form(...),
    y: int = Form(...)
):
    """
    Riceve un'immagine e le coordinate (x, y) del punto selezionato.
    Analizza la regione intorno al punto e calcola se rientra nell'ellisse del giallo HSV.
    """
    # 1. Lettura dei byte dell'immagine caricata
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        raise HTTPException(status_code=400, detail="Immagine non valida o corrotta.")

    img_h, img_w, _ = img.shape

    # Verifichiamo che le coordinate x, y siano all'interno dei bordi dell'immagine
    if x < 0 or x >= img_w or y < 0 or y >= img_h:
        raise HTTPException(status_code=400, detail=f"Coordinate ({x}, {y}) fuori dai limiti dell'immagine ({img_w}x{img_h}).")

    # 2. Conversione da BGR (standard OpenCV) a HSV
    hsv_img = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

    # 3. Estrazione di una Regione di Interesse (ROI) di 10x10 pixel attorno a (x, y)
    roi_radius = 15
    y1, y2 = max(0, y - roi_radius), min(img_h, y + roi_radius + 1)
    x1, x2 = max(0, x - roi_radius), min(img_w, x + roi_radius + 1)

    roi = hsv_img[y1:y2, x1:x2]

    # 4. Calcolo della media di Hue (H), Saturation (S) e Value (V) nella ROI
    mean_h = float(np.mean(roi[:, :, 0]))
    mean_s = float(np.mean(roi[:, :, 1]))
    mean_v = float(np.mean(roi[:, :, 2]))

    # 5. Calcolo della formula dell'ellisse: ((H - H0)^2 / A_H^2) + ((S - S0)^2 / B_S^2) <= 1
    score = ((mean_h - H0) ** 2 / (A_H ** 2)) + ((mean_s - S0) ** 2 / (B_S ** 2))
    is_yellow = bool(score <= 1.0)

    # Messaggio di feedback dettagliato per il giocatore
    if is_yellow:
        message = "🚗 MACCHINA GIALLA! Il colore rientra nell'ellisse!"
    else:
        if abs(mean_h - H0) > A_H:
            message = "❌ Non è giallo: la tonalità sfocia troppo nell'arancione o nel verde."
        elif mean_s < (S0 - B_S):
            message = "❌ Non è giallo: il colore è troppo sbiadito, grigio o bianco."
        else:
            message = "❌ Fuori dall'ellisse del giallo."

    return {
        "is_yellow": is_yellow,
        "score": round(score, 4),
        "hue": round(mean_h, 2),
        "saturation": round(mean_s, 2),
        "value": round(mean_v, 2),
        "message": message,
        "target_coords": {"x": x, "y": y}
    }

if __name__ == "__main__":
    import uvicorn
    # Avvia il server accessibile da qualsiasi dispositivo nella stessa rete Wi-Fi (0.0.0.0)
    uvicorn.run(app, host="0.0.0.0", port=8000)