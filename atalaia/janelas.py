"""Janelas, rato e area de transferencia no Windows."""
import ctypes
import msvcrt
import subprocess
import threading
import time
from ctypes import wintypes

from PIL import ImageGrab

CAPTUREAGE = "CaptureAge"
JOGO = "Age of Empires II: Definitive Edition"
OBS = "OBS *"  # o titulo do OBS inclui a versao e o perfil

u = ctypes.windll.user32
u.FindWindowW.restype = wintypes.HWND
u.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
u.GetForegroundWindow.restype = wintypes.HWND
for _f in (u.SetForegroundWindow, u.IsIconic, u.IsZoomed, u.BringWindowToTop):
    _f.argtypes = [wintypes.HWND]
u.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
u.SwitchToThisWindow.argtypes = [wintypes.HWND, wintypes.BOOL]
u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.c_void_p]
u.GetAsyncKeyState.restype = ctypes.c_short
u.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
u.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
ctypes.windll.shcore.SetProcessDpiAwareness(2)


class _Entrada(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def segundos_sem_uso():
    """Ha quantos segundos ninguem mexe no rato ou no teclado."""
    e = _Entrada(ctypes.sizeof(_Entrada), 0)
    u.GetLastInputInfo(ctypes.byref(e))
    return ((ctypes.windll.kernel32.GetTickCount() - e.dwTime) & 0xFFFFFFFF) / 1000


def manter_acordado():
    """Impede o PC e o ecra de adormecerem enquanto o programa corre."""
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x1 | 0x2)


def unico():
    """False se este programa ja estiver a correr noutra janela: os dois disputavam o rato.

    O Windows larga o nome sozinho quando o programa acaba, mesmo que seja fechado a forca.
    """
    global _nome
    nucleo = ctypes.WinDLL("kernel32", use_last_error=True)
    nucleo.CreateMutexW.restype = wintypes.HANDLE
    nucleo.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    _nome = nucleo.CreateMutexW(None, False, "Atalaia")
    return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS


k = ctypes.windll.kernel32
k.GlobalAlloc.restype = k.GlobalLock.restype = u.GetClipboardData.restype = ctypes.c_void_p
k.OpenProcess.restype = wintypes.HANDLE
k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
k.CloseHandle.argtypes = [wintypes.HANDLE]
k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
k.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
k.GlobalLock.argtypes = k.GlobalUnlock.argtypes = [ctypes.c_void_p]
u.OpenClipboard.argtypes = [wintypes.HWND]
u.GetClipboardData.argtypes = [wintypes.UINT]
u.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]


def _abrir_area():
    for _ in range(20):  # outro programa pode estar a usa-la
        if u.OpenClipboard(None):
            return
        time.sleep(0.05)
    raise RuntimeError("area de transferencia ocupada")


def copiar(texto):
    dados = texto.encode("utf-16-le") + b"\0\0"
    _abrir_area()
    try:
        u.EmptyClipboard()
        h = k.GlobalAlloc(2, len(dados))
        ctypes.memmove(k.GlobalLock(h), dados, len(dados))
        k.GlobalUnlock(h)
        u.SetClipboardData(13, h)  # texto Unicode
    finally:
        u.CloseClipboard()


def colado():
    _abrir_area()
    try:
        h = u.GetClipboardData(13)
        if not h:
            return ""
        texto = ctypes.wstring_at(k.GlobalLock(h))
        k.GlobalUnlock(h)
        return texto
    finally:
        u.CloseClipboard()


def ctrl(tecla):
    for codigo, solta in ((0x11, 0), (ord(tecla), 0), (ord(tecla), 2), (0x11, 2)):
        u.keybd_event(codigo, 0, solta, 0)
        time.sleep(0.03)


_Visita = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
u.EnumWindows.argtypes = [_Visita, wintypes.LPARAM]
u.GetWindowTextW.argtypes = u.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
u.IsWindowVisible.argtypes = [wintypes.HWND]


def _janela_do_obs():
    achadas = []

    def visita(h, _):
        titulo, classe = ctypes.create_unicode_buffer(300), ctypes.create_unicode_buffer(100)
        u.GetWindowTextW(h, titulo, 300)
        u.GetClassNameW(h, classe, 100)
        if (u.IsWindowVisible(h) and classe.value.startswith("Qt")
                and titulo.value.startswith("OBS ") and " - " in titulo.value):
            achadas.append(h)
        return True

    u.EnumWindows(_Visita(visita), 0)
    return achadas[0] if achadas else None


