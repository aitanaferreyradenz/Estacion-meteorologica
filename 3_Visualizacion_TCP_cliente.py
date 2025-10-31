import socket                        # Modulo que permite crear y manejar la conexion TCP/IP con el servidor
import matplotlib.pyplot as plt      # Libreria para graficar los datos recibidos en tiempo real
from datetime import datetime        # Para convertir la fecha recibida desde el servidor a objeto datetime
import matplotlib.dates as mdates    # Permite formatear los ejes del grafico con formato horario

SERVER_IP = "192.168.1.118"          # Direccion IP del servidor (debe coincidir con la IP del equipo que ejecuta el servidor)
PORT = 5000                          # Puerto TCP por donde se realizara la conexion (debe ser el mismo que en el servidor)

temperaturas = []                    # Lista para almacenar los valores de temperatura recibidos
fechas = []                          # Lista para almacenar los valores de fecha/hora correspondientes

# Crear socket cliente
cliente = socket.socket(socket.AF_INET, socket.SOCK_STREAM) # Crea un socket TCP cliente
cliente.connect((SERVER_IP, PORT))                          # Establece la conexion con el servidor mediante su IP y puerto
print(f"Conectado al servidor {SERVER_IP}:{PORT}")          # Mensaje de confirmacion de conexion exitosa

plt.ion()                          # Activa el modo interactivo de matplotlib (permite actualizar el grafico en vivo)
plt.figure(figsize=(10, 5))        # Crea una figura de 10x5 pulgadas para mostrar el grafico

def actualizarGrafica(temperaturas, fechas):                # Define la funcion que actualiza el grafico cada vez que llega un nuevo dato
    plt.clf()                                               # Limpia el grafico anterior para dibujar el nuevo
    if len(temperaturas) > 0:                               # Solo grafica si hay datos disponibles
        plt.plot(fechas, temperaturas, marker='o', color='blue')  # Dibuja la curva de temperatura vs tiempo con puntos azules
        plt.xlabel("Tiempo")                                 # Etiqueta del eje X
        plt.ylabel("Temperatura (C)")                        # Etiqueta del eje Y
        plt.title("Temperatura en tiempo real")               # Titulo del grafico
        plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M:%S'))  # Da formato de hora a las marcas del eje X
        plt.xticks(rotation=45)                               # Rota las etiquetas del eje X para mejor lectura
        plt.grid(True)                                        # Activa la cuadricula de referencia
    plt.pause(0.1)                                           # Pausa breve para actualizar el grafico (sin bloquear el bucle)

try:
    while True:                                              # Bucle principal: escucha permanentemente datos del servidor
        datos = cliente.recv(1024).decode('utf-8')           # Recibe hasta 1024 bytes del servidor y los decodifica como texto
        if datos:                                            # Si hay datos validos, continua
            partes = datos.strip().split('|')                # Divide el mensaje en partes usando el delimitador '|'
            if len(partes) == 2:                             # Verifica que haya exactamente dos campos (temperatura y fecha)
                temp = float(partes[0])                      # Convierte el primer campo a numero decimal (temperatura)
                fecha = datetime.strptime(partes[1], "%Y-%m-%d %H:%M:%S")  # Convierte el segundo campo en objeto datetime
                temperaturas.append(temp)                    # Agrega la nueva temperatura a la lista
                fechas.append(fecha)                         # Agrega la nueva fecha/hora a la lista
                actualizarGrafica(temperaturas, fechas)      # Llama a la funcion para refrescar el grafico
                print(f"Recibido: {temp:.2f}C | {fecha}")    # Muestra por consola la lectura recibida

except KeyboardInterrupt:                                    # Captura Ctrl+C para terminar el programa manualmente
    print("Cliente detenido por usuario")                    # Muestra mensaje de cierre controlado

finally:
    cliente.close()                                          # Cierra la conexion con el servidor
    plt.ioff()                                               # Desactiva el modo interactivo de matplotlib
    print("Conexion cerrada")                                # Mensaje final indicando que el cliente termino correctamente
