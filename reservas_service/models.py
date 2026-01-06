from sqlalchemy import Column, Integer, String, Date, Time, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class Reserva(Base):
    __tablename__ = 'reservas'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    usuario_id = Column(Integer, nullable=False)
    recurso_id = Column(Integer, nullable=False)
    fecha = Column(Date, nullable=False)
    hora_inicio = Column(Time, nullable=False)
    hora_fin = Column(Time, nullable=False)
    estado = Column(String(50), default='activa')
    
    # Relación con materiales
    materiales = relationship(
        "ReservaMaterial", 
        back_populates="reserva",
        cascade="all, delete-orphan"
    )

class ReservaMaterial(Base):
    __tablename__ = 'reserva_materiales'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    reserva_id = Column(Integer, ForeignKey('reservas.id', ondelete='CASCADE'), nullable=False)
    recurso_id = Column(Integer, nullable=False)
    cantidad = Column(Integer, default=1)
    fecha_asignacion = Column(DateTime, default=datetime.now)
    
    # Relación inversa
    reserva = relationship("Reserva", back_populates="materiales")