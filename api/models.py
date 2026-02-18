from pydantic import BaseModel
from typing import List, Optional

class FileChunk(BaseModel):
    chunk_index: int
    chunk_text: str
    token_count: int

class FileData(BaseModel):
    url: str
    file_name: str
    file_type: str
    file_size: int
    extracted_text: str
    chunks: Optional[List[FileChunk]] = []
