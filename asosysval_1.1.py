#! /usr/bin/env python3
# -*- coding: utf-8; -*-

version="v0.1.0"

"""
    Validation `asosysval` (xv6) v0.1.0.

    Ampliación de Sistemas Operativos (Curso 2026/2027)
    Departamento de Ingeniería y Tecnología de Computadores
    Facultad de Informática de la Universidad de Murcia
"""


################################################################################

import os
import re
import sys
import unicodedata
import zipfile

autors = "autores.txt"
xv6dir = "xv6"

# Programas de prueba que deben estar en 'user/' y en UPROGS de 'user/Makefile'
TESTS = ["dup2test", "exitwait", "tsbrk1", "tsbrk2", "tsbrk3", "tsbrk4", "tsbrk5", "tprio"]

# Número de CPU que debe fijar la variable CPUS del Makefile de xv6
CPUS = "1"

# Ficheros que genera la compilación de xv6 y que borra 'make clean'
COMPILADOS = {"vectors.S", "bootblock", "entryother", "initcode", "initcode.out", "kernel",
              "kernelmemfs", "mkfs", "xv6.img", "fs.img", "xv6memfs.img", ".gdbinit"}
COMPILADOS_USER = {"libc.a"}
EXT_COMPILADOS = (".o", ".d", ".asm", ".sym")

ELF_MAGIC = b"\x7fELF"

AUTORES_FORMATO = "Nombre Apellidos, DNI, profesor"

# Profesores de practicas del curso. La lista de verdad es
# alumnado/profesores.txt del repositorio: si el script la encuentra (subiendo
# desde su directorio, o en $ASO_PROFESORES), la usa y avisa si esta copia no
# coincide; si no (la copia que se reparte), usa esta. El profesor de
# autores.txt es valido si contiene su nombre o alguno de sus apellidos, sin
# importar mayusculas ni tildes
PROFESORES = ["Ángel Luis Perales", "Epifanio Gaona Ramírez", "Germán Vicente Tomás", "Manuel Franco de la Peña"]


def fichero_profesores():
    """Ruta de alumnado/profesores.txt, o None."""
    if os.environ.get("ASO_PROFESORES"):
        return os.environ["ASO_PROFESORES"]
    d = os.path.dirname(os.path.abspath(__file__))
    while True:
        f = os.path.join(d, "alumnado", "profesores.txt")
        if os.path.isfile(f):
            return f
        if os.path.dirname(d) == d:
            return None
        d = os.path.dirname(d)


def carga_profesores():
    """Profesores de profesores.txt ('Nombre: subgrupos', '#' comenta), si se
    encuentra; si no, PROFESORES."""
    global PROFESORES
    f = fichero_profesores()
    if not f:
        return
    try:
        with open(f, encoding="utf-8") as h:
            lista = [l.split(":", 1)[0].strip() for l in h if l.strip() and not l.lstrip().startswith("#")]
    except OSError:
        return
    if lista and sorted(lista) != sorted(PROFESORES):
        print(f"{os.path.basename(sys.argv[0])}: Aviso: la lista PROFESORES de asosysval.py no coincide con "
              f"'{f}': actualízala antes de repartir el script ({lista})", file=sys.stderr)
    if lista:
        PROFESORES = lista


################################################################################


def info(*args):
    print("{}:".format(os.path.basename(sys.argv[0])), *args)


def panic(bin, zfn=None):
    if zfn: info(f"La entrega '{zfn}' NO es válida")
    info(f"usage: {bin} file.zip")
    sys.exit(1)


################################################################################
# Autores
#
# El formato pedido es una linea por alumno: 'Nombre Apellidos, DNI [, profesor]'.
# Se admiten tambien los formatos habituales de las entregas: sin comas
# ('Nombre DNI', 'Nombre - DNI', con tabuladores), con etiquetas en una linea
# ('Nombre: X DNI: Y') o en varias ('Nombre:', 'Apellidos:', 'DNI:'), y con
# encabezados ('Alumno 1:', 'Primer integrante -->', 'Grupo 2.3').

LETRAS_DNI = "TRWAGMYFPDXBNJZSQVHLCKE"

# DNI (8 cifras y letra) o NIE (X, Y o Z, 7 cifras y letra), con puntos,
# espacios o guion opcionales; o 8 cifras sin letra
RE_DNI = re.compile(r"(?<!\w)(?:([XYZ])[ .-]?)?(\d{1,2}[ .]?\d{3}[ .]?\d{3})(?:[ -]?([A-Z]))?(?!\w)",
                    re.IGNORECASE)
