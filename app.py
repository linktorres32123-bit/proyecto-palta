from flask import Flask, render_template, request, redirect, url_for, session, flash
import tensorflow as tf
import numpy as np
from PIL import Image
from pathlib import Path
from uuid import uuid4
from datetime import datetime
from werkzeug.security import generate_password_hash
from werkzeug.utils import secure_filename
from estructuras.arbol import ArbolUsuarios
from estructuras.pila_historial import PilaHistorial
from database import crear_tablas, guardar_usuario, obtener_usuarios, guardar_registro, obtener_registros_usuario, eliminar_registro
app = Flask(__name__)
app.secret_key = "clave_secreta_proyecto_aguacate"
CARPETA_PROYECTO = Path(__file__).resolve().parent
UPLOAD_FOLDER = CARPETA_PROYECTO / "static" / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
crear_tablas()
usuarios = ArbolUsuarios()
for cuenta in obtener_usuarios():
    usuarios.insertar(cuenta["id"], cuenta["usuario"], cuenta["contrasena_hash"])
RUTA_MODELO = CARPETA_PROYECTO / "modelo.tflite"
interpreter = tf.lite.Interpreter(model_path=str(RUTA_MODELO))
interpreter.allocate_tensors()
input_details = interpreter.get_input_details()
output_details = interpreter.get_output_details()
def predict_image(path):
    imagen = Image.open(path).convert("RGB")
    imagen = imagen.resize((224, 224))
    imagen = np.array(imagen, dtype=np.float32)
    imagen = np.expand_dims(imagen, axis=0)
    interpreter.set_tensor(input_details[0]["index"], imagen)
    interpreter.invoke()
    prediccion = interpreter.get_tensor(output_details[0]["index"])[0]
    clases = ["Anthracnose", "Healthy", "Scab"]
    indice = int(np.argmax(prediccion))
    clase = clases[indice]
    confianza = float(prediccion[indice]) * 100
    print("Resultado:", clase)
    print("Confianza:", confianza)
    return clase, confianza
@app.route("/")
def home():
    if "usuario_id" in session:
        return redirect(url_for("principal"))
    return render_template("login.html")
@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "GET":
        return render_template("registro.html")
    usuario = request.form.get("usuario", "").strip().lower()
    contrasena = request.form.get("contrasena", "")
    confirmar = request.form.get("confirmar", "")
    if len(usuario) < 3:
        return render_template("registro.html", error="El usuario debe tener al menos 3 caracteres.")
    if len(contrasena) < 4:
        return render_template("registro.html", error="La contraseña debe tener al menos 4 caracteres.")
    if contrasena != confirmar:
        return render_template("registro.html", error="Las contraseñas no coinciden.")
    if usuarios.buscar_usuario(usuario) is not None:
        return render_template("registro.html", error="Ese nombre de usuario ya está registrado.")
    contrasena_hash = generate_password_hash(contrasena)
    id_usuario = guardar_usuario(usuario, contrasena_hash)
    if id_usuario is None:
        return render_template("registro.html", error="No se pudo crear la cuenta.")
    usuarios.insertar(id_usuario, usuario, contrasena_hash)
    flash("Cuenta creada correctamente. Ya puede iniciar sesión.")
    return redirect(url_for("home"))
@app.route("/login", methods=["POST"])
def login():
    usuario = request.form.get("usuario", "").strip().lower()
    contrasena = request.form.get("contrasena", "")
    usuario_encontrado = usuarios.autenticar(usuario, contrasena)
    if usuario_encontrado is None:
        return render_template("login.html", error="Usuario o contraseña incorrectos.")
    session["usuario_id"] = usuario_encontrado.id_usuario
    session["usuario"] = usuario_encontrado.usuario
    return redirect(url_for("principal"))
@app.route("/principal")
def principal():
    if "usuario_id" not in session:
        return redirect(url_for("home"))
    return render_template("index.html", usuario=session["usuario"])
@app.route("/upload", methods=["POST"])
def upload():
    if "usuario_id" not in session:
        return redirect(url_for("home"))
    archivo = request.files.get("imagen")
    if archivo is None or archivo.filename == "":
        return render_template("index.html", usuario=session["usuario"], error="Seleccione una imagen.")
    nombre_original = secure_filename(archivo.filename)
    nombre_guardado = str(uuid4()) + "_" + nombre_original
    ruta = UPLOAD_FOLDER / nombre_guardado
    archivo.save(str(ruta))
    resultado, confianza = predict_image(ruta)
    resultados_espanol = {
        "Anthracnose": "Antracnosis",
        "Healthy": "Aguacate sano",
        "Scab": "Sarna o roña"
    }
    ahora = datetime.now()
    fecha = ahora.strftime("%d/%m/%Y")
    hora = ahora.strftime("%H:%M:%S")
    guardar_registro(session["usuario_id"], nombre_guardado, resultados_espanol[resultado], fecha, hora)
    imagen_url = url_for("static", filename="uploads/" + nombre_guardado)
    return render_template("index.html", usuario=session["usuario"], resultado=resultado, confianza=round(confianza, 2), imagen=imagen_url)
@app.route("/registros")
def registros():
    if "usuario_id" not in session:
        return redirect(url_for("home"))
    pila = PilaHistorial()
    registros_usuario = obtener_registros_usuario(session["usuario_id"])
    for registro in registros_usuario:
        pila.apilar(registro["id"], registro["imagen"], registro["resultado"], registro["fecha"], registro["hora"])
    historial = pila.obtener_historial()
    return render_template("historial.html", usuario=session["usuario"], historial=historial)
@app.route("/eliminar-registro/<int:id_registro>", methods=["POST"])
def eliminar_historial(id_registro):
    if "usuario_id" not in session:
        return redirect(url_for("home"))
    nombre_imagen = eliminar_registro(id_registro, session["usuario_id"])
    if nombre_imagen is not None:
        ruta_imagen = UPLOAD_FOLDER / nombre_imagen
        if ruta_imagen.exists():
            ruta_imagen.unlink()
    return redirect(url_for("registros"))
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))
if __name__ == "__main__":
    app.run(debug=True)