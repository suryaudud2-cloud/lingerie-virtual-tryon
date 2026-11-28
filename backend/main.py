# Python, backend/main.py, Python 3.11, FastAPI + Google Gemini Image API
import asyncio
import io
import os
import uuid
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from google import genai
from google.genai import types
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

APP_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", str(APP_DIR / "outputs")))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

MODEL_NAME = os.getenv("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")
MAX_IMAGE_BYTES = 10 * 1024 * 1024
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}

app = FastAPI(title="Lingerie Virtual Try-On API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.mount("/outputs", StaticFiles(directory=str(OUTPUT_DIR)), name="outputs")


class RevisionRequest(BaseModel):
    image_url: str = Field(min_length=1, max_length=2048)
    prompt: str = Field(min_length=3, max_length=1000)


def get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="Backend belum dikonfigurasi. Tambahkan GEMINI_API_KEY pada environment hosting.",
        )
    return genai.Client(api_key=api_key)


async def read_image(upload: UploadFile) -> Image.Image:
    if upload.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(status_code=415, detail="Format gambar harus JPEG, PNG, atau WEBP.")
    raw = await upload.read(MAX_IMAGE_BYTES + 1)
    if len(raw) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Ukuran setiap gambar maksimal 10 MB.")
    try:
        image = Image.open(io.BytesIO(raw))
        image.verify()
        image = Image.open(io.BytesIO(raw)).convert("RGB")
        if image.width < 256 or image.height < 256:
            raise HTTPException(status_code=400, detail="Resolusi gambar minimal 256 x 256 piksel.")
        if image.width * image.height > 25_000_000:
            raise HTTPException(status_code=400, detail="Resolusi gambar terlalu besar.")
        return image
    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(status_code=400, detail="File gambar tidak valid.")


def extract_generated_image(response) -> bytes:
    for candidate in response.candidates or []:
        for part in candidate.content.parts or []:
            inline_data = getattr(part, "inline_data", None)
            if inline_data and inline_data.data:
                return inline_data.data
    raise HTTPException(
        status_code=502,
        detail="Model tidak mengembalikan gambar. Coba prompt atau foto yang berbeda.",
    )


async def generate_image(contents) -> bytes:
    client = get_client()
    try:
        response = await asyncio.to_thread(
            client.models.generate_content,
            model=MODEL_NAME,
            contents=contents,
            config=types.GenerateContentConfig(response_modalities=["TEXT", "IMAGE"]),
        )
        return extract_generated_image(response)
    except HTTPException:
        raise
    except Exception as exc:
        # Do not expose provider credentials or raw upstream errors to clients.
        raise HTTPException(status_code=502, detail=f"Pemrosesan gambar gagal: {type(exc).__name__}")


def save_result(image_bytes: bytes, request: Request) -> dict:
    filename = f"{uuid.uuid4().hex}.png"
    path = OUTPUT_DIR / filename
    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            image.convert("RGB").save(path, format="PNG", optimize=True)
    except (UnidentifiedImageError, OSError):
        raise HTTPException(status_code=502, detail="Model menghasilkan data gambar yang tidak valid.")
    return {"result_url": str(request.base_url).rstrip("/") + f"/outputs/{filename}"}


@app.get("/health")
async def health():
    return {"status": "ok", "model": MODEL_NAME, "api_key_configured": bool(os.getenv("GEMINI_API_KEY"))}


@app.post("/try-on")
async def try_on(
    request: Request,
    model: UploadFile = File(...),
    product: UploadFile = File(...),
):
    model_image, product_image = await asyncio.gather(read_image(model), read_image(product))
    prompt = (
        "Create a realistic, tasteful, non-explicit fashion e-commerce virtual try-on image. "
        "The first image is the consenting adult model; the second image is the garment product reference. "
        "Show the adult model wearing the referenced garment as a catalog fashion photograph. "
        "Preserve the adult model's recognizable face, body proportions, pose, and background as closely as possible. "
        "Match the garment's design, color, fabric, pattern, straps, seams, and cut to the product reference. "
        "The garment must provide opaque, complete intimate coverage; no nudity, transparent exposure, or sexualized pose. "
        "Do not add text, logos, watermarks, or extra people. If the request cannot be completed safely, do not generate an image."
    )
    image_bytes = await generate_image([prompt, model_image, product_image])
    return save_result(image_bytes, request)


@app.post("/revise")
async def revise(body: RevisionRequest, request: Request):
    target = urlparse(body.image_url)
    own = urlparse(str(request.base_url))
    if target.scheme != "https" and target.hostname not in {"localhost", "127.0.0.1"}:
        raise HTTPException(status_code=400, detail="URL gambar harus menggunakan HTTPS.")
    if target.netloc != own.netloc or not target.path.startswith("/outputs/"):
        raise HTTPException(status_code=400, detail="Revisi hanya menerima gambar hasil dari backend ini.")
    filename = Path(target.path).name
    if not filename.endswith(".png") or not filename[:-4].isalnum():
        raise HTTPException(status_code=400, detail="Referensi gambar tidak valid.")
    image_path = OUTPUT_DIR / filename
    if not image_path.is_file():
        raise HTTPException(status_code=404, detail="Gambar hasil tidak ditemukan atau sudah kedaluwarsa.")
    try:
        with Image.open(image_path) as source:
            source_image = source.convert("RGB")
    except OSError:
        raise HTTPException(status_code=400, detail="Gambar hasil tidak dapat dibaca.")

    prompt = (
        "Revise this non-explicit adult fashion catalog virtual try-on image according to this instruction: "
        + body.prompt
        + ". Preserve the adult subject's identity and realistic appearance. Keep intimate coverage opaque and complete. "
        "Do not create nudity, transparent exposure, or sexualized posing."
    )
    image_bytes = await generate_image([prompt, source_image])
    return save_result(image_bytes, request)
