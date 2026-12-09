"""Renueva la contraseña de aplicación de Gmail que usa el backend para enviar correos.

Uso, desde la raíz del proyecto:

    backend\\venv\\Scripts\\python.exe scripts\\update_email_password.py

Qué hace:
  1. Lee backend/.env y muestra la cuenta (EMAIL_HOST_USER). Si el correo SMTP no
     está configurado (EMAIL_HOST o EMAIL_HOST_USER vacíos), propone los valores de
     Gmail y pide la cuenta.
  2. Pide la contraseña de aplicación con getpass (no se ve ni queda en el historial),
     le quita los espacios y comprueba que tenga 16 letras.
  3. Prueba el inicio de sesión SMTP real ANTES de guardar nada.
  4. Copia backend/.env a backend/.env.bak-FECHA y cambia solo las líneas EMAIL_*
     necesarias; el resto del archivo queda igual.
  5. Opcionalmente envía un correo de prueba.
  6. Reinicia el backend si se lanzó con scripts\\iniciar_demo.ps1; si no, indica el
     comando a ejecutar.

La contraseña nunca se imprime, no se registra y no se pasa por la línea de comandos.
Solo usa la biblioteca estándar de Python.
"""

import base64
import getpass
import json
import os
import re
import shutil
import smtplib
import socket
import ssl
import subprocess
import sys
import time
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BACKEND = RAIZ / "backend"
ENV = BACKEND / ".env"
PUERTO_BACKEND = 8000
GMAIL_HOST = "smtp.gmail.com"
URL_APP_PASSWORDS = "https://myaccount.google.com/apppasswords"
VERDADERO = ("1", "true", "si", "sí", "yes")


# --------------------------------------------------------------------------- utilidades

def preguntar_si(texto, defecto=False):
    sufijo = " [S/n]: " if defecto else " [s/N]: "
    while True:
        r = input(texto + sufijo).strip().lower()
        if not r:
            return defecto
        if r in ("s", "si", "sí", "y", "yes"):
            return True
        if r in ("n", "no"):
            return False


def titulo(texto):
    print()
    print("=" * 70)
    print(texto)
    print("=" * 70)


# --------------------------------------------------------------------------- .env

class ArchivoEnv:
    """Lee y modifica un .env conservando comentarios, orden y saltos de línea."""

    def __init__(self, ruta):
        self.ruta = ruta
        datos = ruta.read_bytes()
        self.bom = datos.startswith(b"\xef\xbb\xbf")
        texto = datos.decode("utf-8-sig")
        self.salto = "\r\n" if "\r\n" in texto else "\n"
        self.lineas = texto.splitlines(keepends=True)

    @staticmethod
    def _patron(clave):
        return re.compile(r"^\s*" + re.escape(clave) + r"\s*=")

    def obtener(self, clave):
        # Igual que settings.cargar_env: gana la primera aparición y una variable
        # de entorno real tiene prioridad sobre el archivo.
        if clave in os.environ:
            return os.environ[clave].strip()
        patron = self._patron(clave)
        for linea in self.lineas:
            if patron.match(linea):
                return linea.split("=", 1)[1].strip()
        return ""

    def fijar(self, clave, valor):
        """Reemplaza la(s) línea(s) CLAVE=... o la añade al final."""
        patron = self._patron(clave)
        encontradas = 0
        for i, linea in enumerate(self.lineas):
            if patron.match(linea):
                fin = linea[len(linea.rstrip("\r\n")):]
                self.lineas[i] = f"{clave}={valor}{fin}"
                encontradas += 1
        if not encontradas:
            if self.lineas and not self.lineas[-1].endswith(("\n", "\r")):
                self.lineas[-1] += self.salto
            self.lineas.append(f"{clave}={valor}{self.salto}")
        return encontradas

    def guardar(self):
        texto = "".join(self.lineas)
        datos = texto.encode("utf-8")
        if self.bom:
            datos = b"\xef\xbb\xbf" + datos
        temporal = self.ruta.with_name(self.ruta.name + ".tmp")
        temporal.write_bytes(datos)
        os.replace(temporal, self.ruta)


# --------------------------------------------------------------------------- SMTP

def conectar(host, puerto, usar_ssl):
    contexto = ssl.create_default_context()
    if usar_ssl:
        return smtplib.SMTP_SSL(host, puerto, timeout=20, context=contexto)
    servidor = smtplib.SMTP(host, puerto, timeout=20)
    servidor.ehlo()
    servidor.starttls(context=contexto)
    servidor.ehlo()
    return servidor


