#include <stdio.h>      // Librería estándar para entrada y salida (printf, fopen, etc.)
#include <stdlib.h>     // Librería para manejo de memoria dinámica (malloc, realloc, free)
#include <string.h>     // Librería para funciones de manejo de cadenas (memcpy, strcmp, etc.)
#include <math.h>       // Librería matemática (sqrt, pow, fabs, NAN)

// Definición de estructura para almacenar cada lectura del archivo CSV
typedef struct {
    char fecha[20];         // Fecha y hora de la medición
    double temperatura;     // Valor numérico de la temperatura
    char tendencia[10];     // Tendencia observada (ALTA, BAJA o ESTABLE)
} Lectura;

// ---------- LECTURA DE CSV ----------
Lectura* leer_csv(const char *nombre, int *total) {
    FILE *f = fopen(nombre, "r");              // Abre el archivo CSV en modo lectura
    if (!f) {                                  // Verifica si hubo error al abrir el archivo
        printf("Error al abrir %s\n", nombre); // Muestra mensaje de error
        return NULL;                           // Devuelve NULL si falla
    }

    char linea[128];                           // Buffer temporal para leer cada línea del archivo
    fgets(linea, sizeof(linea), f);            // Lee la primera línea (encabezado) y la descarta

    int cap = 10, n = 0;                       // Capacidad inicial y contador de lecturas
    Lectura *arr = malloc(cap * sizeof(Lectura)); // Reserva memoria para 10 lecturas inicialmente

    // Bucle que lee línea por línea hasta llegar al final del archivo
    while (fgets(linea, sizeof(linea), f)) {
        // Si el arreglo se llena, duplica su tamaño con realloc
        if (n >= cap) {
            cap *= 2;
            arr = realloc(arr, cap * sizeof(Lectura));
        }
        // Extrae los valores separados por coma (fecha, temperatura, tendencia)
        sscanf(linea, "%19[^,],%lf,%9s", arr[n].fecha, &arr[n].temperatura, arr[n].tendencia);
        n++; // Incrementa el contador de lecturas
    }

    fclose(f);            // Cierra el archivo una vez leídas todas las líneas
    *total = n;           // Guarda en la variable externa el número total de lecturas
    return arr;           // Devuelve el arreglo de estructuras Lectura
}

// ---------- FUNCIÓN DE COMPARACIÓN PARA QSORT ----------
int cmp(const void *a, const void *b) {
    double t1 = ((Lectura*)a)->temperatura;    // Extrae la temperatura del primer elemento
    double t2 = ((Lectura*)b)->temperatura;    // Extrae la temperatura del segundo elemento
    return (t1 > t2) - (t1 < t2);              // Devuelve 1, 0 o -1 según el orden
}

// ---------- FUNCIÓN DE ESTADÍSTICAS ----------
void estadisticas(Lectura *l, int n) {
    if (n == 0) return;                        // Si no hay datos, termina la función

    // --- Mínimo, máximo y promedio ---
    double min = l[0].temperatura;             // Inicializa el mínimo con el primer valor
    double max = l[0].temperatura;             // Inicializa el máximo con el primer valor
    double sum = 0;                            // Acumulador de temperaturas
    int i_min = 0, i_max = 0;                  // Índices de los valores mínimo y máximo

    // Recorre todas las lecturas para calcular min, max y la suma total
    for (int i = 0; i < n; i++) {
        if (l[i].temperatura < min) {          // Si se encuentra un valor menor
            min = l[i].temperatura;
            i_min = i;
        }
        if (l[i].temperatura > max) {          // Si se encuentra un valor mayor
            max = l[i].temperatura;
            i_max = i;
        }
        sum += l[i].temperatura;               // Suma de temperaturas para el promedio
    }
    double media = sum / n;                    // Calcula la media aritmética

    // --- Desviación estándar ---
    double desv = 0;                           // Inicializa acumulador de diferencias al cuadrado
    for (int i = 0; i < n; i++)
        desv += pow(l[i].temperatura - media, 2); // Suma de las diferencias cuadradas
    desv = sqrt(desv / n);                     // Calcula la raíz cuadrada del promedio de diferencias

    // --- Copiamos el arreglo para ordenar sin alterar el original ---
    Lectura *ordenado = malloc(n * sizeof(Lectura)); // Reserva memoria para una copia
    memcpy(ordenado, l, n * sizeof(Lectura));        // Copia los datos originales
    qsort(ordenado, n, sizeof(Lectura), cmp);        // Ordena el arreglo por temperatura

    // --- Mediana ---
    double mediana = (n % 2 == 0) ?                 // Si hay cantidad par de elementos:
        (ordenado[n/2 - 1].temperatura + ordenado[n/2].temperatura) / 2 :
        ordenado[n/2].temperatura;                  // Si es impar, toma el valor central

    // --- Moda ---
    double moda = ordenado[0].temperatura;          // Inicializa la moda con el primer valor
    int max_frec = 1, frec = 1;                     // Contadores de frecuencia
    for (int i = 1; i < n; i++) {
        // Si la diferencia entre dos valores consecutivos es muy pequeña (≈ iguales)
        if (fabs(ordenado[i].temperatura - ordenado[i-1].temperatura) < 0.01)
            frec++;                                 // Aumenta la frecuencia
        else {
            // Si la frecuencia actual supera el máximo, actualiza la moda
            if (frec > max_frec) {
                max_frec = frec;
                moda = ordenado[i-1].temperatura;
            }
            frec = 1;                               // Reinicia el conteo
        }
    }
    if (max_frec == 1) moda = NAN;                  // Si no hay valores repetidos, no hay moda definida

    // --- Impresión de resultados ---
    printf("\n------ ANÁLISIS ESTADÍSTICO ------\n");
    printf("Cantidad de lecturas: %d\n", n);
    printf("Temperatura mínima: %.2f°C (fecha/hora: %s)\n", min, l[i_min].fecha);
    printf("Temperatura máxima: %.2f°C (fecha/hora: %s)\n", max, l[i_max].fecha);
    printf("Media: %.2f°C\n", media);
    printf("Mediana: %.2f°C\n", mediana);

    if (isnan(moda))                              // Si no hay moda, lo aclara
        printf("Moda: no hay valores repetidos\n");
    else
        printf("Moda: %.2f°C\n", moda);

    printf("Desviación estándar: %.2f°C\n", desv); // Muestra la dispersión de los datos

    // Justificación impresa en la consola
    printf("\nJustificación: La desviación estándar se eligió como medida de dispersión porque\n");
    printf("permite cuantificar cuánto se alejan las mediciones del promedio.\n");
    printf("Es más informativa que la varianza y apropiada para datos continuos como la temperatura.\n");

    free(ordenado);                               // Libera la memoria utilizada para la copia
}

// ---------- PROGRAMA PRINCIPAL ----------
int main() {
    int n;                                        // Variable para guardar cantidad de lecturas
    Lectura *l = leer_csv("DatosInformatica2.csv", &n); // Llama a la función para leer el archivo CSV
    if (!l) return 1;                             // Si no se pudo leer el archivo, finaliza el programa

    estadisticas(l, n);                           // Llama a la función que realiza el análisis
    free(l);                                      // Libera la memoria del arreglo dinámico
    return 0;                                     // Finaliza el programa 
}

