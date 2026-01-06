from pydantic import BaseModel
from datetime import date, time
from typing import Optional, List

class MaterialResponse(BaseModel):
    id: int
    reserva_id: int
    recurso_id: int
    cantidad: int
    
    class Config:
        from_attributes = True

class ReservaCreate(BaseModel):
    usuario_id: int
    recurso_id: int
    fecha: date
    hora_inicio: time
    hora_fin: time
    estado: str = 'activa'
    materiales: Optional[List[int]] = []  # ← NUEVO: Lista de IDs de materiales

class ReservaUpdate(BaseModel):
    fecha: date | None = None
    hora_inicio: time | None = None
    hora_fin: time | None = None

class ReservaResponse(BaseModel):
    id: int
    usuario_id: int
    recurso_id: int
    fecha: date
    hora_inicio: time
    hora_fin: time
    estado: str
    materiales: List[MaterialResponse] = []  # ← NUEVO
    
    class Config:
        from_attributes = True