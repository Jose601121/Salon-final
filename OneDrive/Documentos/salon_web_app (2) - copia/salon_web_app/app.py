from flask import Flask, render_template, request, redirect, url_for, flash, session
from functools import wraps
import database as db

app = Flask(__name__)
app.secret_key = 'tu_clave_secreta_aqui_super_segura'

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_or_receptionist_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session or session.get('rol') not in ['Administrador', 'Recepcionista']:
            flash('Acceso no autorizado.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session or session.get('rol') != 'Administrador':
            flash('Acceso no autorizado.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = db.get_db_connection()
        user = conn.execute('SELECT * FROM Usuarios WHERE username = ? AND password = ?', (username, password)).fetchone()

        if user:
            session['user'] = user['username']
            session['rol'] = user['rol']
            session['id_usuario'] = user['id_usuario']

            if user['rol'] == 'Cliente':
                cliente = conn.execute('SELECT nombre, apellidos FROM Clientes WHERE id_usuario = ?', (user['id_usuario'],)).fetchone()
                if cliente:
                    nombre_completo = f"{cliente['nombre']} {cliente['apellidos']}"
                    session['nombre_display'] = nombre_completo.title()
                else:
                    session['nombre_display'] = user['username']
            else:
                session['nombre_display'] = user['username'].capitalize()
            
            conn.close()
            return redirect(url_for('index'))
        else:
            flash('Usuario o contraseña incorrectos.', 'danger')
        conn.close()
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Has cerrado sesión.', 'info')
    return redirect(url_for('login'))

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    if request.method == 'POST':
        nombre = request.form['nombre']
        apellidos = request.form['apellidos']
        username = request.form['username']
        password = request.form['password']
        telefono = request.form['telefono']
        correo = request.form['correo']
        
        conn = db.get_db_connection()
        user_exists = conn.execute('SELECT * FROM Usuarios WHERE username = ?', (username,)).fetchone()
        phone_exists = conn.execute('SELECT * FROM Clientes WHERE telefono = ?', (telefono,)).fetchone()

        if user_exists:
            flash('El nombre de usuario ya está en uso.', 'danger')
        elif phone_exists:
            flash('El número de teléfono ya está registrado.', 'danger')
        else:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO Usuarios (username, password, rol) VALUES (?, ?, ?)", (username, password, 'Cliente'))
            id_usuario = cursor.lastrowid
            conn.execute("INSERT INTO Clientes (id_usuario, nombre, apellidos, telefono, correo_electronico) VALUES (?, ?, ?, ?, ?)", (id_usuario, nombre, apellidos, telefono, correo))
            conn.commit()
            flash('¡Registro exitoso! Ahora puedes iniciar sesión.', 'success')
            conn.close()
            return redirect(url_for('login'))
        
        conn.close()
    return render_template('registro.html')

@app.route('/')
@login_required
def index():
    return render_template('index.html')

@app.route('/agendar', methods=['GET', 'POST'])
@login_required
def agendar():
    servicios = db.obtener_todos_los_servicios()
    clientes = db.obtener_todos_los_clientes()

    if request.method == 'POST':
        id_servicio = request.form['id_servicio']
        fecha = request.form['fecha']
        hora = request.form['hora']
        
        if db.verificar_conflicto_cita(fecha, hora):
            flash(f'La hora de las {hora} del día {fecha} ya está reservada. Por favor, elige otro horario.', 'danger')
        else:
            conn = db.get_db_connection()
            if session['rol'] == 'Cliente':
                cliente_actual = conn.execute('SELECT id_cliente FROM Clientes WHERE id_usuario = ?', (session['id_usuario'],)).fetchone()
                id_cliente = cliente_actual['id_cliente']
            else:
                id_cliente = request.form['id_cliente']

            conn.execute("INSERT INTO Citas (id_cliente, id_servicio, fecha, hora) VALUES (?, ?, ?, ?)", (id_cliente, id_servicio, fecha, hora))
            conn.commit()
            conn.close()
            flash('¡Cita agendada con éxito!', 'success')
            return redirect(url_for('citas'))
            
    return render_template('agendar.html', servicios=servicios, clientes=clientes)

@app.route('/citas')
@login_required
def citas():
    conn = db.get_db_connection()
    query_base = """
        SELECT C.id_cita, C.fecha, C.hora, Cl.nombre || ' ' || Cl.apellidos AS nombre_completo, S.nombre_servicio
        FROM Citas C JOIN Clientes Cl ON C.id_cliente = Cl.id_cliente
        JOIN Servicios S ON C.id_servicio = S.id_servicio
    """
    if session['rol'] == 'Cliente':
        query_final = query_base + " WHERE Cl.id_usuario = ? ORDER BY C.fecha DESC, C.hora DESC"
        lista_citas = conn.execute(query_final, (session['id_usuario'],)).fetchall()
        template_a_renderizar = 'citas_cliente.html'
    else:
        query_final = query_base + " ORDER BY C.fecha DESC, C.hora DESC"
        lista_citas = conn.execute(query_final).fetchall()
        template_a_renderizar = 'gestionar_citas.html'
        
    conn.close()
    return render_template(template_a_renderizar, citas=lista_citas)

@app.route('/editar_cita/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_or_receptionist_required
def editar_cita(id):
    servicios = db.obtener_todos_los_servicios()
    if request.method == 'POST':
        id_servicio = request.form['id_servicio']
        fecha = request.form['fecha']
        hora = request.form['hora']
        
        if db.verificar_conflicto_cita(fecha, hora, id_cita_existente=id):
            flash(f'La hora de las {hora} del día {fecha} ya está reservada.', 'danger')
        else:
            db.actualizar_cita(id, id_servicio, fecha, hora)
            flash('Cita actualizada correctamente.', 'success')
            return redirect(url_for('citas'))
    
    cita = db.obtener_cita_por_id(id)
    return render_template('editar_cita.html', cita=cita, servicios=servicios)

@app.route('/eliminar_cita/<int:id>', methods=['POST'])
@login_required
@admin_or_receptionist_required
def eliminar_cita(id):
    db.eliminar_cita(id)
    flash('Cita eliminada correctamente.', 'info')
    return redirect(url_for('citas'))

@app.route('/gestionar_servicios', methods=['GET', 'POST'])
@login_required
@admin_required
def gestionar_servicios():
    if request.method == 'POST':
        nombre = request.form['nombre_servicio']
        precio = request.form['precio']
        db.crear_servicio(nombre, precio)
        flash('Servicio creado con éxito.', 'success')
        return redirect(url_for('gestionar_servicios'))
    
    servicios = db.obtener_todos_los_servicios()
    return render_template('gestionar_servicios.html', servicios=servicios)

@app.route('/editar_servicio/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def editar_servicio(id):
    if request.method == 'POST':
        nombre = request.form['nombre_servicio']
        precio = request.form['precio']
        db.actualizar_servicio(id, nombre, precio)
        flash('Servicio actualizado correctamente.', 'success')
        return redirect(url_for('gestionar_servicios'))
    
    servicio = db.obtener_servicio_por_id(id)
    return render_template('editar_servicio.html', servicio=servicio)

@app.route('/eliminar_servicio/<int:id>', methods=['POST'])
@login_required
@admin_required
def eliminar_servicio(id):
    db.eliminar_servicio(id)
    flash('Servicio eliminado correctamente.', 'info')
    return redirect(url_for('gestionar_servicios'))

@app.route('/gestionar_clientes')
@login_required
@admin_required
def gestionar_clientes():
    clientes = db.obtener_todos_los_clientes()
    return render_template('gestionar_clientes.html', clientes=clientes)

@app.route('/editar_cliente/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def editar_cliente(id):
    if request.method == 'POST':
        nombre = request.form['nombre']
        apellidos = request.form['apellidos']
        telefono = request.form['telefono']
        correo = request.form['correo']
        db.actualizar_cliente(id, nombre, apellidos, telefono, correo)
        flash('Cliente actualizado correctamente.', 'success')
        return redirect(url_for('gestionar_clientes'))
    
    cliente = db.obtener_cliente_por_id(id)
    return render_template('editar_cliente.html', cliente=cliente)

@app.route('/eliminar_cliente/<int:id>', methods=['POST'])
@login_required
@admin_required
def eliminar_cliente(id):
    db.eliminar_cliente(id)
    flash('Cliente y sus citas asociadas han sido eliminados.', 'info')
    return redirect(url_for('gestionar_clientes'))

@app.route('/gestionar_usuarios', methods=['GET', 'POST'])
@login_required
@admin_required
def gestionar_usuarios():
    conn = db.get_db_connection()
    if request.method == 'POST':
        if 'crear_usuario' in request.form:
            username = request.form['username']
            password = request.form['password']
            rol = request.form['rol']
            try:
                conn.execute("INSERT INTO Usuarios (username, password, rol) VALUES (?, ?, ?)", (username, password, rol))
                conn.commit()
                flash('Usuario creado con éxito.', 'success')
            except conn.IntegrityError:
                flash(f'El usuario "{username}" ya existe.', 'danger')
        elif 'eliminar_usuario' in request.form:
            username_a_eliminar = request.form['username']
            conn.execute("DELETE FROM Usuarios WHERE username = ?", (username_a_eliminar,))
            conn.commit()
            flash('Usuario eliminado con éxito.', 'info')
        conn.close()
        return redirect(url_for('gestionar_usuarios'))
        
    usuarios = conn.execute("SELECT username, rol FROM Usuarios WHERE username != 'admin'").fetchall()
    conn.close()
    return render_template('gestionar_usuarios.html', usuarios=usuarios)

if __name__ == '__main__':
    app.run(debug=True)