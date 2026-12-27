"""Ensaios seguidos sem ninguem ao PC. So corre a lista fixa em ORDENS; nunca inicia a live.

Le noite/ordem.txt (um numero e uma palavra, por exemplo "3 ensaio"), corre essa ordem uma vez
e escreve o que aconteceu em noite/estado.txt. "parar" interrompe o que estiver a correr.
"sair" acaba. Fecha sozinho ao fim de 14 horas.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
PASTA = AQUI / "noite"
ORDENS = {
    "ensaio": ["atalaia/autostream.py", "ensaio"],
    "listar": ["atalaia/autostream.py", "listar"],
    "testes": ["testes/teste_fluxo.py"],
}


def estado(texto):
    linha = time.strftime("%Y-%m-%d %H:%M:%S  ") + texto
    print(linha, flush=True)
    with open(PASTA / "estado.txt", "a", encoding="utf-8") as f:
        f.write(linha + "\n")


def ler():
    try:
        numero, palavra = (PASTA / "ordem.txt").read_text(encoding="utf-8").split()
        return int(numero), palavra
    except (OSError, ValueError):
        return 0, ""


def parar(processo):
    """Fecha o programa e o Chrome que ele abriu."""
    if processo and processo.poll() is None:
        # Primeiro a bem, para o programa repor o som do OBS e fechar o Chrome.
        (AQUI / "parar.txt").write_text("")
        try:
            return processo.wait(45)
        except subprocess.TimeoutExpired:
            pass
        subprocess.run(["taskkill", "/pid", str(processo.pid), "/t", "/f"], capture_output=True)
        processo.wait()


def main():
    PASTA.mkdir(exist_ok=True)
    feita, processo, palavra, saida = ler()[0], None, "", None
    acaba = time.time() + 14 * 3600
    estado("Pronto. Pode deixar esta janela aberta; feche-a para acabar.")
    try:
        while time.time() < acaba:
            if processo and processo.poll() is not None:
                estado(f"{palavra}: acabou com codigo {processo.returncode}")
                processo = None
                saida.close()
            numero, nova = ler()
            if numero > feita:
                feita = numero
                if processo:
                    parar(processo)
                    estado(f"{palavra}: interrompido")
                    processo = None
                    saida.close()
                if nova == "sair":
                    break
                if nova in ORDENS:
                    palavra = nova
                    saida = open(PASTA / f"{numero:03}_{palavra}.txt", "w", encoding="utf-8")
                    processo = subprocess.Popen([sys.executable, *ORDENS[palavra]], cwd=AQUI, stdin=subprocess.DEVNULL,
                                                stdout=saida, stderr=subprocess.STDOUT,
                                                env={**os.environ, "PYTHONIOENCODING": "utf-8"})
                    estado(f"{numero} {palavra}: a correr")
                elif nova != "parar":
                    estado(f"{numero} {nova}: ordem desconhecida")
            time.sleep(2)
    finally:
        parar(processo)
        estado("Fechado.")


if __name__ == "__main__":
    main()