RE_SEPARADOR = re.compile(r"\s*[,;\t|]\s*|\s+[-–—]+>?\s+|\s*-+>\s*")
RE_ENCABEZADO = re.compile(r"^(?:(?:primer|segund|tercer)[oa]?\s+|\d+\s*[ºª.]?\s*)?"
                           r"(?:integrante|alumn[oa]|autor[ae]?s?|miembro|estudiante)s?"
                           r"(?:\s*(?:n[ºo.]*\s*)?\d+)?\s*[:.=]*\s*(?:-+>)?\s*", re.IGNORECASE)
RE_GRUPO = re.compile(r"^(?:sub)?grupo\b", re.IGNORECASE)
RE_PROFESOR = re.compile(r"^profesor(?:a|es|as)?(?:\s+de\s+pr[aá]cticas)?\s*[:=]?\s*", re.IGNORECASE)
RE_APELLIDOS = re.compile(r"^apellidos?\s*[:=]?\s*", re.IGNORECASE)
RE_NOMBRE = re.compile(r"^nombre(?:\s+y\s+apellidos|\s+completo)?\s*[:=]?\s*", re.IGNORECASE)
RE_ETIQUETA_DNI = re.compile(r"(?<!\w)(?:dni|nie|nif)(?!\w)\s*[:=.]?\s*", re.IGNORECASE)
LIMPIA = " \t,;:.|-–—>"


def busca_dni(texto):
    """Primer DNI o NIE de 'texto': (inicio, fin, dni normalizado) o None."""
    for m in RE_DNI.finditer(texto):
        nie, cifras, letra = m.group(1), re.sub(r"\D", "", m.group(2)), m.group(3)
        if (nie and len(cifras) == 7) or (not nie and len(cifras) == 8) or (letra and len(cifras) == 7):
            return m.start(), m.end(), ((nie or "") + cifras + (letra or "")).upper()
    return None


def dni_correcto(dni):
    """True si la letra del DNI o NIE es la que corresponde (o no tiene letra)."""
    if not dni[-1].isalpha():
        return True
    cifras = dni[:-1].replace("X", "0").replace("Y", "1").replace("Z", "2")
    return cifras.isdigit() and LETRAS_DNI[int(cifras) % 23] == dni[-1]


def limpia(texto):
    """Quita etiquetas, separadores y espacios sobrantes de un nombre."""
    texto = RE_ETIQUETA_DNI.sub(" ", texto)
    texto = RE_NOMBRE.sub("", RE_APELLIDOS.sub("", texto.strip(LIMPIA)))
    return " ".join(texto.split()).strip(LIMPIA)


def analiza_linea(linea):
    """Devuelve (tipo, nombre, dni, profesor) de una linea de autores.

    tipo: 'vacia', 'encabezado' (separa alumnos), 'ignorar', 'profesor',
    'apellidos' (se anaden al nombre anterior) o 'datos'."""
    linea = linea.strip()
    if not linea.strip(LIMPIA):
        return "vacia", "", "", ""
    if RE_GRUPO.match(linea):
        return "ignorar", "", "", ""
    if RE_PROFESOR.match(linea):
        return "profesor", "", "", limpia(RE_PROFESOR.sub("", linea))
    encabezado = RE_ENCABEZADO.match(linea)
    if encabezado and encabezado.end() > 0:
        linea = linea[encabezado.end():]
        if not linea.strip(LIMPIA):
            return "encabezado", "", "", ""
    apellidos = bool(RE_APELLIDOS.match(linea))
    campos = [c for c in RE_SEPARADOR.split(linea) if c.strip(LIMPIA)]
    nombre, dni, profesor = [], "", []
    for campo in campos:
        d = busca_dni(campo) if not dni else None
        if d:
            dni = d[2]
            nombre.append(campo[:d[0]])
            resto = campo[d[1]:]
            if RE_PROFESOR.match(resto.strip(LIMPIA)):
                profesor.append(RE_PROFESOR.sub("", resto.strip(LIMPIA)))
        elif RE_GRUPO.match(campo.strip(LIMPIA)):
            continue
        elif RE_PROFESOR.match(campo.strip(LIMPIA)):
            profesor.append(RE_PROFESOR.sub("", campo.strip(LIMPIA)))
        elif dni:
            profesor.append(campo)
        else:
            nombre.append(campo)
    nombre = limpia(" ".join(nombre))
    profesor = ", ".join(limpia(p) for p in profesor if limpia(p))
    return ("apellidos" if apellidos else "datos"), nombre, dni, profesor


