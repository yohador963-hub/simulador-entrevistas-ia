import sqlite3

DB_NAME = "entrevistas.db"

def inicializar_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Tabla de usuarios con 1 crédito gratis por defecto
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            creditos INTEGER DEFAULT 1,
            es_pro BOOLEAN DEFAULT 0
        )
    """)
    
    # Tabla para guardar el historial y puntajes de cada entrevista
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sesiones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_email TEXT,
            puesto TEXT,
            puntaje_promedio INTEGER,
            reporte_json TEXT,
            fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()

def obtener_o_crear_usuario(email: str):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT email, creditos, es_pro FROM usuarios WHERE email = ?", (email,))
    usuario = cursor.fetchone()
    
    if not usuario:
        cursor.execute("INSERT INTO usuarios (email, creditos, es_pro) VALUES (?, 1, 0)", (email,))
        conn.commit()
        usuario = (email, 1, 0)
        
    conn.close()
    return {"email": usuario[0], "creditos": usuario[1], "es_pro": bool(usuario[2])}

def actualizar_a_pro(email: str, creditos_extra: int = 5):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE usuarios SET es_pro = 1, creditos = creditos + ? WHERE email = ?",
        (creditos_extra, email)
    )
    conn.commit()
    conn.close()

# Ejecuta esto al importar el archivo para asegurar que las tablas existan
inicializar_db()