def probar_login(host, puerto, usar_ssl, usuario, clave):
    """Devuelve (True, None) o (False, tipo_de_error). Nunca incluye la clave."""
    try:
        servidor = conectar(host, puerto, usar_ssl)
        try:
            servidor.login(usuario, clave)
        finally:
            try:
                servidor.quit()
            except smtplib.SMTPException:
                pass
        return True, None
    except smtplib.SMTPAuthenticationError as e:
        print(f"\n[X] Gmail rechazó el inicio de sesión (código {e.smtp_code}).")
        print("    Causas probables:")
        print(f"     - La contraseña se generó con OTRA cuenta distinta de {usuario}.")
        print("     - La verificación en dos pasos no está activada en esa cuenta")
        print("       (sin ella Google no permite contraseñas de aplicación).")
        print("     - La contraseña se revocó o se copió mal (genere una nueva).")
        print("     - Si es una cuenta de Google Workspace, el administrador puede")
        print("       tener deshabilitadas las contraseñas de aplicación.")
        return False, "auth"
    except (socket.timeout, TimeoutError):
        print(f"\n[X] Tiempo de espera agotado al conectar con {host}:{puerto}.")
        print("    Compruebe la conexión a internet o si un firewall bloquea el puerto.")
        return False, "red"
    except (OSError, smtplib.SMTPException) as e:
        print(f"\n[X] No se pudo completar la prueba SMTP: {type(e).__name__}.")
        return False, "red"


def enviar_prueba(host, puerto, usar_ssl, usuario, clave, remitente, destino):
    msg = EmailMessage()
    msg["Subject"] = "Prueba de correo - Plataforma de riesgo de despliegue"
    msg["From"] = remitente
    msg["To"] = destino
    msg.set_content(
        "Este es un correo de prueba enviado por scripts/update_email_password.py.\n"
        f"Fecha: {datetime.now():%Y-%m-%d %H:%M:%S}\n"
        f"Cuenta SMTP: {usuario}\n")
    servidor = conectar(host, puerto, usar_ssl)
    try:
        servidor.login(usuario, clave)
        servidor.send_message(msg)
    finally:
        try:
            servidor.quit()
        except smtplib.SMTPException:
            pass


# --------------------------------------------------------------------------- reinicio

def procesos_windows():
    """Lista procesos (PID, padre, nombre, línea de comandos) vía PowerShell/CIM."""
    comando = ("Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match "
               "'manage\\.py\\s+runserver' } | Select-Object ProcessId,ParentProcessId,"
               "Name,CommandLine | ConvertTo-Json -Compress")
    salida = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", comando],
        capture_output=True, text=True, timeout=60).stdout.strip()
    if not salida:
        return []
    datos = json.loads(salida)
    return datos if isinstance(datos, list) else [datos]


def puerto_abierto(puerto):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", puerto)) == 0


def comando_manual():
    return (f'cd "{BACKEND}"; .\\venv\\Scripts\\python.exe manage.py runserver '
            f"127.0.0.1:{PUERTO_BACKEND} --noreload")


