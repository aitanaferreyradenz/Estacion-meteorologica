import socket                   # Modulo para comunicacion de red mediante sockets TCP/IP
import pyfirmata                 # Libreria para comunicar Python con Arduino usando el protocolo Firmata
import time                      # Permite pausar la ejecucion y manejar intervalos de tiempo
from datetime import datetime    # Para obtener la fecha y hora actuales del sistema

# --- CONFIGURACION TCP ---
HOST = "0.0.0.0"    # Direccion IP del servidor: "0.0.0.0" indica que escucha en todas las interfaces disponibles
PORT = 5000         # Puerto TCP donde se establece la comunicacion con el cliente

# --- CONFIGURACION ARDUINO ---
BOARD_PORT = 'COM3' # Puerto serie donde esta conectado el Arduino (ajustar segun el equipo)
CALIBRACION = 0.1606 # Factor de calibracion que ajusta la conversion de voltaje a temperatura
ERROR = 0.01          # Margen de error o tolerancia (no se usa directamente pero puede servir para ajustes)

# Inicializar Arduino
board = pyfirmata.Arduino(BOARD_PORT)   # Crea un objeto Arduino conectado al puerto especificado
it = pyfirmata.util.Iterator(board)     # Crea un hilo iterador que permite leer los pines analogicos sin bloqueo
it.start()                              # Inicia el iterador para comenzar a recibir lecturas
sensor = board.get_pin('a:1:i')         # Configura el pin analogico A1 como entrada (i = input) para el LM35

# Crear servidor TCP
server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # Crea un socket TCP
server.bind((HOST, PORT))                                   # Asocia el socket a la direccion IP y puerto definidos
server.listen(1)                                            # Pone el socket en modo escucha, permitiendo 1 conexion entrante
print(f"Servidor escuchando en {HOST}:{PORT}")              # Informa por consola que el servidor esta listo

conn, addr = server.accept()                                # Espera a que un cliente se conecte; devuelve conexion y direccion
print(f"Cliente conectado desde {addr}")                    # Muestra la direccion IP del cliente conectado

try:
    while True:                                             # Bucle principal del servidor (funciona indefinidamente)
        lectura = sensor.read()                             # Lee el valor analogico del sensor (entre 0 y 1)
        if lectura is not None:                             # Si la lectura es valida (no es None) continua
            temp = lectura * 5 * 100 * CALIBRACION          # Convierte el valor leido en grados Celsius
                                                            # (5V * 100 para LM35, ajustado por el factor de calibracion)
            fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # Obtiene la fecha y hora actuales con formato legible
            # Formato simple: temperatura|fecha
            mensaje = f"{temp:.2f}|{fecha}"                 # Crea el mensaje que se enviara al cliente, con 2 decimales

            try:
                conn.sendall(mensaje.encode('utf-8'))       # Envia el mensaje al cliente, codificado en formato UTF-8
            except BrokenPipeError:                         # Captura el error si el cliente se desconecta
                print("Cliente desconectado, esperando reconexion...")  # Mensaje de aviso
                conn, addr = server.accept()                # Espera a que el cliente vuelva a conectarse
                print(f"Cliente reconectado desde {addr}")  # Muestra la nueva conexion
        time.sleep(1)                                       # Espera 1 segundo antes de la siguiente lectura

except KeyboardInterrupt:                                   # Si el usuario presiona Ctrl+C
    print("Servidor detenido por usuario")                  # Se muestra un mensaje de finalizacion

finally:
    conn.close()                                            # Cierra la conexion con el cliente
    server.close()                                          # Cierra el socket del servidor
    board.exit()                                            # Finaliza la comunicacion con Arduino
    print("Servidor cerrado")                               # Mensaje final de cierre del programa
