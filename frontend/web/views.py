import requests
from concurrent.futures import ThreadPoolExecutor
from django.shortcuts import render, redirect
from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
import secrets
import string
from datetime import date
from .models import Usuario, Recurso, Reserva, PasswordResetToken

# ============================================
# CONFIGURACIÓN DE MICROSERVICIOS
# ============================================
MICROSERVICES = {
    'usuarios': 'http://localhost:8000',      
    'recursos': 'http://localhost:8001',       
    'reservas': 'http://localhost:8002',      
    'disponibilidad': 'http://localhost:8004', 
    'reportes': 'http://localhost:8003'       
}

# ============================================
# CLIENTE DE MICROSERVICIOS
# ============================================
class MicroserviceClient:
    def __init__(self):
        self.session = requests.Session()

    def obtener_recursos(self):
        """Obtiene todos los recursos del microservicio"""
        try:
            response = self.session.get(f"{MICROSERVICES['recursos']}/recursos/", timeout=5)
            if response.status_code == 200:
                return response.json()
            return []
        except requests.exceptions.RequestException:
            return []
    
    def crear_recurso(self, recurso_data):
        """Crea un nuevo recurso"""
        try:
            response = self.session.post(
                f"{MICROSERVICES['recursos']}/recursos/", 
                json=recurso_data,
                timeout=5
            )
            if response.status_code == 200:
                return {'success': True, 'recurso': response.json()}
            try:
                error_msg = response.json().get('detail', 'Error desconocido')
            except:
                error_msg = response.text
            return {'success': False, 'error': f'Error: {error_msg}'}
        except requests.exceptions.RequestException as e:
            return {'success': False, 'error': f'Error de conexión: {str(e)}'}

    def eliminar_recurso(self, recurso_id):
        """Elimina un recurso"""
        try:
            response = self.session.delete(
                f"{MICROSERVICES['recursos']}/recursos/{recurso_id}",
                timeout=5
            )
            if response.status_code == 200:
                return {'success': True}
            try:
                error_msg = response.json().get('detail', 'Error desconocido')
            except:
                error_msg = response.text
            return {'success': False, 'error': f'Error: {error_msg}'}
        except requests.exceptions.RequestException as e:
            return {'success': False, 'error': f'Error de conexión: {str(e)}'}

    def crear_reserva(self, reserva_data):
        """Crea una nueva reserva"""
        try:
            response = self.session.post(
                f"{MICROSERVICES['reservas']}/reservas/", 
                json=reserva_data,
                timeout=5
            )
            if response.status_code == 200:
                return {'success': True, 'reserva': response.json()}
            try:
                error_msg = response.json().get('detail', 'Error desconocido')
            except:
                error_msg = response.text
            return {'success': False, 'error': f'Error: {error_msg}'}
        except requests.exceptions.RequestException as e:
            return {'success': False, 'error': f'Error de conexión: {str(e)}'}
    
    def cancelar_reserva(self, reserva_id):
        """Elimina una reserva (DELETE)"""
        try:
            response = self.session.delete(
                f"{MICROSERVICES['reservas']}/reservas/{reserva_id}",
                timeout=5
            )
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def actualizar_reserva(self, reserva_id, datos):
        """Actualiza fecha/hora de una reserva (PUT)"""
        try:
            response = self.session.put(
                f"{MICROSERVICES['reservas']}/reservas/{reserva_id}",
                json=datos,
                timeout=5
            )
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def obtener_reservas_usuario(self, usuario_id):
        """Obtiene reservas de un usuario específico"""
        try:
            response = self.session.get(
                f"{MICROSERVICES['reservas']}/reservas/usuario/{usuario_id}/",
                timeout=5
            )
            if response.status_code == 200:
                return response.json()
            return []
        except requests.exceptions.RequestException:
            return []

    def obtener_todas_reservas(self):
        """Obtiene todas las reservas (admin)"""
        try:
            response = self.session.get(
                f"{MICROSERVICES['reservas']}/reservas/",
                timeout=5
            )
            if response.status_code == 200:
                return response.json()
            return []
        except requests.exceptions.RequestException:
            return []
    
    def verificar_disponibilidad(self, recurso_id, fecha, hora_inicio, hora_fin):
        """Verifica disponibilidad de un recurso"""
        try:
            params = {
                'recurso_id': recurso_id,
                'fecha': fecha,
                'hora_inicio': hora_inicio,
                'hora_fin': hora_fin
            }
            response = self.session.get(
                f"{MICROSERVICES['disponibilidad']}/disponibilidad/check/",
                params=params,
                timeout=5
            )
            if response.status_code == 200:
                return response.json()
            return {'disponible': False, 'error': 'Error verificando disponibilidad'}
        except requests.exceptions.RequestException as e:
            return {'disponible': False, 'error': f'Error de conexión: {str(e)}'}
    
    def login_usuario(self, email, password):
        """Login de usuario"""
        try:
            response = self.session.post(
                f"{MICROSERVICES['usuarios']}/usuarios/login",
                json={'email': email, 'password': password},
                timeout=5
            )
            if response.status_code == 200:
                return {'success': True, 'usuario': response.json()}
            return {'success': False, 'error': 'Credenciales incorrectas'}
        except requests.exceptions.RequestException as e:
            return {'success': False, 'error': f'Error de conexión: {str(e)}'}
    
    def registrar_usuario(self, datos_usuario):
        """Registra un nuevo usuario"""
        try:
            response = self.session.post(
                f"{MICROSERVICES['usuarios']}/usuarios/registro",
                json=datos_usuario,
                timeout=5
            )
            if response.status_code == 200:
                return {'success': True, 'usuario': response.json()}
            try:
                detail = response.json().get('detail')
                msg = str(detail) if detail else "Error en el registro"
            except:
                msg = "Error desconocido en el servidor"
            return {'success': False, 'error': msg}
        except requests.exceptions.RequestException as e:
            return {'success': False, 'error': f'Error de conexión: {str(e)}'}

