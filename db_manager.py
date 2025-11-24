# db_manager.py
import psycopg2
import psycopg2.extras
from contextlib import contextmanager

# Configuración de la conexión a PostgreSQL
DB_CONFIG = {
    'dbname': 'poker_tournament_db',
    'user': 'postgres',
    'password': 'jose2003',
    'host': 'localhost',
    'port': '5432'
}

@contextmanager
def crear_conexion():
    """
    Gestiona la conexión a la BD usando un 'context manager'
    para asegurar que se cierre correctamente.
    """
    conn = None
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        yield conn
    except psycopg2.Error as e:
        print(f"Error al conectar a PostgreSQL: {e}")
        yield None
    finally:
        if conn:
            conn.close()

def ejecutar_consulta(query, params=None):
    """
    Ejecuta una consulta (SELECT) y devuelve los resultados como diccionarios.
    """
    with crear_conexion() as conn:
        if conn is None:
            return []

        # Usamos DictCursor para obtener resultados como {'columna': 'valor'}
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cursor:
            try:
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)

                # fetchall() con DictCursor devuelve una lista de diccionarios
                resultados = [dict(fila) for fila in cursor.fetchall()]
                return resultados
            except psycopg2.Error as e:
                print(f"Error en consulta: {e}")
                return []

def ejecutar_modificacion(query, params):
    """
    Ejecuta una modificación (INSERT, UPDATE, DELETE).
    Si la query incluye 'RETURNING id', devuelve ese id.
    """
    with crear_conexion() as conn:
        if conn is None:
            return None

        with conn.cursor() as cursor:
            try:
                cursor.execute(query, params)
                conn.commit()

                # Si la query devuelve un ID, lo capturamos
                if "RETURNING" in query.upper():
                    try:
                        return cursor.fetchone()[0]
                    except:
                        return True
                return True
            except psycopg2.Error as e:
                print(f"Error en modificación: {e}")
                conn.rollback() # Revertir cambios en caso de error
                return None

# --- GESTIÓN DE JUGADORES ---

def agregar_jugador(nombre, email, telefono):
    """Agrega un nuevo jugador a la BD y devuelve su nuevo ID."""
    query = """
        INSERT INTO Jugadores (nombre_completo, email, telefono) 
        VALUES (%s, %s, %s)
        RETURNING id
    """
    params = (nombre, email, telefono)
    return ejecutar_modificacion(query, params)

def obtener_jugadores():
    """Obtiene todos los jugadores."""
    query = "SELECT * FROM Jugadores ORDER BY nombre_completo"
    return ejecutar_consulta(query)

def buscar_jugadores(texto_busqueda):
    """Busca jugadores por nombre (parcial)."""
    query = "SELECT * FROM Jugadores WHERE nombre_completo ILIKE %s ORDER BY nombre_completo"
    # El % alrededor del texto permite buscar en cualquier parte del string
    return ejecutar_consulta(query, (f"%{texto_busqueda}%",))

def actualizar_jugador(id_jugador, nombre, email, telefono):
    """Actualiza los datos de un jugador existente."""
    query = """
        UPDATE Jugadores 
        SET nombre_completo = %s, email = %s, telefono = %s
        WHERE id = %s
    """
    return ejecutar_modificacion(query, (nombre, email, telefono, id_jugador))

# --- GESTIÓN DE TORNEOS ---

def agregar_torneo(datos_torneo):
    columnas = [
        'nombre', 'descripcion', 'fecha_torneo', 'valor_buyin', 'fichas_partida',
        'premio_garantizado', 'modalidad', 'jugadores_por_mesa', 'torneo_cap',
        'tasa_comision', 'tasa_house', 'es_ko', 'valor_ko', 'es_pko',
        'permite_rebuy', 'valor_rebuy', 'fichas_rebuy', 'max_nivel_rebuy',
        'permite_addon', 'valor_addon', 'fichas_addon', 'nivel_addon'
    ]
    cols_sql = ", ".join(columnas)
    vals_sql = ", ".join(["%s"] * len(columnas))
    
    query = f"INSERT INTO Torneos ({cols_sql}) VALUES ({vals_sql}) RETURNING id"
    params = [datos_torneo.get(col) for col in columnas]
    
    return ejecutar_modificacion(query, tuple(params))

