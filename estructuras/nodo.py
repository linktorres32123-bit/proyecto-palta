class Nodo:
    def __init__(self,id_usuario,usuario,contrasena_hash):
        self.id_usuario = id_usuario
        self.usuario = usuario
        self.contrasena_hash = contrasena_hash
        self.izquierda = None
        self.derecha = None