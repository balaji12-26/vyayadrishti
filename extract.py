import json
import requests
import pytesseract
from PIL import Image

MODEL = "granite3.3:8b"   # check the exact Granite tag available in your Ollama install
FIELDS = ["month", "days", "conn", "contracted", "recorded", "units", "prev_reading",
          "pres_reading", "mf", "kwh", "kvah", "fixed_chg", "energy_chg", "duty",
          "other_levies", "arrears", "late_fee", "adjustments", "total"]


def read_bill(path: str) -> dict:
    text = pytesseract.image_to_string(Image.open(path))
    prompt = ("Extract these fields from the electricity bill text as JSON. "
              "Use null when a field is not printed. Do not guess.\n"
              f"Fields: {FIELDS}\n\nBill text:\n{text}")
    r = requests.post("http://localhost:11434/api/generate",
                      json={"model": MODEL, "prompt": prompt, "format": "json", "stream": False},
                      timeout=120)
    return json.loads(r.json()["response"])
