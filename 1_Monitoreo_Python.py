import pyfirmata                     # Comunicación entre Python y Arduino mediante el protocolo Firmata
import time                          # Control de tiempos y retardos
import csv                           # Escritura de archivos CSV
from datetime import datetime        # Obtención de fecha y hora actual

# 1. CLASE DE CONFIGURACIÓN Y PARÁMETROS
class Parametros:
    """Clase para encapsular todas las constantes y parámetros del sistema."""
    CALIBRACION = 0.1606              # Factor de corrección para el sensor
    TENDENCIA_UMBRAL = 0.01           # 1% del promedio: umbral para ALTA/BAJA
    N_PROMEDIO = 5                    # Cantidad de lecturas consideradas en el promedio
    TIEMPO_TENDENCIA_FLASH = 0.5      # Duración del parpadeo de tendencia (segundos)
    TIEMPO_LED_FLASH = 0.05           # Duración del destello sincronizado (50 ms)
    CICLO_INICIAL = 3.5               # Tiempo de lectura inicial (segundos)
    PIN_SENSOR = 1                    # Pin analógico del sensor LM35 (A1)
    PIN_BOTON = 7                     # Pin digital del pulsador
    PIN_ROJO = 8                      # Pin del LED rojo
    PIN_AMARILLO = 9                  # Pin del LED amarillo
    PIN_VERDE = 10                    # Pin del LED verde
    NOMBRE_ARCHIVO_CSV = "DatosInformatica2.csv"  # Archivo donde se guardan las lecturas

# 2. CLASES DE HARDWARE (Componentes físicos)
class Sensor:
    def __init__(self, board, pin_analogico):
        self.board = board            # Guarda la referencia de la placa Arduino
        self.pin = self.board.get_pin(f'a:{pin_analogico}:i')  # Configura pin analógico como entrada
    
    def leer_temperatura(self):
        lectura = self.pin.read()     # Lee el valor normalizado (0.0 a 1.0)
        if lectura is None:           # Si no hay lectura válida, genera error
            raise ValueError("Error: No se pudo leer el valor del pin analógico.")
        print(f"Lectura RAW (0.0 a 1.0): {lectura:.4f}")  # Muestra valor leído
        temp = lectura * 5 * 100 * Parametros.CALIBRACION  # Convierte a °C
        return temp                   # Devuelve temperatura calculada

class PanelLeds:
    def __init__(self, board, p_rojo, p_amarillo, p_verde):
        self.board = board
        self.pin_r = self.board.get_pin(f'd:{p_rojo}:o')      # Configura pin del LED rojo como salida
        self.pin_a = self.board.get_pin(f'd:{p_amarillo}:o')  # Configura pin del LED amarillo como salida
        self.pin_v = self.board.get_pin(f'd:{p_verde}:o')     # Configura pin del LED verde como salida
    
    def apagar_todo(self):
        self.pin_v.write(0)           # Apaga LED verde
        self.pin_a.write(0)           # Apaga LED amarillo
        self.pin_r.write(0)           # Apaga LED rojo
    
    def prender_todo(self):
        self.pin_v.write(1)           # Enciende LED verde
        self.pin_a.write(1)           # Enciende LED amarillo
        self.pin_r.write(1)           # Enciende LED rojo
    
    def destello_sincronico(self, duracion=Parametros.TIEMPO_LED_FLASH):
        """Destello bloqueante de 50ms para indicar evento."""
        self.prender_todo()           # Enciende todos los LEDs
        time.sleep(duracion)          # Espera 50 ms
        self.apagar_todo()            # Apaga los LEDs

    def controlar_luz(self, color_a_encender):
        """Enciende un solo LED (o todos) y apaga los demás."""
        self.apagar_todo()            # Asegura que no queden otros encendidos
        if color_a_encender == "ROJO":
            self.pin_r.write(1)       # Enciende solo el rojo
        elif color_a_encender == "AMARILLO":
            self.pin_a.write(1)       # Enciende solo el amarillo
        elif color_a_encender == "VERDE":
            self.pin_v.write(1)       # Enciende solo el verde
        elif color_a_encender == "TODOS":
            self.prender_todo()       # Enciende los tres

class Pulsador:
    def __init__(self, board, pin_digital):
        self.board = board
        self.pin = self.board.get_pin(f'd:{pin_digital}:i')  # Configura pin del botón como entrada
    
    def check_presionado(self):
        return self.pin.read() == 1    # Devuelve True si el botón está presionado

