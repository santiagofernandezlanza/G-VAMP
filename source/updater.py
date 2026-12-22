# -*- coding: utf-8 -*-
"""
Created on Sun Apr 20 18:34:41 2025

Este fichero contiene la función necesaria para actualizar generar los 
ficheros que se utilizarán en la evaluación del sistema:
    system.cupt: actualización del fichero test.blind.cupt con la predicción 
                 resultante del mezclado tras la ejecución de la función 
                 mergePredictionsInFolder del merger
    golden.cupt: copia exacta del text.cupt

Función principal: update(test_blind_path, merged_predictions)

@author: sflanza
"""
import shutil

import tools

"""
Actualiza el fichero test.blind.cupt con la predicción resultante del mezclado 
tras la ejecución de la función mergePredictionsInFolder del merger. El 
resultado se guarda en el fichero system.cupt. También crea una copia del 
test.cupt original y se guarda con el nombre golden.cupt

Entradas: 
    test_blind_path: Path del fichero test.blind.cupt
    merged_predictions: Lista de las predicciones mezcladas etiquetadas en 
                        formato CUPT

Salidas:
    void: El resultado de la función se guarda en los ficheros system.cupt y 
          golden.cupt
"""
def update(test_blind_path, merged_predictions):
    # Obtiene los datos del fichero test.blind.cupt
    texts, sentences = tools.getDataFromCUPT(test_blind_path)
    # Recorremos todas las oraciones
    for i, sentence in enumerate(sentences):
        # Recorremos todos los tokens de cada oración
        for j, token in enumerate(sentence):
            # Si el identificador del token es menor que la longitud de la 
            # predicción actualizamos la posición 10 del token que es la 
            # correspondiente al etiquetado de MWEs. La posición 10 se 
            # actualiza con lo que indica la predicción correspondiente para 
            # ese token
            if j < len(merged_predictions[i]):
                token[10] = merged_predictions[i][j]
            # Si el identificador del token no es menor que la longitud de la 
            # predicción añadimos "*" en la posición 10 del token
            else:
                token[10] = "*"
        # Ajustamos las MWEs que caen en líneas que no admiten anotación
        cleanNonAnnotatableTokens(sentence)
    # Creamos el directorio postprocess
    path_postprocess = tools.replace_last_occurrence_and_make_dir(test_blind_path, "\\", "postprocess")
    path_postprocess = tools.replace_last_occurrence_and_make_dir(test_blind_path, "/", "postprocess")
    # Guardamos el test.blind.cupt con la información actualizada con el 
    # nombre de fichero system.cupt
    tools.saveToCUPT(path_postprocess, texts, sentences,"test.blind.cupt", "system")
    # Copiamos el test.cupt y lo guardamos con el nombre de fichero golden.cupt
    test_path_from = test_blind_path.replace("test.blind.cupt", "test.cupt")
    test_path_to = path_postprocess.replace("test.blind.cupt", "golden.cupt")
    shutil.copy(test_path_from, test_path_to)

"""
Arreglo de formato: el modelo puede anotar intervalos (palabras contraídas, 
p.ej. 3-4) y nodos vacíos (p.ej. 18.1), que en el formato CUPT sólo admiten 
"*". Pendiente: excluirlos de la entrada del modelo.

Para cada oración en la que alguno de ellos está anotado:
    1.- Se pone "*" en los intervalos y nodos vacíos.
    2.- Las MWEs conservan exactamente los mismos tokens que tenían. No se 
        añade ninguna MWE a ningún token.
    3.- Si a una MWE le quedan menos de 2 tokens se elimina.
    4.- Si la categoría estaba en un intervalo o nodo vacío pasa al primer 
        token que le queda a la MWE.
    5.- Sólo si se ha eliminado alguna MWE se renumeran las restantes, 
        conservando su orden. En caso contrario se mantiene la numeración.
Las oraciones sin anotaciones en intervalos ni nodos vacíos no se modifican.

Entradas: 
    sentence: Lista de tokens (se modifica la columna 10)
"""
def cleanNonAnnotatableTokens(sentence):
    # Si ningún intervalo ni nodo vacío está anotado no se hace nada
    if not any(not isAnnotatableToken(t) and annotated(t) for t in sentence):
        return
    numbers = []      # Todas las MWEs de la oración, en orden de aparición
    categories = {}   # MWE -> categoría
    positions = {}    # MWE -> índices de los tokens anotables en los que aparece
    for j, token in enumerate(sentence):
        if not annotated(token):
            continue
        for code in token[10].split(";"):
            number, _, category = code.partition(":")
            if number not in numbers:
                numbers.append(number)
            if category:
                categories[number] = category
            if isAnnotatableToken(token):
                positions.setdefault(number, []).append(j)
    # Se conservan las MWEs con categoría y al menos 2 tokens anotables
    kept = [n for n in numbers
            if n in categories and len(positions.get(n, [])) >= 2]
    # Sólo se renumera si se ha eliminado alguna MWE
    if len(kept) < len(numbers):
        order = sorted(kept, key=lambda n: int(n) if n.isdigit() else 0)
        new_number = {n: str(i) for i, n in enumerate(order, start=1)}
    else:
        new_number = {n: n for n in kept}
    # Se reescribe la columna 10
    for j, token in enumerate(sentence):
        if not isAnnotatableToken(token):
            token[10] = "*"
            continue
        if not annotated(token):
            continue
        codes = []
        for code in token[10].split(";"):
            number = code.partition(":")[0]
            if number in new_number:
                code = new_number[number]
                # La categoría va en el primer token de la MWE
                if positions[number][0] == j:
                    code = code + ":" + categories[number]
                codes.append(code)
        token[10] = ";".join(codes) if codes else "*"

def isAnnotatableToken(token):
    return token[0].isdigit()

def annotated(token):
    return token[10] != "*"