def obtener_torneos():
    """Obtiene todos los torneos (ID, nombre y fecha) para la lista."""
    query = "SELECT id, nombre, fecha_torneo FROM Torneos ORDER BY fecha_torneo DESC"
    return ejecutar_consulta(query)

def existe_nombre_torneo(nombre):
    query = "SELECT id FROM Torneos WHERE nombre = %s"
    resultado = ejecutar_consulta(query, (nombre,))
    return len(resultado) > 0

def eliminar_torneo(torneo_id):
    query = "DELETE FROM Torneos WHERE id = %s"
    return ejecutar_modificacion(query, (torneo_id,))

# --- GESTIÓN DE NIVELES ---

def agregar_nivel(datos_nivel):
    query = """
        INSERT INTO Niveles 
        (torneo_id, numero_nivel, duracion_minutos, ciega_pequena, ciega_grande, ante, es_descanso)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id
    """
    params = (
        datos_nivel['torneo_id'],
        datos_nivel['numero_nivel'],
        datos_nivel['duracion_minutos'],
        datos_nivel['ciega_pequena'],
        datos_nivel['ciega_grande'],
        datos_nivel['ante'],
        datos_nivel['es_descanso']
    )
    return ejecutar_modificacion(query, params)

def obtener_niveles(torneo_id):
    query = """
        SELECT * FROM Niveles 
        WHERE torneo_id = %s 
        ORDER BY numero_nivel ASC
    """
    return ejecutar_consulta(query, (torneo_id,))

def actualizar_nivel(id_nivel, datos):
    query = """
        UPDATE Niveles
        SET duracion_minutos = %s,
            ciega_pequena = %s,
            ciega_grande = %s,
            ante = %s,
            es_descanso = %s
        WHERE id = %s
    """
    params = (
        datos['duracion_minutos'],
        datos['ciega_pequena'],
        datos['ciega_grande'],
        datos['ante'],
        datos['es_descanso'],
        id_nivel
    )
    return ejecutar_modificacion(query, params)

def eliminar_nivel(id_nivel):
    query = "DELETE FROM Niveles WHERE id = %s"
    return ejecutar_modificacion(query, (id_nivel,))

# --- INSCRIPCIONES Y CONTROL ---

def inscribir_jugador(torneo_id, jugador_id):
    # 1. Verificar duplicado
    check_query = "SELECT id FROM Inscripciones WHERE torneo_id = %s AND jugador_id = %s"
    if len(ejecutar_consulta(check_query, (torneo_id, jugador_id))) > 0:
        return False 

    # 2. Inscribir
    query = """
        INSERT INTO Inscripciones (torneo_id, jugador_id, metodo_pago, eliminado)
        VALUES (%s, %s, 'Efectivo', FALSE)
        RETURNING id
    """
    return ejecutar_modificacion(query, (torneo_id, jugador_id))

def obtener_inscritos(torneo_id):
    query = """
        SELECT 
            i.id as inscripcion_id,
            j.nombre_completo,
            i.eliminado,
            i.puntuacion_obtenida
        FROM Inscripciones i
        INNER JOIN Jugadores j ON i.jugador_id = j.id
        WHERE i.torneo_id = %s
        ORDER BY j.nombre_completo ASC
    """
    return ejecutar_consulta(query, (torneo_id,))

def actualizar_estado_torneo(torneo_id, estado, segundos_restantes=None, nivel_id=None):
    updates = ["estado = %s"]
    params = [estado]
    
    if segundos_restantes is not None:
        updates.append("segundos_restantes = %s")
        params.append(segundos_restantes)
        
    if nivel_id is not None:
        updates.append("nivel_actual_id = %s")
        params.append(nivel_id)
        
    params.append(torneo_id)
    
    query = f"UPDATE Torneos SET {', '.join(updates)} WHERE id = %s"
    return ejecutar_modificacion(query, tuple(params))