# 3. CLASE DE ANÁLISIS DE DATOS (Lógica)
class AnalisisDatos:
    @staticmethod
    def calcular_promedio(data, n_eventos=Parametros.N_PROMEDIO):
        """Calcula el promedio de los últimos N eventos."""
        if len(data) == 0: return 0   # Si no hay datos, devuelve 0
        if len(data) <= n_eventos:    # Si hay menos de N datos, promedia todos
            return sum(data) / len(data)
        else:
            return sum(data[-n_eventos:]) / n_eventos  # Promedio de las últimas N lecturas

    @staticmethod
    def obtener_tendencia_texto(diferencia, promedio_actual, umbral=Parametros.TENDENCIA_UMBRAL):
        """Determina si la tendencia es ALTA, BAJA o ESTABLE."""
        error_relativo = umbral * promedio_actual  # 1% del promedio
        if promedio_actual == 0: return "ESTABLE"  # Evita divisiones
        if diferencia < -error_relativo: return "BAJA"
        elif abs(diferencia) <= error_relativo: return "ESTABLE"
        else: return "ALTA"

    @staticmethod
    def obtener_led_requerido(diferencia, promedio_actual, N_actuales, n_eventos=Parametros.N_PROMEDIO):
        """Retorna el color del LED que debe encenderse según la tendencia."""
        if N_actuales < n_eventos: return "TODOS"  # Si hay pocas lecturas, prende todos
        error_relativo = Parametros.TENDENCIA_UMBRAL * promedio_actual
        if diferencia > error_relativo: return "ROJO"         # Temperatura sube
        elif abs(diferencia) <= error_relativo: return "AMARILLO"  # Estable
        else: return "VERDE"                                 # Temperatura baja

# 4. CONFIGURACIÓN E INICIALIZACIÓN
try:
    board = pyfirmata.Arduino('COM3')    # Conecta con el Arduino en el puerto COM3
    iterador = pyfirmata.util.Iterator(board)  # Crea el iterador para leer pines
    iterador.start()                     # Inicia el iterador (necesario para lecturas analógicas)
except Exception as e:
    print(f"Error: No se pudo conectar a Arduino o iniciar PyFirmata. {e}")  # Mensaje de error
    exit()                               # Termina el programa si falla la conexión

sensor_temp = Sensor(board, Parametros.PIN_SENSOR)      # Crea el objeto sensor
boton_control = Pulsador(board, Parametros.PIN_BOTON)   # Crea el objeto botón
panel_leds = PanelLeds(board, Parametros.PIN_ROJO, Parametros.PIN_AMARILLO, Parametros.PIN_VERDE)  # Crea el panel de LEDs
time.sleep(1)                            # Espera 1 segundo para estabilizar

# Variables de estado y control
temp_history = []                        # Guarda las temperaturas medidas
avg_history = []                         # Guarda los promedios
date_history = []                        # Guarda la fecha y hora de cada lectura
trend_history = []                       # Guarda las tendencias (ALTA/BAJA/ESTABLE)
cycle_time = Parametros.CICLO_INICIAL    # Tiempo de lectura inicial (3.5 s)
last_read_time = time.time()             # Guarda el momento de la última lectura
active = True                            # Controla el bucle principal
is_pressed = False                       # Indica si el botón está presionado
show_trend_mode = False                  # Indica si se está mostrando la tendencia
trend_start_time = 0                     # Momento en que comenzó el parpadeo
last_trend_diff = 0                      # Última diferencia temp-promedio
last_flash_time = time.time()            # Último destello del LED
n_current = 0                            # Número de lecturas realizadas
press_start_time = 0                     # Momento en que se presionó el botón

# Mensajes por consola
print("\n---------------------------------------------------------")
print("          Estación de Monitoreo de TEMPERATURA")
print("---------------------------------------------------------")
print("Uso del Pulsador:") 
print("  - Presionar < 1.0s: FINALIZA el programa.")
print("  - Presionar >= 1.0s: CONFIGURA la frecuencia de lectura (tiempo de ciclo).")
print("    - 1.0s a 2.5s -> Ciclo: 2.5s (Mínimo)")
print("    - 2.5s a 10.0s -> Ciclo = tiempo pulsado")
print("    - > 10.0s -> Ciclo: 10.0s (Máximo)")
print("---------------------------------------------------------")
print(f"Sensor calibrado. Frecuencia inicial: {cycle_time} segundos.")