# ============================================
# VISTA: HOME
# ============================================
def home(request):
    """Página principal con Galería y Productos"""
    ms_client = MicroserviceClient()
    recursos_data = ms_client.obtener_recursos()
    
    if not recursos_data:
        recursos = Recurso.objects.all()
        recursos_data = [
            {
                'id': r.id, 
                'nombre': r.nombre, 
                'tipo': r.tipo, 
                'descripcion': r.descripcion
            } 
            for r in recursos
        ]
    
    return render(request, 'web/home.html', {
        'recursos': recursos_data,
        'user': request.session.get('user')
    })

# ============================================
# VISTAS: PASSWORD RESET
# ============================================
def password_reset_request(request):
    """Solicitud de recuperación de contraseña"""
    if request.method == 'POST':
        email = request.POST.get('email')
        try:
            usuario = Usuario.objects.get(email=email, activo=True)
            token = ''.join(secrets.choice(string.digits) for _ in range(6))
            expira_en = timezone.now() + timezone.timedelta(minutes=15)
            
            PasswordResetToken.objects.create(
                usuario=usuario,
                token=token,
                expira_en=expira_en
            )
            
            subject = 'Código de Recuperación - Sistema de Reservas'
            message = f'''Hola {usuario.nombre},
            
Tu código de verificación es: {token}

Úsalo para restablecer tu contraseña. Este código expira en 15 minutos.
            '''
            
            send_mail(
                subject, 
                message, 
                settings.DEFAULT_FROM_EMAIL, 
                [usuario.email], 
                fail_silently=False
            )
            
            request.session['reset_email'] = usuario.email
            return redirect('password_reset_confirm')
            
        except Usuario.DoesNotExist:
            request.session['reset_email'] = email
            return redirect('password_reset_confirm')
    
    return render(request, 'web/password_reset_request.html')