def reiniciar_backend():
    """Devuelve un texto con el estado del reinicio para el resumen."""
    if os.name != "nt":
        print("No se detectó un método de reinicio para este sistema.")
        print("Reinicie el proceso de Django manualmente para que lea el nuevo .env.")
        return "no reiniciado (sistema no Windows): reinicie Django manualmente"

    try:
        procesos = procesos_windows()
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        print(f"No se pudieron listar los procesos ({type(e).__name__}).")
        procesos = []

    # Ventanas abiertas por scripts\iniciar_demo.ps1: powershell -NoExit -Command ...
    backend_txt = str(BACKEND).lower()
    ventanas = [p for p in procesos
                if (p.get("Name") or "").lower() == "powershell.exe"
                and "-noexit" in (p.get("CommandLine") or "").lower()
                and backend_txt in (p.get("CommandLine") or "").lower()]
    propios = ventanas or [p for p in procesos
                           if backend_txt in (p.get("CommandLine") or "").lower()]
    if not propios and not puerto_abierto(PUERTO_BACKEND):
        print("El backend no está en ejecución: no hace falta reiniciarlo.")
        print("Cuando lo arranque leerá la nueva contraseña:")
        print("  powershell -ExecutionPolicy Bypass -File scripts\\iniciar_demo.ps1")
        return "no estaba en ejecución (se aplicará al arrancarlo)"

    if not ventanas:
        print("El backend (runserver) se está ejecutando en una terminal que este script")
        print("no puede reiniciar de forma segura. En esa terminal pulse Ctrl+C y ejecute:")
        print(f"  {comando_manual()}")
        print("o bien, desde la raíz del proyecto:")
        print("  powershell -ExecutionPolicy Bypass -File scripts\\iniciar_demo.ps1")
        return "pendiente: reinicio manual (ver comando arriba)"

    if len(ventanas) > 1:
        print(f"Hay {len(ventanas)} ventanas de backend abiertas; se reiniciarán todas.")
    print("Backend detectado: runserver en la ventana 'Backend (Django)' abierta por")
    print("scripts\\iniciar_demo.ps1. El script la cerrará y abrirá otra con el mismo")
    print("comando (incluidas las variables de -RedLocal, si las tenía).")
    if not preguntar_si("¿Reiniciar el backend ahora?", defecto=True):
        print("Reinícielo más tarde cerrando la ventana 'Backend (Django)' y ejecutando:")
        print(f"  {comando_manual()}")
        return "pendiente: reinicio omitido por el usuario"

    comandos = []
    for v in ventanas:
        m = re.search(r"-Command\s+(.*)$", v["CommandLine"], re.IGNORECASE | re.DOTALL)
        if m:
            comandos.append(m.group(1).strip())
        # /T cierra también los python.exe hijos (el lanzador del venv y su hijo).
        subprocess.run(["taskkill", "/PID", str(v["ProcessId"]), "/T", "/F"],
                       capture_output=True)

    for _ in range(20):
        if not puerto_abierto(PUERTO_BACKEND):
            break
        time.sleep(0.5)
    else:
        print(f"[!] El puerto {PUERTO_BACKEND} sigue ocupado. Cierre el proceso y ejecute:")
        print(f"  {comando_manual()}")
        return f"fallido: el puerto {PUERTO_BACKEND} siguió ocupado"

    if not comandos:
        comandos = [f"$Host.UI.RawUI.WindowTitle = 'Backend (Django)'; "
                    f"& '{BACKEND / 'venv' / 'Scripts' / 'python.exe'}' manage.py runserver "
                    f"127.0.0.1:{PUERTO_BACKEND} --noreload"]
    for cmd in comandos:
        codificado = base64.b64encode(cmd.encode("utf-16-le")).decode("ascii")
        subprocess.Popen(["powershell", "-NoExit", "-EncodedCommand", codificado],
                         cwd=str(BACKEND), creationflags=subprocess.CREATE_NEW_CONSOLE)

    print("Esperando a que el backend vuelva a responder...", end="", flush=True)
    for _ in range(60):
        if puerto_abierto(PUERTO_BACKEND):
            print(" listo.")
            return f"reiniciado (escuchando en 127.0.0.1:{PUERTO_BACKEND})"
        print(".", end="", flush=True)
        time.sleep(1)
    print()
    print("[!] El backend no respondió en 60 s. Revise la ventana 'Backend (Django)'.")
    return "relanzado, pero no respondió en 60 s (revise la ventana del backend)"


# --------------------------------------------------------------------------- flujo

def pedir_clave():
    while True:
        bruta = getpass.getpass("Contraseña de aplicación (no se mostrará): ")
        clave = re.sub(r"\s+", "", bruta)
        if re.fullmatch(r"[A-Za-z]{16}", clave):
            return clave
        n = len(clave)
        print(f"[!] La contraseña debe tener exactamente 16 letras (sin contar espacios);"
              f" se recibieron {n} caracteres"
              + ("" if clave.isalpha() or not clave else ", y no todos son letras") + ".")
        print("    Cópiela otra vez desde la ventana de Google.")