def lee_autores(texto, cabecera=False):
    """Lista de alumnos [nombre, dni, profesor] y lista de avisos.

    Con 'cabecera', 'texto' es el principio de un .c: solo se miran los
    comentarios y, de ellos, las lineas con DNI o con etiqueta."""
    texto = texto.lstrip("﻿")
    alumnos, avisos = [], []
    actual = None
    profesor_comun = ""

    def cierra():
        nonlocal actual
        if actual and (actual[0] or actual[1]):
            alumnos.append(actual)
        actual = None

    for n, linea in enumerate(texto.splitlines(), 1):
        if cabecera:
            linea = re.sub(r"^\s*(?:/\*+|\*+/?|//+)|\*+/\s*$", "", linea)
            if linea.lstrip().startswith("#"):
                continue
            s = linea.strip()
            if not (busca_dni(s) or not s.strip(LIMPIA)
                    or any(r.match(s) for r in (RE_ENCABEZADO, RE_NOMBRE, RE_APELLIDOS, RE_PROFESOR))):
                continue
        tipo, nombre, dni, profesor = analiza_linea(linea)
        if tipo in ("vacia", "encabezado"):
            cierra()
        elif tipo == "profesor":
            if actual:
                actual[2] = profesor
            elif alumnos:
                alumnos[-1][2] = alumnos[-1][2] or profesor
            else:
                profesor_comun = profesor
        elif tipo == "apellidos" and actual and actual[0] and not actual[1]:
            actual[0] = f"{actual[0]} {nombre}".strip()
            actual[1] = dni
        elif tipo in ("datos", "apellidos"):
            # Un dato que ya tiene el alumno actual empieza otro alumno
            if actual and ((nombre and actual[0]) or (dni and actual[1])):
                cierra()
            if not actual:
                actual = ["", "", ""]
            actual[0] = actual[0] or nombre
            actual[1] = actual[1] or dni
            actual[2] = actual[2] or profesor
    cierra()

    for a in alumnos:
        a[2] = a[2] or profesor_comun
        if not a[0]:
            avisos.append(f"El DNI {a[1]} no tiene nombre")
        if not a[1]:
            avisos.append(f"'{a[0]}' no tiene DNI")
        elif not dni_correcto(a[1]):
            avisos.append(f"La letra del DNI {a[1]} de '{a[0]}' no es correcta")
    if not alumnos and not cabecera:
        avisos.append("No se ha encontrado ningún alumno")
    if avisos and not cabecera:
        avisos.append(f"Formato esperado, una línea por alumno: '{AUTORES_FORMATO}'")
    return alumnos, avisos


def normaliza(texto):
    """Minusculas y sin tildes."""
    texto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in texto if not unicodedata.combining(c))


def profesor_valido(profesor):
    """El profesor de autores.txt es uno de PROFESORES."""
    palabras = set(re.findall(r"[a-zñ]+", normaliza(profesor)))
    return any(palabras & {p for p in re.findall(r"[a-zñ]+", normaliza(n)) if len(p) > 2} for n in PROFESORES)


def valida_autores(texto):
    """Escribe los alumnos leidos de 'autores.txt' y devuelve la lista de
    errores: todo alumno debe tener nombre, DNI con la letra correcta y
    uno de los profesores de practicas."""
    alumnos, avisos = lee_autores(texto)
    for nombre, dni, profesor in alumnos:
        info(f"Autor: {nombre or '?'}, DNI: {dni or '?'}, profesor: {profesor or '?'}")
    errores = [a for a in avisos if not a.startswith("Formato esperado")]
    for nombre, dni, profesor in alumnos:
        if not profesor:
            errores.append(f"'{nombre or dni}' no tiene profesor")
        elif not profesor_valido(profesor):
            errores.append(f"El profesor '{profesor}' de '{nombre or dni}' no es ninguno de los de prácticas "
                           f"({', '.join(PROFESORES)})")
    errores = [f"En '{autors}': {e}" for e in errores]
    if errores:
        errores.append(f"Formato de '{autors}', una línea por alumno: '{AUTORES_FORMATO}'")
    return errores


def autores_tsv(fn):
    """Modo --autores: 'nombre<TAB>dni<TAB>profesor' por alumno en la salida
    estandar y los avisos en la de errores. Con un .c, lee su cabecera."""
    try:
        with open(fn, "rb") as f:
            texto = f.read().decode("utf-8", errors="replace")
    except OSError:
        print(f"No se puede leer '{fn}'", file=sys.stderr)
        return 1
    cabecera = fn.endswith(".c")
    if cabecera:
        texto = "\n".join(texto.splitlines()[:60])
    alumnos, avisos = lee_autores(texto, cabecera)
    for a in alumnos:
        print("\t".join(c.replace("\t", " ") for c in a))
    for aviso in avisos:
        print(aviso, file=sys.stderr)
    return 0


################################################################################
# Directorio xv6