def password_reset_confirm(request, token=None):
    """Confirmación y cambio de contraseña"""
    email = request.session.get('reset_email')
    
    if not email:
        return redirect('password_reset_request')
        
    if request.method == 'POST':
        codigo_input = request.POST.get('token')
        password = request.POST.get('password')
        confirm = request.POST.get('confirm_password')
        
        if password != confirm:
            return render(request, 'web/password_reset_confirm.html', {
                'error': 'Las contraseñas no coinciden', 
                'email': email
            })
        
        try:
            usuario = Usuario.objects.get(email=email, activo=True)
            token_valido = PasswordResetToken.objects.filter(
                usuario=usuario,
                token=codigo_input,
                usado=False,
                expira_en__gt=timezone.now()
            ).last()
            
            if not token_valido:
                return render(request, 'web/password_reset_confirm.html', {
                    'error': 'Código inválido o expirado', 
                    'email': email
                })
            
            usuario.hashed_password = make_password(password)
            usuario.save()
            
            token_valido.usado = True
            token_valido.save()
            
            del request.session['reset_email']
            return render(request, 'web/password_reset_complete.html')
            
        except Usuario.DoesNotExist:
            return render(request, 'web/password_reset_confirm.html', {
                'error': 'Usuario no encontrado', 
                'email': email
            })
            
    return render(request, 'web/password_reset_confirm.html', {'email': email})

# ============================================
# VISTA: LOGIN
# ============================================
def login_view(request):
    """Vista de inicio de sesión"""
    if request.session.get('user'):
        return redirect('dashboard')
    
    ms_client = MicroserviceClient()
    
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        try:
            # Intentar login con BD local de Django
            usuario = Usuario.objects.get(email=email, activo=True)
            if check_password(password, usuario.hashed_password):
                request.session['user'] = {
                    'id': usuario.id,
                    'nombre': usuario.nombre,
                    'email': usuario.email,
                    'rol': usuario.rol
                }
                return redirect('dashboard')
            else:
                return render(request, 'web/login.html', {
                    'error': 'Credenciales incorrectas'
                })
                
        except Usuario.DoesNotExist:
            # Intentar login con microservicio
            resultado = ms_client.login_usuario(email, password)
            if resultado['success']:
                usuario = resultado['usuario']
                request.session['user'] = {
                    'id': usuario['id'],
                    'nombre': usuario['nombre'],
                    'email': usuario['email'],
                    'rol': usuario.get('rol', 'estudiante')
                }
                return redirect('dashboard')
            else:
                return render(request, 'web/login.html', {
                    'error': resultado.get('error', 'Credenciales incorrectas')
                })
    
    return render(request, 'web/login.html')

# ============================================
# VISTA: REGISTRO
# ============================================
def registro_view(request):
    """Vista de registro de usuario"""
    if request.session.get('user'):
        return redirect('dashboard')
    
    ms_client = MicroserviceClient()
    
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        email = request.POST.get('email')
        telefono = request.POST.get('telefono')
        password = request.POST.get('password')
        confirm = request.POST.get('confirm_password')
        rol = request.POST.get('rol', 'estudiante')
        
        if password != confirm:
            return render(request, 'web/registro.html', {
                'error': 'Contraseñas no coinciden', 
                'form_data': request.POST
            })
        
        # Enviar datos al microservicio
        datos_usuario = {
            'nombre': nombre,
            'email': email,
            'telefono': telefono,
            'password': password
        }
        
        resultado = ms_client.registrar_usuario(datos_usuario)
        
        if resultado['success']:
            usuario = resultado['usuario']
            request.session['user'] = {
                'id': usuario['id'],
                'nombre': usuario['nombre'],
                'email': usuario['email'],
                'rol': usuario.get('rol', rol)
            }
            return redirect('dashboard')
        else:
            return render(request, 'web/registro.html', {
                'error': resultado['error'], 
                'form_data': request.POST
            })
    
    return render(request, 'web/registro.html')