def main():
    if not ENV.exists():
        print(f"No existe {ENV}. Copie backend\\.env.example como backend\\.env.")
        return 1

    env = ArchivoEnv(ENV)
    sobrescritas = [k for k in ("EMAIL_HOST", "EMAIL_PORT", "EMAIL_HOST_USER",
                                "EMAIL_HOST_PASSWORD", "EMAIL_USE_TLS") if k in os.environ]
    if sobrescritas:
        print("[!] Estas variables están definidas en el entorno del sistema y tienen")
        print("    prioridad sobre backend/.env: " + ", ".join(sobrescritas))

    titulo("Renovar la contraseña de correo (Gmail)")
    cambios = {}

    host = env.obtener("EMAIL_HOST")
    if not host:
        print("EMAIL_HOST está vacío: ahora el backend NO envía correos por SMTP, solo")
        print("los escribe en su consola (backend de consola de Django).")
        if not preguntar_si(f"¿Configurar Gmail ({GMAIL_HOST}, puerto 587, STARTTLS)?", True):
            print("Sin EMAIL_HOST la contraseña no se usaría. No se cambió nada.")
            return 1
        host = GMAIL_HOST
        cambios["EMAIL_HOST"] = host
    puerto_txt = env.obtener("EMAIL_PORT")
    puerto = int(puerto_txt) if puerto_txt.isdigit() else 587
    if "EMAIL_HOST" in cambios and not puerto_txt:
        cambios["EMAIL_PORT"] = "587"

    usar_ssl = env.obtener("EMAIL_USE_SSL").lower() in VERDADERO or puerto == 465
    if usar_ssl:
        print("[!] La configuración indica SSL (puerto 465), pero backend/config/settings.py")
        print("    solo lee EMAIL_USE_TLS. Se probará con SSL; para Django conviene 587 + TLS.")
    elif "EMAIL_HOST" in cambios and not env.obtener("EMAIL_USE_TLS"):
        cambios["EMAIL_USE_TLS"] = "1"
    if host != GMAIL_HOST:
        print(f"[!] EMAIL_HOST es {host}, no {GMAIL_HOST}. Se probará contra {host}.")

    usuario = env.obtener("EMAIL_HOST_USER")
    if not usuario:
        sugerido = env.obtener("DEFAULT_FROM_EMAIL")
        while True:
            texto = f"Cuenta de Gmail que enviará los correos [{sugerido}]: " if sugerido \
                else "Cuenta de Gmail que enviará los correos: "
            usuario = input(texto).strip() or sugerido
            if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", usuario or ""):
                break
            print("[!] Escriba una dirección de correo válida.")
        cambios["EMAIL_HOST_USER"] = usuario

    print()
    print(f"Cuenta (EMAIL_HOST_USER): {usuario}")
    print(f"Servidor: {host}:{puerto} ({'SSL' if usar_ssl else 'STARTTLS'})")
    print()
    print(">> Genere la contraseña con ESA cuenta y con la verificación en dos pasos")
    print(f">> activada, en {URL_APP_PASSWORDS}")
    print()

    while True:
        clave = pedir_clave()
        print(f"Probando el inicio de sesión en {host}:{puerto}...")
        ok, error = probar_login(host, puerto, usar_ssl, usuario, clave)
        if ok:
            print("[OK] Inicio de sesión SMTP correcto.")
            break
        print("    backend/.env no se ha modificado.")
        if not preguntar_si("¿Reintentar con otra contraseña?", defecto=True):
            print("Cancelado. No se cambió nada.")
            return 1

    # Copia de seguridad y escritura.
    copia = BACKEND / f".env.bak-{datetime.now():%Y%m%d-%H%M%S}"
    shutil.copy2(ENV, copia)
    cambios["EMAIL_HOST_PASSWORD"] = clave
    for clave_env, valor in cambios.items():
        if env.fijar(clave_env, valor) > 1:
            print(f"[!] {clave_env} aparecía varias veces en .env; se actualizaron todas.")
    env.guardar()
    otros = [k for k in cambios if k != "EMAIL_HOST_PASSWORD"]
    print(f"[OK] backend/.env actualizado (copia en {copia.relative_to(RAIZ)}).")
    if otros:
        print("     También se completaron: " + ", ".join(otros))

    # Correo de prueba opcional.
    prueba = "no enviado"
    if preguntar_si("¿Enviar un correo de prueba?", defecto=False):
        destino = input("Dirección de destino: ").strip()
        remitente = env.obtener("DEFAULT_FROM_EMAIL") or usuario
        try:
            enviar_prueba(host, puerto, usar_ssl, usuario, clave, remitente, destino)
            print(f"[OK] Correo de prueba enviado a {destino}.")
            prueba = f"enviado a {destino}"
        except (OSError, smtplib.SMTPException) as e:
            print(f"[X] No se pudo enviar el correo de prueba: {type(e).__name__}.")
            prueba = f"falló ({type(e).__name__})"
    del clave

    titulo("Reinicio del backend")
    estado_reinicio = reiniciar_backend()

    titulo("Resumen")
    print(f"  Usuario SMTP ........ {usuario}")
    print(f"  Prueba SMTP ......... correcta ({host}:{puerto})")
    print(f"  .env actualizado .... sí ({', '.join(cambios)})")
    print(f"  Copia de seguridad .. {copia}")
    print(f"  Correo de prueba .... {prueba}")
    print(f"  Reinicio backend .... {estado_reinicio}")
    print()
    print("Puede borrar las copias backend/.env.bak-* cuando ya no las necesite:")
    print("contienen la contraseña anterior.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nCancelado.")
        sys.exit(130)