def obtener_datos_control(torneo_id):
    query_torneo = """
        SELECT estado, segundos_restantes, nivel_actual_id, nombre, fichas_partida 
        FROM Torneos WHERE id = %s
    """
    torneo = ejecutar_consulta(query_torneo, (torneo_id,))
    
    if not torneo: return None
    
    query_jugadores = """
        SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN eliminado = FALSE THEN 1 ELSE 0 END) as vivos
        FROM Inscripciones WHERE torneo_id = %s
    """
    stats = ejecutar_consulta(query_jugadores, (torneo_id,))
    
    return {
        'torneo': torneo[0],
        'stats': stats[0]
    }

def obtener_finanzas(tid):
    count = ejecutar_consulta("SELECT COUNT(*) FROM Inscripciones WHERE torneo_id=%s", (tid,))
    num = count[0]['count'] if count else 0
    vals = ejecutar_consulta("SELECT valor_buyin, tasa_comision, tasa_house FROM Torneos WHERE id=%s", (tid,))
    if not vals: return {'pot': 0, 'rake': 0, 'jugadores': 0}
    t = vals[0]
    pot = num * (t['valor_buyin'] or 0)
    rake = num * ((t['tasa_comision'] or 0) + (t['tasa_house'] or 0))
    return {'pot': pot, 'rake': rake, 'jugadores': num}

def obtener_jugadores_vivos(torneo_id):
    query = """
        SELECT i.id as inscripcion_id, j.nombre_completo
        FROM Inscripciones i
        JOIN Jugadores j ON i.jugador_id = j.id
        WHERE i.torneo_id = %s AND i.eliminado = FALSE
        ORDER BY j.nombre_completo
    """
    return ejecutar_consulta(query, (torneo_id,))

# --- FINALIZACIÓN Y REPORTE ---

def obtener_reporte_completo(torneo_id):
    finanzas = obtener_finanzas(torneo_id) 
    datos_torneo = obtener_datos_control(torneo_id)
    if not datos_torneo: return None

    t_info = datos_torneo['torneo']
    
    query_jugadores = """
        SELECT j.nombre_completo, i.eliminado, i.posicion_final
        FROM Inscripciones i
        JOIN Jugadores j ON i.jugador_id = j.id
        WHERE i.torneo_id = %s
        ORDER BY i.eliminado ASC, i.posicion_final ASC, j.nombre_completo ASC
    """
    lista_jugadores = ejecutar_consulta(query_jugadores, (torneo_id,))

    total_fichas = (t_info['fichas_partida'] or 0) * finanzas['jugadores']
    stack_promedio = int(total_fichas / finanzas['jugadores']) if finanzas['jugadores'] > 0 else 0

    return {
        'nombre_torneo': t_info['nombre'],
        'total_inscritos': finanzas['jugadores'],
        'total_fichas': total_fichas,
        'stack_promedio': stack_promedio,
        'pozo_premios': finanzas['pot'],
        'rake_total': finanzas['rake'],
        'lista_jugadores': lista_jugadores
    }

def reiniciar_torneo(torneo_id):
    """
    Limpia el torneo para ser reutilizado:
    1. Elimina todas las inscripciones.
    2. Resetea el estado del torneo a 'Registro' y limpia niveles/tiempo.
    """
    # 1. Borrar inscripciones
    ejecutar_modificacion("DELETE FROM Inscripciones WHERE torneo_id = %s", (torneo_id,))
    
    # 2. Resetear Torneo
    query_reset = """
        UPDATE Torneos 
        SET estado = 'Registro', 
            nivel_actual_id = NULL, 
            segundos_restantes = 0 
        WHERE id = %s
    """
    return ejecutar_modificacion(query_reset, (torneo_id,))