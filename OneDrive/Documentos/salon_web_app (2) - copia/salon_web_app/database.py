import sqlite3

def get_db_connection():
    conn = sqlite3.connect('salon_spa_final.db')
    conn.row_factory = sqlite3.Row
    return conn

def inicializar_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Clientes (
            id_cliente INTEGER PRIMARY KEY AUTOINCREMENT,
            id_usuario INTEGER,
            nombre TEXT NOT NULL,
            apellidos TEXT NOT NULL,
            telefono TEXT NOT NULL UNIQUE,
            correo_electronico TEXT,
            FOREIGN KEY (id_usuario) REFERENCES Usuarios(id_usuario)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Citas (
            id_cita INTEGER PRIMARY KEY AUTOINCREMENT,
            id_cliente INTEGER NOT NULL,
            id_servicio INTEGER NOT NULL,
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            FOREIGN KEY (id_cliente) REFERENCES Clientes(id_cliente),
            FOREIGN KEY (id_servicio) REFERENCES Servicios(id_servicio)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Usuarios (
            id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            rol TEXT NOT NULL CHECK(rol IN ('Administrador', 'Recepcionista', 'Cliente'))
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Servicios (
            id_servicio INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_servicio TEXT NOT NULL,
            precio REAL NOT NULL
        )
    ''')

    cursor.execute("SELECT COUNT(*) FROM Servicios")
    if cursor.fetchone()[0] == 0:
        servicios_ejemplo = [
            ('Corte de Dama', 350.00), ('Tinte Completo', 800.00), ('Manicure', 250.00),
            ('Maquillaje Profesional', 900.00), ('Microblading', 2500.00), ('Lifting de Pestañas', 600.00)
        ]
        cursor.executemany("INSERT INTO Servicios (nombre_servicio, precio) VALUES (?, ?)", servicios_ejemplo)

    cursor.execute("SELECT COUNT(*) FROM Usuarios")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO Usuarios (username, password, rol) VALUES (?, ?, ?)", 
                       ('admin', 'admin', 'Administrador'))
    
    conn.commit()
    conn.close()

def obtener_todos_los_servicios():
    conn = get_db_connection()
    servicios = conn.execute('SELECT * FROM Servicios ORDER BY nombre_servicio').fetchall()
    conn.close()
    return servicios

def obtener_servicio_por_id(id_servicio):
    conn = get_db_connection()
    servicio = conn.execute('SELECT * FROM Servicios WHERE id_servicio = ?', (id_servicio,)).fetchone()
    conn.close()
    return servicio

def crear_servicio(nombre, precio):
    conn = get_db_connection()
    conn.execute('INSERT INTO Servicios (nombre_servicio, precio) VALUES (?, ?)', (nombre, precio))
    conn.commit()
    conn.close()

def actualizar_servicio(id_servicio, nombre, precio):
    conn = get_db_connection()
    conn.execute('UPDATE Servicios SET nombre_servicio = ?, precio = ? WHERE id_servicio = ?',
                 (nombre, precio, id_servicio))
    conn.commit()
    conn.close()

def eliminar_servicio(id_servicio):
    conn = get_db_connection()
    conn.execute('DELETE FROM Citas WHERE id_servicio = ?', (id_servicio,))
    conn.execute('DELETE FROM Servicios WHERE id_servicio = ?', (id_servicio,))
    conn.commit()
    conn.close()

def verificar_conflicto_cita(fecha, hora, id_cita_existente=None):
    conn = get_db_connection()
    query = "SELECT COUNT(*) FROM Citas WHERE fecha = ? AND hora = ?"
    params = [fecha, hora]
    if id_cita_existente:
        query += " AND id_cita != ?"
        params.append(id_cita_existente)
    count = conn.execute(query, tuple(params)).fetchone()[0]
    conn.close()
    return count > 0

def obtener_cita_por_id(id_cita):
    conn = get_db_connection()
    cita = conn.execute('SELECT * FROM Citas WHERE id_cita = ?', (id_cita,)).fetchone()
    conn.close()
    return cita

def actualizar_cita(id_cita, id_servicio, fecha, hora):
    conn = get_db_connection()
    conn.execute('UPDATE Citas SET id_servicio = ?, fecha = ?, hora = ? WHERE id_cita = ?',
                 (id_servicio, fecha, hora, id_cita))
    conn.commit()
    conn.close()

def eliminar_cita(id_cita):
    conn = get_db_connection()
    conn.execute('DELETE FROM Citas WHERE id_cita = ?', (id_cita,))
    conn.commit()
    conn.close()

def obtener_todos_los_clientes():
    conn = get_db_connection()
    clientes = conn.execute('SELECT *, nombre || " " || apellidos AS nombre_completo FROM Clientes ORDER BY apellidos, nombre').fetchall()
    conn.close()
    return clientes

def obtener_cliente_por_id(id_cliente):
    conn = get_db_connection()
    cliente = conn.execute('SELECT * FROM Clientes WHERE id_cliente = ?', (id_cliente,)).fetchone()
    conn.close()
    return cliente

def actualizar_cliente(id_cliente, nombre, apellidos, telefono, correo):
    conn = get_db_connection()
    conn.execute('UPDATE Clientes SET nombre = ?, apellidos = ?, telefono = ?, correo_electronico = ? WHERE id_cliente = ?',
                 (nombre, apellidos, telefono, correo, id_cliente))
    conn.commit()
    conn.close()

def eliminar_cliente(id_cliente):
    conn = get_db_connection()
    conn.execute('DELETE FROM Citas WHERE id_cliente = ?', (id_cliente,))
    conn.execute('DELETE FROM Clientes WHERE id_cliente = ?', (id_cliente,))
    conn.commit()
    conn.close()

if __name__ == '__main__':
    print("Inicializando la base de datos...")
    inicializar_db()
    print("Base de datos 'salon_spa_final.db' inicializada correctamente.")