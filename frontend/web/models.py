from django.db import models

# ============================================
# MODELO: USUARIO
# ============================================
class Usuario(models.Model):
    nombre = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)
    hashed_password = models.CharField(max_length=255)
    rol = models.CharField(max_length=50, default='estudiante')
    activo = models.BooleanField(default=True)

    class Meta:
        db_table = 'usuarios'
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'

    def __str__(self):
        return self.nombre

# ============================================
# MODELO: RECURSO
# ============================================
class Recurso(models.Model):
    TIPOS = [
        ('sala', 'Sala'),
        ('laboratorio', 'Laboratorio'),
        ('auditorio', 'Auditorio'),
        ('equipo', 'Equipo'),
        ('material', 'Material'),
    ]
    
    nombre = models.CharField(max_length=100)
    tipo = models.CharField(max_length=50, choices=TIPOS)
    descripcion = models.TextField(blank=True, null=True)
    estado = models.CharField(max_length=50, default='disponible')

    class Meta:
        db_table = 'recursos'
        verbose_name = 'Recurso'
        verbose_name_plural = 'Recursos'

    def __str__(self):
        return self.nombre

# ============================================
# MODELO: RESERVA
# ============================================
class Reserva(models.Model):
    usuario_id = models.IntegerField()
    recurso_id = models.IntegerField()
    fecha = models.DateField()
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    estado = models.CharField(max_length=50, default='activa')

    class Meta:
        db_table = 'reservas'
        verbose_name = 'Reserva'
        verbose_name_plural = 'Reservas'

    def __str__(self):
        return f"Reserva #{self.id} - Usuario {self.usuario_id}"

# ============================================
# MODELO: PASSWORD RESET TOKEN
# ============================================
class PasswordResetToken(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE)
    token = models.CharField(max_length=6)
    expira_en = models.DateTimeField()
    usado = models.BooleanField(default=False)
    creado_en = models.DateTimeField(auto_now_add=True)  # ← AGREGAR ESTA LÍNEA

    class Meta:
        db_table = 'password_reset_tokens'
        verbose_name = 'Token de Recuperación'
        verbose_name_plural = 'Tokens de Recuperación'

    def __str__(self):
        return f"Token para {self.usuario.email}"

# ============================================
# MODELO: RESERVA MATERIAL
# ============================================
class ReservaMaterial(models.Model):
    reserva = models.ForeignKey(
        Reserva,
        on_delete=models.CASCADE,
        related_name='materiales_asociados'
    )
    recurso = models.ForeignKey(
        Recurso,
        on_delete=models.CASCADE,
        related_name='reservas_que_lo_usan'
    )
    cantidad = models.IntegerField(default=1)
    fecha_asignacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'reserva_materiales'
        unique_together = ('reserva', 'recurso')
        verbose_name = 'Material de Reserva'
        verbose_name_plural = 'Materiales de Reserva'

    def __str__(self):
        return f"Reserva #{self.reserva_id} - {self.recurso.nombre}"