def lee_variables(texto):
    """Asignaciones de un Makefile: lista de (variable, operador, valor), con
    las lineas de continuacion unidas y sin comentarios."""
    texto = re.sub(r"\\\n", " ", texto)
    asignaciones = []
    for linea in texto.splitlines():
        linea = linea.split("#", 1)[0]
        m = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*(:=|\?=|\+=|=)\s*(.*?)\s*$", linea)
        if m:
            asignaciones.append(m.groups())
    return asignaciones


def uprogs(texto):
    """Programas de la variable UPROGS del Makefile de 'user/'."""
    progs = []
    for var, op, valor in lee_variables(texto):
        if var == "UPROGS":
            progs = (progs if op == "+=" else []) + valor.split()
    return progs


def cpus(texto):
    """Valor de la ultima asignacion de CPUS en el Makefile de xv6, o None."""
    valor = None
    for var, op, v in lee_variables(texto):
        if var == "CPUS":
            valor = v
    return valor


def compilado(ruta, cabecera, progs):
    """True si 'ruta' (relativa a xv6/) es un fichero generado al compilar."""
    dirn, base = os.path.split(ruta)
    if cabecera == ELF_MAGIC or base.endswith(EXT_COMPILADOS):
        return True
    if dirn == "":
        return base in COMPILADOS
    if dirn == "user":
        return base in COMPILADOS_USER or base in progs
    return False


def valida_xv6(zf, ficheros):
    """Lista de errores del directorio xv6/ de la entrega."""
    errores = []
    prefijo = xv6dir + "/"
    rel = {f[len(prefijo):]: f for f in ficheros if f.startswith(prefijo)}

    # Makefiles
    for mk in ("Makefile", "user/Makefile"):
        if mk not in rel:
            errores.append(f"Falta el archivo '{prefijo}{mk}'")
    progs = []
    if "user/Makefile" in rel:
        progs = uprogs(zf.read(rel["user/Makefile"]).decode("utf-8", errors="replace"))
    if "Makefile" in rel:
        valor = cpus(zf.read(rel["Makefile"]).decode("utf-8", errors="replace"))
        if valor is None:
            errores.append(f"El archivo '{prefijo}Makefile' no define la variable CPUS")
        elif valor != CPUS:
            errores.append(f"La variable CPUS del archivo '{prefijo}Makefile' debe valer {CPUS} pero vale '{valor}'")

    # Programas de prueba
    for t in TESTS:
        if f"user/{t}.c" not in rel:
            errores.append(f"Falta el programa de prueba '{prefijo}user/{t}.c'")
        if progs and t not in progs:
            errores.append(f"El programa de prueba '{t}' no está en la variable UPROGS de '{prefijo}user/Makefile'")

    # Sin compilar
    generados = []
    for r, f in sorted(rel.items()):
        with zf.open(f) as fd:
            cabecera = fd.read(len(ELF_MAGIC))
        if compilado(r, cabecera, progs):
            generados.append(prefijo + r)
    if generados:
        errores.append(f"El directorio '{xv6dir}' está compilado: ejecuta 'make clean' en él antes de comprimirlo. "
                       f"Sobran {len(generados)} archivos generados, por ejemplo: "
                       + ", ".join(f"'{g}'" for g in generados[:5]))
    return errores


################################################################################


def main(args):

    """ Main driver. """

    if len(args) == 3 and args[1] == "--autores":
        return autores_tsv(args[2])

    info(f"Version: {version}")
    carga_profesores()

    if len(args) != 2:
        panic(args[0])

    zfn = args[1]

    if not zfn.endswith(".zip"):
        info(f"El archivo '{zfn}' debe tener extensión .zip")
        panic(args[0], zfn)

    if not os.access(zfn, os.R_OK):
        info(f"El archivo '{zfn}' no existe o no tiene permiso de lectura")
        panic(args[0], zfn)

    try:
        zf = zipfile.ZipFile(zfn)
    except zipfile.BadZipFile:
        info(f"El archivo '{zfn}' no es un archivo ZIP válido")
        panic(args[0], zfn)

    ficheros = [f for f in zf.namelist() if not f.endswith("/")]
    raices = {f.split("/", 1)[0] for f in zf.namelist()}

    if autors not in ficheros or not any(f.startswith(xv6dir + "/") for f in ficheros) \
       or raices != {autors, xv6dir}:
        info(f"El archivo '{zfn}' debe contener únicamente el archivo '{autors}' y el directorio "
             f"'{xv6dir}/', ambos en la raíz, pero contiene {sorted(raices)}")
        panic(args[0], zfn)

    errores = valida_autores(zf.read(autors).decode("utf-8", errors="replace"))
    errores += valida_xv6(zf, ficheros)
    if errores:
        for e in errores:
            info(f"Error: {e}")
        panic(args[0], zfn)

    info(f"La entrega '{zfn}' es válida")

    return 0


################################################################################


if __name__ == "__main__":
    sys.exit(main(sys.argv))