# 5. BUCLE PRINCIPAL DE MONITOREO
try:
    while active:                        # Bucle principal mientras esté activo
        current_time = time.time()       # Tiempo actual
        
        # --- A. LÓGICA DEL PULSADOR ---
        if boton_control.check_presionado():            # Si el botón está presionado
            if not is_pressed:                          # Si recién se presionó
                is_pressed = True                       # Marca como presionado
                press_start_time = current_time         # Guarda inicio de pulsación
                last_flash_time = current_time          # Reinicia tiempo de destello
                panel_leds.apagar_todo()                # Apaga LEDs
                print("\nPulsador presionado: Iniciando modo configuración de ciclo...")
            if current_time - last_flash_time >= 1.0:   # Cada 1 segundo
                panel_leds.destello_sincronico()        # Hace parpadear LEDs
                print(f"  > Tiempo pulsado: {current_time - press_start_time:.1f}s")
                last_flash_time = current_time
            required_led = AnalisisDatos.obtener_led_requerido(  # Determina LED según última tendencia
                last_trend_diff, avg_history[-1] if avg_history else 0, n_current)
            panel_leds.controlar_luz(required_led)      # Muestra ese color
        else:                                           # Si el botón fue liberado
            if is_pressed:                              # Solo si antes estaba presionado
                press_duration = current_time - press_start_time  # Calcula duración
                is_pressed = False                      # Marca como liberado
                panel_leds.apagar_todo()                # Apaga LEDs
                if press_duration < 1.0:                # Pulsación corta
                    active = False                      # Termina el programa
                    print("\nAcción: Finalizar programa (pulsación corta).")
                else:                                   # Pulsación larga
                    print(f"\nAcción: Configurar ciclo ({press_duration:.3f}s)")
                    if 1.0 <= press_duration < 2.5:     # Ciclo mínimo
                        cycle_time = 2.5
                    elif press_duration >= 10.0:        # Ciclo máximo
                        cycle_time = 10.0
                    else:                               # Ciclo personalizado
                        cycle_time = press_duration
                    print(f"  > Nuevo ciclo: {cycle_time:.1f} segundos")

        # --- B. LECTURA DEL SENSOR Y CÁLCULO ---
        if not is_pressed and (current_time - last_read_time) >= cycle_time:  # Si pasó el tiempo del ciclo
            panel_leds.destello_sincronico()            # Destello rápido
            try:
                temp = sensor_temp.leer_temperatura()   # Lee temperatura
            except ValueError as e:
                print(f"Error de lectura del sensor: {e}")
                time.sleep(0.5)
                continue
            temp_history.append(temp)                   # Guarda temperatura
            fecha_hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")  # Fecha actual
            date_history.append(fecha_hora)             # Guarda timestamp
            n_current = len(temp_history)               # Actualiza contador
            avg = AnalisisDatos.calcular_promedio(temp_history)        # Calcula promedio
            temp_diff = temp - avg                      # Diferencia actual
            trend_text = AnalisisDatos.obtener_tendencia_texto(temp_diff, avg)  # Determina tendencia
            avg_history.append(avg)
            trend_history.append(trend_text)
            print(f'T: {temp:.2f}°C | PROMEDIO: {avg:.2f}°C | Tendencia: {trend_text}')
            last_trend_diff = temp_diff                 # Guarda última diferencia
            show_trend_mode = True                      # Activa modo visualización
            trend_start_time = current_time             # Guarda inicio de parpadeo
            last_read_time = current_time               # Actualiza tiempo de lectura

        # --- C. CONTROL DE VISUALIZACIÓN DE TENDENCIA ---
        if show_trend_mode and not is_pressed:          # Si está en modo visualización
            if (current_time - trend_start_time) < Parametros.TIEMPO_TENDENCIA_FLASH:
                avg_for_trend = avg_history[-1] if avg_history else 0
                required_led = AnalisisDatos.obtener_led_requerido(last_trend_diff, avg_for_trend, n_current)
                panel_leds.apagar_todo()
                if required_led == "TODOS": panel_leds.prender_todo()
                elif (int((current_time - trend_start_time) * 2) % 2 == 0):
                    panel_leds.controlar_luz(required_led)  # Parpadea LED de tendencia
            else:
                show_trend_mode = False
                panel_leds.apagar_todo()
        elif n_current < Parametros.N_PROMEDIO and not is_pressed:
            panel_leds.prender_todo()                  # Enciende todos (fase inicial)
        elif not is_pressed and not show_trend_mode:
            panel_leds.apagar_todo()                   # Apaga LEDs si no hay actividad
        time.sleep(0.01)                               # Espera 10 ms antes del siguiente ciclo

except KeyboardInterrupt:                              # Si el usuario interrumpe con Ctrl+C
    print("\nPrograma interrumpido manualmente por el usuario.")
except Exception as e:                                 # Si ocurre un error inesperado
    print(f"\nOcurrió un error inesperado: {e}")

finally:                                               # Siempre se ejecuta al salir
    print(f"\nGuardando datos en '{Parametros.NOMBRE_ARCHIVO_CSV}'...")
    try:
        with open(Parametros.NOMBRE_ARCHIVO_CSV, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Fecha y Hora', 'Temperatura', 'Tendencia'])  # Encabezado
            for i in range(len(temp_history)):
                writer.writerow([date_history[i], temp_history[i], trend_history[i]])  # Guarda cada fila
        print("Datos guardados con éxito.")
    except Exception as e:
        print(f"Error al guardar CSV: {e}")
    panel_leds.apagar_todo()                           # Apaga LEDs antes de salir
    board.exit()                                       # Cierra conexión con Arduino
    print("Programa terminado. Conexión a Arduino cerrada.")
