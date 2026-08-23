import os
import random
from datetime import datetime, timedelta

from flask import Flask, render_template, request, redirect, session, flash, url_for
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
from mysql.connector import Error

app = Flask(__name__)
app.secret_key = "rapimoto-smart-2026-clave-segura"

# ==============================
# CONFIGURACION DE MYSQL
# ==============================
DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": int(os.getenv("DB_PORT", "4000")),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME"),
}


def get_db():
    return mysql.connector.connect(
        host=DB_CONFIG["host"],
        port=DB_CONFIG["port"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
        database=DB_CONFIG["database"],
        ssl_verify_cert=True,
        ssl_verify_identity=True,
        autocommit=True,
        use_pure=True
    )


# ==============================
# CONFIGURACION DE CORREO
# ==============================
app.config.update(
    MAIL_SERVER=os.getenv("MAIL_SERVER", "smtp.gmail.com"),
    MAIL_PORT=int(os.getenv("MAIL_PORT", "587")),
    MAIL_USE_TLS=os.getenv("MAIL_USE_TLS", "true").lower() == "true",
    MAIL_USERNAME=os.getenv("MAIL_USERNAME", ""),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD", ""),
)
mail = Mail(app)


# ==============================
# HELPERS
# ==============================
def login_required(role=None):
    if "id" not in session:
        return False
    if role and session.get("rol") != role:
        return False
    return True


def password_matches(stored, provided):
    if not stored:
        return False
    try:
        if stored.startswith(("pbkdf2:", "scrypt:")):
            return check_password_hash(stored, provided)
    except ValueError:
        pass
    # Compatibilidad con usuarios antiguos creados antes del hash.
    return stored == provided


def render_db_error(message="No fue posible completar la operación."):
    flash(message)
    return redirect(request.referrer or url_for("inicio"))


# ==============================
# PAGINA PRINCIPAL
# ==============================
@app.route("/")
def inicio():
    return render_template("index.html")


# ==============================
# LOGIN
# ==============================
# ==============================
# LOGIN
# ==============================
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        correo = request.form.get("correo", "").strip().lower()
        password = request.form.get("password", "")
        print("CORREO RECIBIDO:", correo)
        print("LONGITUD DE CONTRASEÑA RECIBIDA:", len(password))

        if not correo or not password:
            flash("Ingresa tu correo y contraseña.")
            return redirect(url_for("login"))

        try:
            conexion = get_db()
            cursor = conexion.cursor(dictionary=True)

            cursor.execute(
                "SELECT * FROM usuarios WHERE correo=%s LIMIT 1",
                (correo,)
            )

            usuario = cursor.fetchone()

            cursor.close()
            conexion.close()

        except Error as e:
            print("ERROR MYSQL:", e)
            flash("No fue posible conectarse con la base de datos.")
            return redirect(url_for("login"))

        # Usuario no encontrado
        print("USUARIO ENCONTRADO:", usuario is not None)
        if not usuario:
            flash("Correo o contraseña incorrectos.")
            return redirect(url_for("login"))

        # Comprobar contraseña
        password_guardada = usuario["password"]

        try:
            contraseña_correcta = check_password_hash(
                password_guardada,
                password
            )
        except Exception as e:
            print("ERROR AL COMPROBAR HASH:", e)
            contraseña_correcta = False

        # Compatibilidad con contraseñas antiguas
        print("CONTRASEÑA CORRECTA:", contraseña_correcta)
        print("ROL DEL USUARIO:", usuario.get("rol") if usuario else "NO EXISTE")
        if not contraseña_correcta:
            contraseña_correcta = password_guardada == password

        if not contraseña_correcta:
            flash("Correo o contraseña incorrectos.")
            return redirect(url_for("login"))

        # ==============================
        # CREAR SESIÓN
        # ==============================

        session["id"] = usuario["id"]
        session["nombre"] = usuario["nombre"]
        session["rol"] = usuario["rol"]
        session["correo"] = usuario["correo"]

        # ==============================
        # REDIRECCIÓN SEGÚN ROL
        # ==============================

        if usuario["rol"] == "admin":
            return redirect(url_for("admin"))

        elif usuario["rol"] == "cliente":
            return redirect(url_for("cliente"))

        elif usuario["rol"] == "conductor":
            return redirect(url_for("conductor"))

        else:
            flash("El usuario no tiene un rol válido.")
            session.clear()
            return redirect(url_for("login"))

    return render_template("login.html")


# ==============================
# REGISTRO
# ==============================
@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("correo", "").strip().lower()
        usuario = request.form.get("usuario", "").strip()
        telefono = request.form.get("telefono", "").strip()
        password = request.form.get("password", "")
        rol = request.form.get("rol", "cliente")

        if rol not in {"cliente", "conductor"}:
            rol = "cliente"
        if len(password) < 6:
            flash("La contraseña debe tener al menos 6 caracteres.")
            return redirect(url_for("registro"))

        try:
            db = get_db()
            cur = db.cursor(dictionary=True)
            cur.execute(
                "SELECT id FROM usuarios WHERE correo=%s OR usuario=%s LIMIT 1",
                (correo, usuario),
            )
            if cur.fetchone():
                cur.close(); db.close()
                flash("El correo o usuario ya está registrado.")
                return redirect(url_for("registro"))

            cur.execute(
                """INSERT INTO usuarios (nombre, correo, usuario, password, telefono, rol)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (nombre, correo, usuario, generate_password_hash(password), telefono, rol),
            )
            db.commit()
            cur.close(); db.close()
            flash("Cuenta creada correctamente. Ya puedes iniciar sesión.")
            return redirect(url_for("login"))
        except Error:
            flash("No fue posible crear la cuenta.")

    return render_template("registro.html")


# ==============================
# RECUPERACION DE CONTRASEÑA
# ==============================
# ==============================
# RECUPERACION DE CONTRASEÑA
# ==============================
@app.route("/recuperar", methods=["GET", "POST"])
def recuperar():
    if request.method == "POST":
        correo = request.form.get("correo", "").strip().lower()

        try:
            db = get_db()
            cur = db.cursor(dictionary=True)

            cur.execute(
                "SELECT * FROM usuarios WHERE correo=%s LIMIT 1",
                (correo,)
            )

            usuario = cur.fetchone()

            cur.close()
            db.close()

        except Error:
            flash("No fue posible consultar el correo.")
            return redirect(url_for("recuperar"))

        if not usuario:
            flash("El correo no está registrado.")
            return redirect(url_for("recuperar"))

        # Generar código de recuperación
        codigo = f"{random.randint(0, 999999):06d}"

        # Guardar datos temporalmente en la sesión
        session["reset_code"] = codigo
        session["reset_email"] = correo
        session["reset_expires"] = (
            datetime.utcnow() + timedelta(minutes=10)
        ).isoformat()

        # Para la demostración mostramos el código en pantalla
        flash(f"Tu código de recuperación es: {codigo}")

        return redirect(url_for("verificar_codigo"))

    return render_template("recuperar.html")


@app.route("/verificar_codigo", methods=["GET", "POST"])
def verificar_codigo():
    if not session.get("reset_email") or not session.get("reset_code"):
        return redirect(url_for("recuperar"))

    if request.method == "POST":
        codigo = request.form.get("codigo", "").strip()
        try:
            expires = datetime.fromisoformat(session.get("reset_expires", ""))
        except ValueError:
            expires = datetime.min

        if datetime.utcnow() > expires:
            session.pop("reset_code", None)
            session.pop("reset_email", None)
            session.pop("reset_expires", None)
            flash("El código ha expirado. Solicita uno nuevo.")
            return redirect(url_for("recuperar"))

        if codigo == session.get("reset_code"):
            session["reset_verified"] = True
            return redirect(url_for("nueva_password"))

        flash("El código ingresado no es correcto.")

    return render_template("verificar_codigo.html")


@app.route("/nueva_password", methods=["GET", "POST"])
def nueva_password():
    if not session.get("reset_verified") or not session.get("reset_email"):
        return redirect(url_for("recuperar"))

    if request.method == "POST":
        password = request.form.get("password", "")
        confirmacion = request.form.get("confirmacion", "")
        if len(password) < 6:
            flash("La contraseña debe tener al menos 6 caracteres.")
            return redirect(url_for("nueva_password"))
        if password != confirmacion:
            flash("Las contraseñas no coinciden.")
            return redirect(url_for("nueva_password"))

        try:
            db = get_db(); cur = db.cursor()
            cur.execute(
                "UPDATE usuarios SET password=%s WHERE correo=%s",
                (generate_password_hash(password), session["reset_email"]),
            )
            db.commit(); cur.close(); db.close()
        except Error:
            flash("No fue posible actualizar la contraseña.")
            return redirect(url_for("nueva_password"))

        for key in ("reset_code", "reset_email", "reset_expires", "reset_verified"):
            session.pop(key, None)
        flash("Contraseña actualizada correctamente.")
        return redirect(url_for("login"))

    return render_template("nueva_password.html")


# ==============================
# LOGOUT
# ==============================
@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.")
    return redirect(url_for("login"))


# ==============================
# ADMINISTRADOR
# ==============================
@app.route("/admin")
def admin():
    if not login_required("admin"):
        return redirect(url_for("login"))
    try:
        db = get_db(); cur = db.cursor(dictionary=True)
        cur.execute("SELECT COUNT(*) total FROM usuarios"); usuarios = cur.fetchone()["total"]
        cur.execute("SELECT COUNT(*) total FROM usuarios WHERE rol='conductor'"); conductores = cur.fetchone()["total"]
        cur.execute("SELECT COUNT(*) total FROM solicitudes"); viajes = cur.fetchone()["total"]
        cur.execute("SELECT COUNT(*) total FROM solicitudes WHERE estado='Pendiente'"); pendientes = cur.fetchone()["total"]
        cur.close(); db.close()
    except Error:
        flash("No fue posible cargar las estadísticas.")
        usuarios = conductores = viajes = pendientes = 0
    return render_template("admin.html", usuarios=usuarios, conductores=conductores, viajes=viajes, pendientes=pendientes)


@app.route("/usuarios")
def usuarios():
    if not login_required("admin"):
        return redirect(url_for("login"))
    db = get_db(); cur = db.cursor(dictionary=True)
    cur.execute("SELECT id,nombre,correo,usuario,telefono,rol FROM usuarios ORDER BY id DESC")
    lista = cur.fetchall(); cur.close(); db.close()
    return render_template("usuarios.html", usuarios=lista)


@app.route("/editar_usuario/<int:id>", methods=["GET", "POST"])
def editar_usuario(id):
    if not login_required("admin"):
        return redirect(url_for("login"))
    db = get_db(); cur = db.cursor(dictionary=True)
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("correo", "").strip().lower()
        telefono = request.form.get("telefono", "").strip()
        rol = request.form.get("rol", "cliente")
        if rol not in {"admin", "cliente", "conductor"}:
            rol = "cliente"
        cur.execute("UPDATE usuarios SET nombre=%s, correo=%s, telefono=%s, rol=%s WHERE id=%s", (nombre, correo, telefono, rol, id))
        db.commit(); cur.close(); db.close()
        flash("Usuario actualizado correctamente.")
        return redirect(url_for("usuarios"))
    cur.execute("SELECT * FROM usuarios WHERE id=%s", (id,)); usuario = cur.fetchone()
    cur.close(); db.close()
    if not usuario:
        flash("Usuario no encontrado.")
        return redirect(url_for("usuarios"))
    return render_template("editar_usuario.html", usuario=usuario)


@app.route("/eliminar_usuario/<int:id>", methods=["POST"])
def eliminar_usuario(id):
    if not login_required("admin"):
        return redirect(url_for("login"))
    if id == session.get("id"):
        flash("No puedes eliminar tu propio usuario administrador.")
        return redirect(url_for("usuarios"))
    db = get_db(); cur = db.cursor()
    cur.execute("DELETE FROM usuarios WHERE id=%s", (id,)); db.commit(); cur.close(); db.close()
    flash("Usuario eliminado correctamente.")
    return redirect(url_for("usuarios"))


@app.route("/solicitudes")
def solicitudes():
    if not login_required("admin"):
        return redirect(url_for("login"))
    db = get_db(); cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM solicitudes ORDER BY fecha DESC, id DESC")
    lista = cur.fetchall(); cur.close(); db.close()
    return render_template("solicitudes.html", solicitudes=lista)


@app.route("/admin/solicitudes/<int:id>/estado", methods=["POST"])
def admin_estado_solicitud(id):
    if not login_required("admin"):
        return redirect(url_for("login"))
    estado = request.form.get("estado", "Pendiente")
    if estado not in {"Pendiente", "En ruta", "Finalizado", "Cancelado"}:
        estado = "Pendiente"
    db = get_db(); cur = db.cursor()
    cur.execute("UPDATE solicitudes SET estado=%s WHERE id=%s", (estado, id)); db.commit(); cur.close(); db.close()
    flash("Estado actualizado.")
    return redirect(url_for("solicitudes"))


@app.route("/admin/solicitudes/<int:id>/eliminar", methods=["POST"])
def eliminar_solicitud(id):
    if not login_required("admin"):
        return redirect(url_for("login"))
    db = get_db(); cur = db.cursor()
    cur.execute("DELETE FROM solicitudes WHERE id=%s", (id,)); db.commit(); cur.close(); db.close()
    flash("Solicitud eliminada correctamente.")
    return redirect(url_for("solicitudes"))


# ==============================
# CLIENTE
# ==============================
@app.route("/cliente")
def cliente():
    if not login_required("cliente"):
        return redirect(url_for("login"))
    return render_template("cliente.html")


@app.route("/solicitar", methods=["GET", "POST"])
def solicitar():
    if not login_required("cliente"):
        return redirect(url_for("login"))
    if request.method == "POST":
        nombre = request.form.get("nombre", session.get("nombre", "")).strip()
        telefono = request.form.get("telefono", "").strip()
        origen = request.form.get("origen", "").strip()
        destino = request.form.get("destino", "").strip()
        observaciones = request.form.get("observaciones", "").strip()
        db = get_db(); cur = db.cursor()
        cur.execute("""INSERT INTO solicitudes (nombre,telefono,origen,destino,observaciones,estado)
                       VALUES (%s,%s,%s,%s,%s,'Pendiente')""", (nombre, telefono, origen, destino, observaciones))
        db.commit(); cur.close(); db.close()
        flash("Solicitud enviada correctamente.")
        return redirect(url_for("historial"))
    return render_template("solicitar.html")


@app.route("/historial")
def historial():
    if "id" not in session:
        return redirect(url_for("login"))
    db = get_db(); cur = db.cursor(dictionary=True)
    if session.get("rol") == "admin":
        cur.execute("SELECT * FROM solicitudes ORDER BY fecha DESC, id DESC")
    else:
        cur.execute("SELECT * FROM solicitudes WHERE nombre=%s ORDER BY fecha DESC, id DESC", (session.get("nombre"),))
    solicitudes = cur.fetchall(); cur.close(); db.close()
    return render_template("historial.html", solicitudes=solicitudes)


# ==============================
# CONDUCTOR
# ==============================
@app.route("/conductor")
def conductor():
    if not login_required("conductor"):
        return redirect(url_for("login"))
    db = get_db(); cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM solicitudes WHERE estado IN ('Pendiente','En ruta') ORDER BY fecha DESC, id DESC")
    solicitudes = cur.fetchall(); cur.close(); db.close()
    return render_template("conductor.html", solicitudes=solicitudes)


@app.route("/aceptar/<int:id>", methods=["POST"])
def aceptar(id):
    if not login_required("conductor"):
        return redirect(url_for("login"))
    db = get_db(); cur = db.cursor()
    cur.execute("UPDATE solicitudes SET estado='En ruta' WHERE id=%s AND estado='Pendiente'", (id,)); db.commit(); cur.close(); db.close()
    flash("Solicitud aceptada. El viaje está en ruta.")
    return redirect(url_for("conductor"))


@app.route("/finalizar/<int:id>", methods=["POST"])
def finalizar(id):
    if not login_required("conductor"):
        return redirect(url_for("login"))
    db = get_db(); cur = db.cursor()
    cur.execute("UPDATE solicitudes SET estado='Finalizado' WHERE id=%s AND estado='En ruta'", (id,)); db.commit(); cur.close(); db.close()
    flash("Viaje finalizado correctamente.")
    return redirect(url_for("conductor"))


# ==============================
# MAPA Y PAGINAS
# ==============================
@app.route("/mapa")
def mapa():
    if "id" not in session:
        return redirect(url_for("login"))
    return render_template("mapa.html")


@app.route("/servicios")
def servicios(): return render_template("servicios.html")

@app.route("/nosotros")
def nosotros(): return render_template("nosotros.html")

@app.route("/contacto")
def contacto(): return render_template("contacto.html")

@app.route("/dashboard")
def dashboard():
    if "id" not in session:
        return redirect(url_for("login"))
    return redirect(url_for("admin" if session.get("rol") == "admin" else "cliente" if session.get("rol") == "cliente" else "conductor"))


# ==============================
# CORREO DE PRUEBA (DESARROLLO)
# ==============================
@app.route("/correo_prueba")
def correo_prueba():
    if not login_required("admin"):
        return redirect(url_for("login"))
    if not app.config.get("MAIL_USERNAME") or not app.config.get("MAIL_PASSWORD"):
        return "Correo no configurado.", 503
    try:
        destinatario = session.get("correo_prueba") or app.config["MAIL_USERNAME"]
        mensaje = Message(
            subject="Prueba RapiMoto Smart",
            sender=app.config["MAIL_USERNAME"],
            recipients=[destinatario],
        )
        mensaje.body = "Prueba de envío desde RapiMoto Smart."
        mail.send(mensaje)
        return "Correo enviado correctamente."
    except Exception as exc:
        return f"Error enviando correo: {exc}", 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=os.getenv("FLASK_DEBUG", "true").lower() == "true")