# ============================================
# VISTA: DASHBOARD
# ============================================
def dashboard(request):
    """Dashboard principal - muestra información del usuario y estadísticas"""
    user = request.session.get('user')
    if not user:
        return redirect('login')
    
    ms_client = MicroserviceClient()
    recursos_data = []
    reservas_data = []
    
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            future_recursos = executor.submit(ms_client.obtener_recursos)
            
            if user.get('rol') == 'admin':
                future_reservas = executor.submit(ms_client.obtener_todas_reservas)
            else:
                future_reservas = executor.submit(ms_client.obtener_reservas_usuario, user['id'])
            
            recursos_data = future_recursos.result()
            reservas_data = future_reservas.result()
    except Exception:
        pass

    # Fallback a BD local si microservicios fallan
    if not recursos_data:
        recursos = Recurso.objects.all()
        recursos_data = [
            {
                'id': r.id, 
                'nombre': r.nombre, 
                'tipo': r.tipo, 
                'estado': r.estado
            } 
            for r in recursos
        ]
    
    if not reservas_data:
        if user.get('rol') == 'admin':
            reservas_local = Reserva.objects.all()
        else:
            reservas_local = Reserva.objects.filter(usuario_id=user['id'])
        reservas_data = [
            {
                'id': r.id, 
                'recurso_id': r.recurso_id, 
                'fecha': r.fecha, 
                'hora_inicio': r.hora_inicio, 
                'estado': r.estado
            } 
            for r in reservas_local
        ]

    # Enriquecer reservas con información de recursos
    recursos_map = {r['id']: r for r in recursos_data}
    reservas_enriquecidas = []

    for reserva in reservas_data:
        r_dict = reserva if isinstance(reserva, dict) else {
            'id': reserva.id, 
            'recurso_id': reserva.recurso_id,
            'fecha': reserva.fecha,
            'hora_inicio': reserva.hora_inicio,
            'hora_fin': reserva.hora_fin,
            'estado': reserva.estado
        }
        
        recurso = recursos_map.get(r_dict.get('recurso_id'))
        
        if recurso:
            r_dict['recurso_nombre'] = recurso['nombre']
            r_dict['recurso_tipo'] = recurso['tipo']
        else:
            r_dict['recurso_nombre'] = 'Recurso no encontrado'
            r_dict['recurso_tipo'] = 'desconocido'
            
        reservas_enriquecidas.append(r_dict)
    
    context = {
        'user': user,
        'recursos': recursos_data,
        'reservas': reservas_enriquecidas,
        'total_recursos': len(recursos_data),
        'total_reservas': len(reservas_enriquecidas),
        'recursos_disponibles': len([r for r in recursos_data if r.get('estado') == 'disponible'])
    }
    
    return render(request, 'web/dashboard.html', context)

# ============================================
# VISTA: RECURSOS
# ============================================
def recursos_view(request):
    """Vista de recursos disponibles"""
    user = request.session.get('user')
    if not user:
        return redirect('login')
    
    ms_client = MicroserviceClient()
    recursos_data = ms_client.obtener_recursos()
    
    if not recursos_data:
        recursos = Recurso.objects.all()
        recursos_data = [
            {
                'id': r.id, 
                'nombre': r.nombre, 
                'tipo': r.tipo, 
                'estado': r.estado,
                'descripcion': r.descripcion
            } 
            for r in recursos
        ]
    
    return render(request, 'web/recursos.html', {
        'user': user, 
        'recursos': recursos_data
    })

