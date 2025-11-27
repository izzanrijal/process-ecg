from fastapi import FastAPI, Header, HTTPException, Depends, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
import os
import uuid
from dotenv import load_dotenv
from .utils import generate_ecg_images

load_dotenv()

API_TOKEN = os.getenv("API_TOKEN")

app = FastAPI()

# Create static directory if it doesn't exist
STATIC_DIR = "static"
os.makedirs(STATIC_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

class ECGData(BaseModel):
    sample_rate_hz: int
    samples: List[int]

async def verify_token(x_token: Optional[str] = Header(None)):
    if x_token != API_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid X-Token header")
    return x_token

@app.post("/process-ecg", dependencies=[Depends(verify_token)])
async def process_ecg(data: ECGData, request: Request):
    try:
        request_id = str(uuid.uuid4())
        filenames = generate_ecg_images(data.dict(), STATIC_DIR, request_id)
        
        base_url = str(request.base_url).rstrip("/")
        image_urls = [f"{base_url}/static/{fname}" for fname in filenames]
        
        return {"images": image_urls}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
