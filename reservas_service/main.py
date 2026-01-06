from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from reservas_service.config.settings import settings
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from . import crud, models, schemas

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ✅ Crear todas las tablas (incluyendo reserva_materiales)
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="API de Reservas",
    version="2.0",
    description="API para gestionar reservas con materiales asociados"
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/reservas/", response_model=schemas.ReservaResponse)
def crear_reserva(reserva: schemas.ReservaCreate, db: Session = Depends(get_db)):
    """Crea una nueva reserva con materiales opcionales"""
    try:
        print(f"📥 Recibiendo reserva: {reserva.dict()}")
        nueva = crud.create_reserva(db, reserva)
        return nueva
    except Exception as e:
        print(f"❌ Error al crear reserva: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/reservas/", response_model=list[schemas.ReservaResponse])
def obtener_reservas(db: Session = Depends(get_db)):
    return crud.get_all_reservas(db)

@app.get("/reservas/usuario/{usuario_id}/", response_model=list[schemas.ReservaResponse])
def obtener_reservas_usuario(usuario_id: int, db: Session = Depends(get_db)):
    return crud.get_reservas_usuario(db, usuario_id)

@app.get("/reservas/{reserva_id}", response_model=schemas.ReservaResponse)
def obtener_reserva(reserva_id: int, db: Session = Depends(get_db)):
    reserva = crud.get_reserva_by_id(db, reserva_id)
    if not reserva:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
    return reserva

@app.delete("/reservas/{reserva_id}")
def eliminar_reserva(reserva_id: int, db: Session = Depends(get_db)):
    if crud.delete_reserva(db, reserva_id):
        return {"message": "Reserva eliminada correctamente"}
    raise HTTPException(status_code=404, detail="Reserva no encontrada")

@app.put("/reservas/{reserva_id}", response_model=schemas.ReservaResponse)
def actualizar_reserva(reserva_id: int, datos: dict, db: Session = Depends(get_db)):
    reserva = crud.update_reserva(db, reserva_id, datos)
    if not reserva:
        raise HTTPException(status_code=404, detail="Reserva no encontrada")
    return reserva

@app.get("/")
def root():
    return {
        "message": "API de Reservas v2.0 - Con soporte para materiales",
        "endpoints": {
            "crear_reserva": "POST /reservas/",
            "listar_reservas": "GET /reservas/",
            "docs": "/docs"
        }
    }