# ============================================
# VISTA: MIS RESERVAS
# ============================================
def reservas_view(request):
    """Vista de reservas del usuario"""
    user = request.session.get('user')
    if not user:
        return redirect('login')
    
    ms_client = MicroserviceClient()
    
    with ThreadPoolExecutor(max_workers=2) as executor:
        future_recursos = executor.submit(ms_client.obtener_recursos)
        future_reservas = executor.submit(ms_client.obtener_reservas_usuario, user['id'])
        recursos_data = future_recursos.result() or []
        reservas_data = future_reservas.result() or []
        
    recursos_map = {r['id']: r for r in recursos_data}
    reservas_enriquecidas = []
    
    for reserva in reservas_data:
        r_dict = reserva.copy() if isinstance(reserva, dict) else reserva.__dict__
        recurso = recursos_map.get(r_dict.get('recurso_id'))
        if recurso:
            r_dict['recurso_nombre'] = recurso['nombre']
            r_dict['recurso_tipo'] = recurso['tipo']
        else:
            r_dict['recurso_nombre'] = 'Desconocido'
            r_dict['recurso_tipo'] = '-'
        reservas_enriquecidas.append(r_dict)

    return render(request, 'web/reservas.html', {
        'user': user, 
        'reservas': reservas_enriquecidas
    })

# ============================================
# VISTA: NUEVA RESERVA
# ============================================
def nueva_reserva_view(request):
    """Vista para crear una nueva reserva"""
    print("=" * 80)
    print(" NUEVA_RESERVA_VIEW EJECUTADA ")
    print("=" * 80)
    
    user = request.session.get('user')
    if not user:
        return redirect('login')
    
    print(f"👤 Usuario: {user}")
    
    ms_client = MicroserviceClient()
    today_str = date.today().strftime('%Y-%m-%d')
    
    if request.method == 'POST':
        recurso_id = request.POST.get('recurso_id')
        fecha = request.POST.get('fecha')
        hora_inicio = request.POST.get('hora_inicio')
        hora_fin = request.POST.get('hora_fin')
        materiales = request.POST.getlist('materiales[]')  # ← Ya está aquí ✅
        
        # Verificar disponibilidad
        disponibilidad = ms_client.verificar_disponibilidad(
            recurso_id, fecha, hora_inicio, hora_fin
        )
        
        if not disponibilidad.get('disponible', False):
            recursos_data = ms_client.obtener_recursos()
            if not recursos_data:
                recursos_data = [
                    {
                        'id': r.id,
                        'nombre': r.nombre,
                        'tipo': r.tipo,
                        'descripcion': r.descripcion,
                        'estado': r.estado
                    }
                    for r in Recurso.objects.all()
                ]
            
            return render(request, 'web/nueva_reserva.html', {
                'user': user, 
                'recursos': recursos_data, 
                'error': disponibilidad.get('mensaje', 'Horario no disponible'),
                'today': today_str
            })
        
        # ✅ CREAR RESERVA CON MATERIALES
        reserva_data = {
            'usuario_id': user['id'],
            'recurso_id': int(recurso_id),
            'fecha': fecha,
            'hora_inicio': hora_inicio,
            'hora_fin': hora_fin,
            'estado': 'activa',
            'materiales': [int(m) for m in materiales]  # ← ESTA ES LA LÍNEA NUEVA ✅
        }
        
        resultado = ms_client.crear_reserva(reserva_data)
        
        if resultado['success']:
            # Log de materiales
            if materiales:
                print(f"✅ Reserva creada con {len(materiales)} materiales: {materiales}")
            else:
                print(f"✅ Reserva creada sin materiales adicionales")
            return redirect('reservas')
        else:
            recursos_data = ms_client.obtener_recursos()
            if not recursos_data:
                recursos_data = [
                    {
                        'id': r.id,
                        'nombre': r.nombre,
                        'tipo': r.tipo,
                        'descripcion': r.descripcion,
                        'estado': r.estado
                    }
                    for r in Recurso.objects.all()
                ]
            
            return render(request, 'web/nueva_reserva.html', {
                'user': user, 
                'recursos': recursos_data, 
                'error': resultado['error'],
                'today': today_str
            })
    
    # ✅ GET REQUEST - Cargar recursos
    print("📊 Intentando obtener recursos del microservicio...")
    recursos_data = ms_client.obtener_recursos()
    
    print(f"📊 Recursos del microservicio: {len(recursos_data) if recursos_data else 0}")
    
    if not recursos_data:
        print("⚠️ Microservicio no respondió, usando BD local...")
        try:
            recursos_local = Recurso.objects.all()
            recursos_data = [
                {
                    'id': r.id,
                    'nombre': r.nombre,
                    'tipo': r.tipo,
                    'descripcion': r.descripcion,
                    'estado': r.estado
                }
                for r in recursos_local
            ]
            print(f"✅ Recursos de BD local: {len(recursos_data)}")
        except Exception as e:
            print(f"❌ Error al obtener recursos de BD local: {e}")
            recursos_data = []
    
    if recursos_data:
        print(f"✅ Total recursos disponibles: {len(recursos_data)}")
        salas = [r for r in recursos_data if r['tipo'] in ['sala', 'laboratorio', 'auditorio']]
        materiales_list = [r for r in recursos_data if r['tipo'] in ['equipo', 'material']]
        print(f"  - Salas/Laboratorios: {len(salas)}")
        print(f"  - Equipos/Materiales: {len(materiales_list)}")
    else:
        print("❌ No se encontraron recursos")
    
    return render(request, 'web/nueva_reserva.html', {
        'user': user, 
        'recursos': recursos_data,
        'today': today_str
    })

