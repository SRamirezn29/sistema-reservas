from sqlalchemy.orm import Session
from . import models, schemas

def create_reserva(db: Session, reserva: schemas.ReservaCreate):
    """Crea una reserva con sus materiales asociados"""
    try:
        # Crear la reserva principal
        nueva_reserva = models.Reserva(
            usuario_id=reserva.usuario_id,
            recurso_id=reserva.recurso_id,
            fecha=reserva.fecha,
            hora_inicio=reserva.hora_inicio,
            hora_fin=reserva.hora_fin,
            estado=reserva.estado
        )
        
        db.add(nueva_reserva)
        db.flush()  # Para obtener el ID sin hacer commit
        
        # Agregar materiales si existen
        if reserva.materiales:
            print(f"📦 Agregando {len(reserva.materiales)} materiales a la reserva")
            for material_id in reserva.materiales:
                material = models.ReservaMaterial(
                    reserva_id=nueva_reserva.id,
                    recurso_id=material_id,
                    cantidad=1
                )
                db.add(material)
        
        db.commit()
        db.refresh(nueva_reserva)
        print(f"✅ Reserva #{nueva_reserva.id} creada exitosamente")
        return nueva_reserva
        
    except Exception as e:
        print(f"❌ Error en create_reserva: {e}")
        db.rollback()
        raise e

def get_reservas_usuario(db: Session, usuario_id: int):
    """Obtiene reservas de un usuario con sus materiales"""
    return db.query(models.Reserva).filter(
        models.Reserva.usuario_id == usuario_id
    ).all()

def get_all_reservas(db: Session):
    """Obtiene todas las reservas con sus materiales"""
    return db.query(models.Reserva).all()

def get_reserva_by_id(db: Session, reserva_id: int):
    """Obtiene una reserva específica con sus materiales"""
    return db.query(models.Reserva).filter(
        models.Reserva.id == reserva_id
    ).first()

def delete_reserva(db: Session, reserva_id: int):
    """Elimina una reserva (los materiales se eliminan automáticamente por CASCADE)"""
    reserva = get_reserva_by_id(db, reserva_id)
    if reserva:
        db.delete(reserva)
        db.commit()
        print(f"✅ Reserva #{reserva_id} eliminada")
        return True
    return False

def update_reserva(db: Session, reserva_id: int, datos: dict):
    """Actualiza fecha/hora de una reserva"""
    reserva = get_reserva_by_id(db, reserva_id)
    if not reserva:
        return None
    
    if 'fecha' in datos:
        reserva.fecha = datos['fecha']
    if 'hora_inicio' in datos:
        reserva.hora_inicio = datos['hora_inicio']
    if 'hora_fin' in datos:
        reserva.hora_fin = datos['hora_fin']
    
    db.commit()
    db.refresh(reserva)
    print(f"✅ Reserva #{reserva_id} actualizada")
    return reserva