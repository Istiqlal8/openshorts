"""/api/products/*: the team's shared product-video library (self-host only)."""
import asyncio
import os
import uuid

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse

import product_videos
import team_identity

router = APIRouter()
MAX_UPLOAD_BYTES = int(os.environ.get("PRODUCT_MAX_UPLOAD_MB", "500")) * 1024 * 1024
_CHUNK = 1024 * 1024


def _self_host_only():
    # The library has no per-user scoping: it is one team's shelf. The hosted
    # (billing) mode serves strangers, so the routes do not exist there.
    if os.environ.get("BILLING_ENABLED", "").lower() in ("1", "true", "yes"):
        raise HTTPException(status_code=404, detail="Not found")


def _public(row):
    return {**{k: v for k, v in row.items() if k != "file"},
            "video_url": f"/api/products/{row['id']}/video"}


async def _save_upload(file: UploadFile) -> str:
    os.makedirs(product_videos.PRODUCTS_DIR, exist_ok=True)
    tmp = os.path.join(product_videos.PRODUCTS_DIR, f".upload-{uuid.uuid4().hex}.part")
    size = 0
    with open(tmp, "wb") as out:
        while chunk := await file.read(_CHUNK):
            size += len(chunk)
            if size > MAX_UPLOAD_BYTES:
                out.close()
                os.remove(tmp)
                raise HTTPException(status_code=413, detail=(
                    f"The video is larger than {MAX_UPLOAD_BYTES // (1024 * 1024)} MB."))
            out.write(chunk)
    return tmp


@router.get("/api/products")
async def list_products():
    _self_host_only()
    return {"products": [_public(r) for r in product_videos.list_products()]}


@router.post("/api/products")
async def add_product(request: Request, name: str = Form(""), file: UploadFile = File(...)):
    _self_host_only()
    tmp = await _save_upload(file)
    try:
        row = await asyncio.to_thread(product_videos.add_product, name, tmp,
                                      team_identity.member_email(request))
    except product_videos.ProductError as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return _public(row)


@router.delete("/api/products/{product_id}")
async def delete_product(product_id: str):
    _self_host_only()
    if not product_videos.delete_product(product_id):
        raise HTTPException(status_code=404, detail="Product not found")
    return {"success": True}


@router.get("/api/products/{product_id}/video")
async def product_video(product_id: str):
    _self_host_only()
    row = product_videos.get_product(product_id)
    if not row or not os.path.exists(product_videos.video_path(row)):
        raise HTTPException(status_code=404, detail="Product not found")
    return FileResponse(product_videos.video_path(row), media_type="video/mp4")