# ============================================
# VISTA: CANCELAR RESERVA
# ============================================
def cancelar_reserva(request, reserva_id):
    """Acción para cancelar una reserva"""
    if not request.session.get('user'):
        return redirect('login')
        
    ms_client = MicroserviceClient()
    ms_client.cancelar_reserva(reserva_id)
    return redirect('reservas')

# ============================================
# VISTA: POSPONER RESERVA
# ============================================
def posponer_reserva(request, reserva_id):
    """Acción para posponer (editar) una reserva"""
    user = request.session.get('user')
    if not user:
        return redirect('login')
        
    if request.method == 'POST':
        fecha = request.POST.get('fecha')
        hora_inicio = request.POST.get('hora_inicio')
        hora_fin = request.POST.get('hora_fin')
        
        ms_client = MicroserviceClient()
        
        datos_update = {
            "fecha": fecha,
            "hora_inicio": hora_inicio,
            "hora_fin": hora_fin
        }
        
        ms_client.actualizar_reserva(reserva_id, datos_update)
            
    return redirect('reservas')

# ============================================
# VISTA: LOGOUT
# ============================================
def logout_view(request):
    """Cerrar sesión"""
    request.session.flush()
    return redirect('home')

# ============================================
# VISTAS ADMIN: RECURSOS
# ============================================
def agregar_recurso_view(request):
    """Vista para agregar un nuevo recurso (solo admin)"""
    user = request.session.get('user')
    if not user or user.get('rol') != 'admin':
        return redirect('dashboard')
    
    ms_client = MicroserviceClient()
    tipos_recurso = [t[0] for t in Recurso.TIPOS] 
    
    if request.method == 'POST':
        nombre = request.POST.get('nombre')
        tipo = request.POST.get('tipo')
        descripcion = request.POST.get('descripcion')
        
        recurso_data = {
            'nombre': nombre,
            'tipo': tipo,
            'descripcion': descripcion
        }
        
        resultado = ms_client.crear_recurso(recurso_data)
        
        if resultado['success']:
            return redirect('recursos')
        else:
            return render(request, 'web/agregar_recurso.html', {
                'user': user,
                'tipos': tipos_recurso,
                'error': resultado['error'],
                'form_data': request.POST
            })

    return render(request, 'web/agregar_recurso.html', {
        'user': user, 
        'tipos': tipos_recurso
    })

def eliminar_recurso(request, recurso_id):
    """Elimina un recurso (solo admin)"""
    user = request.session.get('user')
    if not user or user.get('rol') != 'admin':
        return redirect('dashboard')
        
    ms_client = MicroserviceClient()
    resultado = ms_client.eliminar_recurso(recurso_id)
    
    return redirect('recursos')