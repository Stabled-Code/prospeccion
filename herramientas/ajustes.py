"""Ajustes de la corrida, leídos de variables de entorno.

Los valores por defecto viven acá para que nada dependa de configurar algo
antes, pero se pueden pisar por entorno sin tocar el código:

    export PROSPECCION_MAX_LEADS=20
    export PROSPECCION_ROLES_LINKEDIN="Gerente General;CFO;Jefe de Compras"
    export PROSPECCION_INDUSTRIAS="Agricultura;Industria manufacturera"
    export PROSPECCION_TERMINOS_EMPRESA="Importadora;Distribuidora;Representaciones"

Ojo con los separadores, no son todos iguales:

- `PROSPECCION_ROLES_LINKEDIN` y `PROSPECCION_TERMINOS_EMPRESA` van separados por
  **coma**, porque ninguno de esos valores tiene comas adentro.
- `PROSPECCION_INDUSTRIAS` va separado por **punto y coma**, porque los nombres
  de industria de LinkedIn sí tienen comas adentro
  ("Agricultura, ganadería, ingeniería forestal").
"""
import os

MAX_LEADS = 20

# --- Cargos que se buscan con search_people ---------------------------------
# Los dos perfiles que importan para venderle a un importador boliviano: quien
# firma el gasto y quien importa.
ROLES_LINKEDIN = [
    # quien decide y firma: dueño, dirección, finanzas
    "Gerente General", "Director General", "Dueño", "Propietario", "Socio",
    "Socio Gerente", "CEO", "Chief Executive Officer", "Managing Director",
    "Owner", "Business Owner", "Founder", "Co-Founder",
    "CFO", "Chief Financial Officer", "Director Financiero", "Finance Director",
    "Gerente de Finanzas", "Gerente Financiero", "Jefe de Finanzas",
    "Head of Finance", "Finance Manager",
    "Gerente de Administración y Finanzas", "Administration and Finance Manager",
    "Accounting Manager", "Jefe de Contabilidad", "Treasury Manager",
    "Responsable de Tesorería", "Tesorero",
    # quien importa
    "Comercio Exterior", "Importaciones", "Jefe de Importaciones",
    "Encargado de Importaciones", "Compras Internacionales",
    "Gerente de Compras", "Jefe de Compras", "Procurement", "Supply Chain",
    "Foreign Trade", "Import Manager",
]

# --- Industrias objetivo (taxonomía de LinkedIn) -----------------------------
# OJO: esto NO se le puede pasar a `search_companies` del MCP — esa herramienta
# busca por nombre e ignora cualquier filtro. Las industrias sirven para dos
# cosas: elegir en qué verticales buscar, y clasificar lo que encontramos (es la
# fuente natural para la columna `linkedin_sector` cuando no viene de LinkedIn).
INDUSTRIAS = [
    "Agricultura",
    "Agricultura, ganadería, ingeniería forestal",
    "Comercio al por mayor de materias primas agrarias",
    "Fabricación de productos químicos para agricultura",
    "Importación y exportación al por mayor",
    "Importación y exportación",
    "Industria manufacturera",
    "Fabricación de productos textiles",
    "Desarrollo y comercio internacional",
    "Transporte, logística, cadena de suministro y almacenamiento",
    "Petróleo y gas",
    "Petróleo, gas y minería",
    "Extracción de petróleo",
    "Comercio al por mayor de petróleo y productos derivados",
    "Fabricación de productos de petróleo y carbón",
    "Comercio al por mayor de materiales de construcción",
    "Materiales de construcción",
    "Fabricación de productos farmacéuticos",
    "Comercio al por mayor de productos farmacéuticos y artículos diversos",
    "Comercio al por mayor",
    "Comercio al por mayor de maquinaria",
    "Comercio al por mayor de equipos informáticos",
    "Comercio al por mayor de electrodomésticos y productos eléctricos y electrónicos",
]

# --- Palabras clave de nombre de empresa -------------------------------------
# Esto sí es directamente accionable: son términos que van como `textQuery` en
# Google Maps y como nombre en `search_companies`. Es el eje que el usuario
# también usa sin filtro de industria ("Sin industria"), o sea que el nombre
# por sí solo tiene que alcanzar para encontrar importadores.
TERMINOS_EMPRESA = [
    "Importadora", "Importador", "Distribuidora", "Distribuidor oficial",
    "Distribuidor autorizado", "Distribuidor exclusivo", "Representaciones",
    "Representante exclusivo", "Concesionario", "Franquicia",
    "Marcas internacionales",
    # el eje de comercio exterior, que el usuario usa como búsqueda aparte
    "importación", "exportación", "comercio exterior", "proveedor internacional",
]


def _entero(nombre, por_defecto):
    crudo = (os.environ.get(nombre) or "").strip()
    if not crudo:
        return por_defecto
    try:
        return int(crudo)
    except ValueError:
        raise SystemExit(f"{nombre} tiene que ser un entero, no {crudo!r}")


def _lista(nombre, por_defecto, separador):
    crudo = (os.environ.get(nombre) or "").strip()
    if not crudo:
        return list(por_defecto)
    return [x.strip() for x in crudo.split(separador) if x.strip()]


def max_leads():
    """Tope de leads nuevos por corrida."""
    return _entero("PROSPECCION_MAX_LEADS", MAX_LEADS)


def roles_linkedin():
    """Cargos a buscar en LinkedIn, en orden de prioridad."""
    return _lista("PROSPECCION_ROLES_LINKEDIN", ROLES_LINKEDIN, ",")


def industrias():
    """Industrias objetivo (taxonomía LinkedIn, separadas por punto y coma)."""
    return _lista("PROSPECCION_INDUSTRIAS", INDUSTRIAS, ";")


def terminos_empresa():
    """Palabras clave de nombre de empresa (separadas por coma)."""
    return _lista("PROSPECCION_TERMINOS_EMPRESA", TERMINOS_EMPRESA, ",")