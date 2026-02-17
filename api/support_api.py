from fastapi import APIRouter
from fastapi.responses import JSONResponse
import os
import json

router = APIRouter(prefix="/support", tags=["Support"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUPPORT_FILE = os.path.join(BASE_DIR, "database", "support_contacts.json")


@router.get("/")
def get_support_contacts():
    with open(SUPPORT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    return JSONResponse(content={
        "type": "support",
        "data": data
    })
