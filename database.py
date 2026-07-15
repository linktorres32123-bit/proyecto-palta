import sqlite3
from pathlib import Path
CARPETA_PROYECTO = Path(__file__).resolve().parent
RUTA_BASE_DATOS = CARPETA_PROYECTO / "registros.db"
def conectar():
    conexion = sqlite3.connect(str(RUTA_BASE_DATOS))
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion
def crear_tablas():
    conexion = conectar()
    cursor = conexion.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario TEXT NOT NULL UNIQUE,
        contrasena_hash TEXT NOT NULL
    )
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS historial (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER NOT NULL,
        imagen TEXT NOT NULL,
        resultado TEXT NOT NULL,
        fecha TEXT NOT NULL,
        hora TEXT NOT NULL,
        FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
    )
    """)
    conexion.commit()
    conexion.close()
def guardar_usuario(usuario, contrasena_hash):
    conexion = conectar()
    cursor = conexion.cursor()
    try:
        cursor.execute("INSERT INTO usuarios (usuario, contrasena_hash) VALUES (?, ?)", (usuario, contrasena_hash))
        id_usuario = cursor.lastrowid
        conexion.commit()
        return id_usuario
    except sqlite3.IntegrityError:
        return None
    finally:
        conexion.close()
def obtener_usuarios():
    conexion = conectar()
    cursor = conexion.cursor()
    cursor.execute("SELECT id, usuario, contrasena_hash FROM usuarios")
    usuarios = cursor.fetchall()
    conexion.close()
    return usuarios
def guardar_registro(usuario_id, imagen, resultado, fecha, hora):
    conexion = conectar()
    cursor = conexion.cursor()
    cursor.execute("""
    INSERT INTO historial (usuario_id, imagen, resultado, fecha, hora)
    VALUES (?, ?, ?, ?, ?)
    """, (usuario_id, imagen, resultado, fecha, hora))
    conexion.commit()
    conexion.close()
def obtener_registros_usuario(usuario_id):
    conexion = conectar()
    cursor = conexion.cursor()
    cursor.execute("""
    SELECT id, imagen, resultado, fecha, hora
    FROM historial
    WHERE usuario_id = ?
    ORDER BY id ASC
    """, (usuario_id,))
    registros = cursor.fetchall()
    conexion.close()
    return registros
def eliminar_registro(id_registro, usuario_id):
    conexion = conectar()
    cursor = conexion.cursor()
    cursor.execute("SELECT imagen FROM historial WHERE id = ? AND usuario_id = ?", (id_registro, usuario_id))
    registro = cursor.fetchone()
    if registro is None:
        conexion.close()
        return None
    imagen = registro["imagen"]
    cursor.execute("DELETE FROM historial WHERE id = ? AND usuario_id = ?", (id_registro, usuario_id))
    conexion.commit()
    conexion.close()
    return imagen