def procurar(titulo):
    return _janela_do_obs() if titulo == OBS else u.FindWindowW(None, titulo)


def jogo_a_correr():
    """O jogo esta aberto, ou ja a arrancar mesmo que a janela ainda nao se veja."""
    if procurar(JOGO):
        return True
    r = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
    return b"aoe2de" in r.stdout.lower()


def fechar_jogo():
    """Fecha o Age of Empires: primeiro a bem, depois a forca. True se ja nao esta a correr."""
    for forca in ([], ["/f"]):
        subprocess.run(["taskkill", "/im", "AoE2DE_s.exe", *forca], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        limite = time.monotonic() + 10
        while time.monotonic() < limite:
            if not jogo_a_correr():
                return True
            time.sleep(1)
    return False


def a_frente(titulo):
    h = procurar(titulo)
    return bool(h) and h == u.GetForegroundWindow()


def programa_da_frente():
    """Nome do programa que tem a janela da frente (sem o titulo, que pode ter dados pessoais). So serve para o registo."""
    try:
        pid = wintypes.DWORD()
        u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(pid))
        h = k.OpenProcess(0x1000, False, pid.value)
        if not h:
            return "?"
        try:
            nome, letras = ctypes.create_unicode_buffer(500), wintypes.DWORD(500)
            k.QueryFullProcessImageNameW(h, 0, nome, ctypes.byref(letras))
            return nome.value.rsplit("\\", 1)[-1] or "?"
        finally:
            k.CloseHandle(h)
    except Exception:
        return "?"


def trazer(titulo):
    h = procurar(titulo)
    if not h:
        return False
    if a_frente(titulo):
        return True
    if u.IsIconic(h):
        u.ShowWindow(h, 9)
    # O Windows costuma recusar que um programa em segundo plano mude a janela da frente.
    # Aceita depois de uma tecla (Alt) ou vindo de quem partilha a entrada com a janela actual.
    eu = ctypes.windll.kernel32.GetCurrentThreadId()
    for tentativa in range(3):
        outro = u.GetWindowThreadProcessId(u.GetForegroundWindow(), None)
        ligado = outro and outro != eu and u.AttachThreadInput(eu, outro, True)
        try:
            u.keybd_event(0x12, 0, 0, 0)
            u.BringWindowToTop(h)
            u.SetForegroundWindow(h)
            u.keybd_event(0x12, 0, 2, 0)
            if tentativa:
                u.SwitchToThisWindow(h, True)
        finally:
            if ligado:
                u.AttachThreadInput(eu, outro, False)
        time.sleep(0.5)
        if a_frente(titulo):
            return True
    return False


_pausa = threading.Event()


def em_pausa():
    return _pausa.is_set()


def retomar():
    _pausa.clear()


def vigiar_teclas(ao_terminar=None, ao_acabar=None):
    """Em qualquer janela: Ctrl+Alt+P pausa e retoma; Ctrl+Alt+T chama `ao_terminar` e Ctrl+Alt+F `ao_acabar`."""
    def ciclo():
        antes = antes_t = antes_f = False
        while True:
            juntas = all(u.GetAsyncKeyState(c) < 0 for c in (0x11, 0x12))
            agora, agora_t, agora_f = (juntas and u.GetAsyncKeyState(c) < 0 for c in (0x50, 0x54, 0x46))
            if agora and not antes:
                _pausa.clear() if _pausa.is_set() else _pausa.set()
            if agora_t and not antes_t and ao_terminar:
                ao_terminar()
            if agora_f and not antes_f and ao_acabar:
                ao_acabar()
            antes, antes_t, antes_f = agora, agora_t, agora_f
            time.sleep(0.05)

    threading.Thread(target=ciclo, daemon=True).start()


def maximizar(titulo):
    h = procurar(titulo)
    if h and not u.IsZoomed(h):
        u.ShowWindow(h, 3)
        time.sleep(1.5)  # o OBS redesenha os paineis


def _area(titulo):
    h = procurar(titulo)
    r, p = wintypes.RECT(), wintypes.POINT(0, 0)
    u.GetClientRect(h, ctypes.byref(r))
    u.ClientToScreen(h, ctypes.byref(p))
    return p.x, p.y, r.right, r.bottom


def ecra():
    """Largura e altura do ecra principal, em pixeis."""
    return u.GetSystemMetrics(0), u.GetSystemMetrics(1)


def tamanho(titulo):
    return _area(titulo)[2:]


