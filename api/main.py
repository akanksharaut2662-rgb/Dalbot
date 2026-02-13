from fastapi import FastAPI
from api.models import FileData
from api.utils import save_file_to_db, chunk_text

app = FastAPI(title="File Content API")

@app.post("/files/save")
def save_file(file: FileData):
    # Generate chunks if not provided
    if not file.chunks and file.extracted_text:
        file.chunks = chunk_text(file.extracted_text)
    success = save_file_to_db(file.dict())
    return {"success": success, "url": file.url}
