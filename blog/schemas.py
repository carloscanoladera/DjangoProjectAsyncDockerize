from ninja import Schema
from datetime import datetime

# --- ESQUEMAS RELACIONALES ---
class UserSchema(Schema):
    username: str

# --- ESQUEMAS DE SALIDA (GET) ---
class PostOutSchema(Schema):
    id: int
    title: str
    content: str
    date_posted: datetime
    author: UserSchema  # Mapeo automático de la relación con el usuario

# --- ESQUEMAS DE ENTRADA (POST) ---
class PostInSchema(Schema):
    title: str
    content: str

class SuccessSchema(Schema):
    success: bool
    message: str
    post_id: int