def clicar(titulo, fx, fy):
    """Clica em (fx, fy), fraccoes 0..1 da janela, so se ela estiver a frente."""
    if not a_frente(titulo):
        return False
    x, y, w, h = _area(titulo)
    u.SetCursorPos(int(x + fx * w), int(y + fy * h))
    time.sleep(0.05)
    u.mouse_event(2, 0, 0, 0, 0)
    time.sleep(0.05)
    u.mouse_event(4, 0, 0, 0, 0)
    return True


_rato = threading.Lock()  # enquanto o programa mexe no rato, `vigiar_utilizador` nao olha
_onde, _mexeu = (0, 0), 0.0
_BOTOES_E_SETAS = (0x01, 0x02, 0x04, 0x25, 0x26, 0x27, 0x28)


def _cursor():
    p = wintypes.POINT()
    u.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


def vigiar_utilizador():
    """Aponta quando a pessoa mexe no rato, clica ou usa as setas. Os cliques deste programa nao contam."""
    def ciclo():
        global _onde, _mexeu
        _onde = _cursor()
        while True:
            with _rato:
                x, y = _cursor()
                if abs(x - _onde[0]) + abs(y - _onde[1]) > 4 or any(u.GetAsyncKeyState(c) < 0 for c in _BOTOES_E_SETAS):
                    _onde, _mexeu = (x, y), time.monotonic()
            time.sleep(0.03)

    threading.Thread(target=ciclo, daemon=True).start()


def segundos_sem_mexer():
    """Ha quantos segundos a pessoa nao mexe no rato nem nas setas (precisa de `vigiar_utilizador`)."""
    return time.monotonic() - _mexeu


def clicar_e_voltar(titulo, fx, fy):
    """Como `clicar`, mas devolve o rato ao sitio onde a pessoa o tinha."""
    global _onde
    with _rato:
        if not a_frente(titulo):
            return False
        antes = _cursor()
        x, y, w, h = _area(titulo)
        alvo = int(x + fx * w), int(y + fy * h)
        u.SetCursorPos(*alvo)
        time.sleep(0.05)
        if abs(_cursor()[0] - alvo[0]) + abs(_cursor()[1] - alvo[1]) > 4:
            return False  # a pessoa pegou no rato neste instante: o clique ja nao caia no minimapa
        u.mouse_event(2, 0, 0, 0, 0)
        time.sleep(0.05)
        u.mouse_event(4, 0, 0, 0, 0)
        time.sleep(0.05)
        u.SetCursorPos(*antes)
        _onde = antes
        return True


def esperar_enter(segundos):
    """True quando se carrega em Enter na janela preta; False se ninguem o fizer nesse tempo."""
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        while msvcrt.kbhit():
            if msvcrt.getwch() == "\r":
                return True
        time.sleep(.1)
    return False


def tecla(codigo):
    """Carrega numa tecla (codigo virtual); o jogo tambem precisa do codigo fisico."""
    fisico = u.MapVirtualKeyW(codigo, 0)
    u.keybd_event(codigo, fisico, 0, 0)
    time.sleep(0.05)
    u.keybd_event(codigo, fisico, 2, 0)


def atalho(titulo, *codigos):
    """Carrega em varias teclas ao mesmo tempo (a ultima e a que conta), so se a janela estiver a frente."""
    if not a_frente(titulo):
        return False
    for codigo in codigos:
        u.keybd_event(codigo, u.MapVirtualKeyW(codigo, 0), 0, 0)
        time.sleep(0.05)
    for codigo in reversed(codigos):
        u.keybd_event(codigo, u.MapVirtualKeyW(codigo, 0), 2, 0)
        time.sleep(0.03)
    return True


def rodar(titulo, fx, fy, voltas):
    """Roda a roda do rato em (fx, fy), so se a janela estiver a frente. Negativo e para baixo, que afasta o mapa."""
    if not a_frente(titulo):
        return False
    x, y, w, h = _area(titulo)
    u.SetCursorPos(int(x + fx * w), int(y + fy * h))
    time.sleep(0.05)
    for _ in range(abs(voltas)):
        u.mouse_event(0x0800, 0, 0, 120 if voltas > 0 else -120, 0)
        time.sleep(0.1)
    return True


def fotografar(titulo):
    """Imagem do que se ve na janela, que tem de estar a frente."""
    x, y, w, h = _area(titulo)
    return ImageGrab.grab((x, y, x + w, y + h), all_screens=True)


def posicao_do_rato(titulo):
    p = wintypes.POINT()
    u.GetCursorPos(ctypes.byref(p))
    x, y, w, h = _area(titulo)
    return round((p.x - x) / w, 4), round((p.y - y) / h, 4)
