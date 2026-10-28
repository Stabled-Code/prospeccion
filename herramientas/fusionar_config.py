"""Al reinstalar: toma la plantilla nueva de un config.json y le pone encima los valores
que la persona ya había cargado (salvo los que todavía dicen COMPLETAR).

Uso: python herramientas/fusionar_config.py <config_anterior.json> <config_nuevo.json>
"""
import json
import sys


def fusionar(plantilla, anterior):
    for clave, valor in anterior.items():
        if clave not in plantilla:
            continue
        if isinstance(valor, dict) and isinstance(plantilla[clave], dict):
            fusionar(plantilla[clave], valor)
        elif "COMPLETAR" not in str(valor):
            plantilla[clave] = valor
    return plantilla


anterior_ruta, nuevo_ruta = sys.argv[1:3]
anterior = json.load(open(anterior_ruta, encoding="utf-8-sig"))
nuevo = json.load(open(nuevo_ruta, encoding="utf-8-sig"))
with open(nuevo_ruta, "w", encoding="utf-8") as f:
    f.write(json.dumps(fusionar(nuevo, anterior), ensure_ascii=False, indent=2) + "\n")
