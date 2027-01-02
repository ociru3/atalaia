"""Ligacoes externas: pagina do aoe2recs.com e OBS (ambas locais e gratuitas)."""
import base64
import io
import json
import os
import time
from pathlib import Path

import obsws_python as obsws
from PIL import Image
from playwright.sync_api import Error as ErroBrowser
from playwright.sync_api import sync_playwright

from cao import EVENTO
from confronto import EVENTO as H2H

AQUI = Path(__file__).parent
SILENCIADOS = AQUI.parent / "silenciados.json"
URL = "https://aoe2recs.com/"
# O site abre o jogo por um iframe escondido; aqui guardamos so o endereco.
INTERCEPTAR = """
window.__paises = %s; window.__alvo = null;
const original = Node.prototype.appendChild;
Node.prototype.appendChild = function (n) {
  if (n && n.tagName === 'IFRAME' && String(n.src).startsWith('aoe2de://')) { window.__alvo = n.src; return n; }
  return original.call(this, n);
};
"""


def pasta_do_perfil():
    """Perfil do Chrome so deste programa, fora da pasta do codigo porque guarda a sessao iniciada."""
    pasta = Path(os.environ["LOCALAPPDATA"]) / "aoe-autostream" / "perfil_chrome"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


class Recs:
    def __init__(self, paises):
        self.pw, self.paises = sync_playwright().start(), paises
        self.adiantada = None  # quando `adiantar` recarregou a pagina
        self.js = (AQUI / "ler_jogos.js").read_text(encoding="utf-8")
        self._abrir()

    def _abrir(self):
        self.ctx = self.pw.chromium.launch_persistent_context(
            str(pasta_do_perfil()), channel="chrome", headless=False, viewport={"width": 1100, "height": 800},
            args=["--disable-backgrounding-occluded-windows", "--disable-renderer-backgrounding"])
        self.ctx.add_init_script(INTERCEPTAR % json.dumps(self.paises))
        self.pag = self.ctx.pages[0] if self.ctx.pages else self.ctx.new_page()
        try:
            self.pag.goto(URL)
        except ErroBrowser:
            pass  # jogos() volta a tentar

    def jogos(self, recarregar=False, insistir=True):
        """Lista de jogos, ou None se a pagina nao pode ser lida.

        `insistir=False` so le o que la esta: recarregar pode demorar meio minuto sem internet, e a camara parava.
        """
        for tentativa in range(2 if insistir else 1):
            try:
                if insistir and self.pag.is_closed():  # o Chrome foi abaixo ou alguem fechou a janela
                    self._reabrir()
                if recarregar or tentativa:
                    ha = time.monotonic() - self.adiantada if self.adiantada and not tentativa else 99
                    self.adiantada = None
                    if ha > 60:
                        self.pag.goto(URL)
                        ha = 0
                    self.pag.wait_for_timeout(max(0, 5 - ha) * 1000)  # a pagina vai juntando os jogos
                r = self.pag.evaluate(self.js)
                if r["pronta"]:
                    return r["jogos"]
            except ErroBrowser:
                pass
        return None

    def adiantar(self):
        """Comeca ja a recarregar a pagina, enquanto o publico ve o resultado; a escolha seguinte aproveita."""
        self.adiantada = None
        try:
            self.pag.goto(URL, wait_until="commit", timeout=5000)
            self.adiantada = time.monotonic()
        except ErroBrowser:
            pass  # jogos() recarrega como de costume

    def _reabrir(self):
        try:
            self.ctx.close()
        except ErroBrowser:
            pass
        self._abrir()

    def sessao_iniciada(self):
        """True so na propria pagina do aoe2recs (nao na da Steam ou da Xbox) e sem o convite para entrar."""
        try:
            return (self.pag.url.startswith(URL) and self.pag.locator("table").count() > 0
                    and self.pag.get_by_text("Log in with", exact=False).locator("visible=true").count() == 0)
        except ErroBrowser:
            return False  # a meio de mudar de pagina

    def esperar_sessao(self, segundos):
        """Espera que a pessoa inicie sessao na janela do programa."""
        seguidas = 0
        for _ in range(segundos // 3):
            seguidas = seguidas + 1 if self.sessao_iniciada() else 0
            if seguidas == 2:
                return True
            try:
                self.pag.wait_for_timeout(3000)
            except ErroBrowser:
                return False  # a janela foi fechada
        return False

    def endereco(self, jogo):
        """aoe2de://1/<id> do jogo, ou None (sem sessao, versao diferente, etc.)."""
        try:
            self.pag.evaluate("window.__alvo = null")
            # Procura o jogo outra vez pelo nome: a lista muda de ordem a qualquer momento.
            link = self.pag.evaluate_handle(self.js, jogo["id"]).as_element()
            if not link:
                return None
            link.click(timeout=5000)
            self.pag.wait_for_timeout(1500)
            alvo = self.pag.evaluate("window.__alvo")
        except ErroBrowser:
            return None
        return alvo if alvo and alvo.startswith("aoe2de://1/") and alvo[11:].isdigit() else None

    def fechar(self):
        self.ctx.close()
        self.pw.stop()


class OBS:
    medida = 2560, 1440  # tamanho das imagens do CaptureAge: o do ecra, para o OBS nao as esticar

    def __init__(self, cfg):
        self.cfg, self.c, self.silenciados = cfg, None, []
        self._ligar()

    def _ligar(self):
        ws = Path(os.environ["APPDATA"]) / "obs-studio/plugin_config/obs-websocket/config.json"
        senha = json.loads(ws.read_text(encoding="utf-8-sig")).get("server_password", "")
        self.c = obsws.ReqClient(host="localhost", port=self.cfg["porta"], password=senha, timeout=10)

    def _pedir(self, metodo, *args):
        try:
            return getattr(self.c, metodo)(*args)
        except obsws.error.OBSSDKRequestError:
            raise  # o OBS respondeu que nao: repetir nao ajuda
        except Exception:
            self._ligar()
            return getattr(self.c, metodo)(*args)

    def em_falta(self):
        """Nomes de cenas/fontes da configuracao que nao existem no OBS."""
        cenas = {c["sceneName"] for c in self._pedir("get_scene_list").scenes}
        fontes = {f["inputName"] for f in self._pedir("get_input_list").inputs}
        return ([n for n in (self.cfg["cena_inicio"], self.cfg["cena_jogo"], self.cfg["cena_fim"]) if n not in cenas]
                + [n for n in [self.cfg["fonte_captureage"], *self.cfg["silenciar"]] if n not in fontes])

    def silenciar(self):
        # A lista fica em disco: se o programa for fechado a forca, o proximo ainda sabe o que repor.
        if SILENCIADOS.exists():
            self.silenciados = json.loads(SILENCIADOS.read_text(encoding="utf-8"))
        for nome in self.cfg["silenciar"]:
            if not self._pedir("get_input_mute", nome).input_muted and nome not in self.silenciados:
                self.silenciados.append(nome)
        SILENCIADOS.write_text(json.dumps(self.silenciados), encoding="utf-8")
        for nome in self.silenciados:
            self._pedir("set_input_mute", nome, True)

    def repor_som(self):
        while self.silenciados:
            self._pedir("set_input_mute", self.silenciados[-1], False)
            self.silenciados.pop()
        SILENCIADOS.unlink(missing_ok=True)

    def em_directo(self):
        return self._pedir("get_stream_status").output_active

    def a_religar(self):
        """O OBS perdeu a ligacao ao Restream e esta a tentar voltar."""
        return self._pedir("get_stream_status").output_reconnecting

    def atraso(self):
        """Segundos do "Stream Delay" do OBS (0 se estiver desligado)."""
        ler = lambda nome: self._pedir("get_profile_parameter", "Output", nome).parameter_value
        return int(ler("DelaySec") or 20) if ler("DelayEnable") == "true" else 0

    def segundos_no_ar(self):
        return self._pedir("get_stream_status").output_duration / 1000

    def cena(self, nome):
        self._pedir("set_current_program_scene", nome)

    def cena_actual(self):
        return self._pedir("get_current_program_scene").current_program_scene_name

    def iniciar(self):
        self._pedir("start_stream")

    def parar(self):
        self._pedir("stop_stream")

    def preparar_apoio(self, cfg, ficheiro):
        """Cria a fonte do cartao de apoio, escondida, no canto inferior esquerdo da cena do jogo.

        Se ja existir, manda o que estiver no OBS: posicao, tamanho e video (a nao ser que o ficheiro dele falte).
        """
        cena, nome = self.cfg["cena_jogo"], cfg["fonte"]
        dados = dict(is_local_file=True, looping=False, restart_on_activate=True, clear_on_media_end=False)
        video = dict(local_file=str(ficheiro).replace("\\", "/"))
        existe = nome in {f["inputName"] for f in self._pedir("get_input_list").inputs}
        if existe:
            actual = self._pedir("get_input_settings", nome).input_settings.get("local_file")
            self._pedir("set_input_settings", nome, dados if actual and Path(actual).is_file() else dados | video, True)
        else:
            item = self._pedir("create_input", cena, nome, "ffmpeg_source", dados | video, False).scene_item_id
            # O video esta desenhado para uma tela de 2560 x 1440: ai fica a 1:1 e em pixeis certos, para nao desfocar.
            tela = self._pedir("get_video_settings")
            escala, margem = tela.base_width / 2560, round(tela.base_width * .01)
            self._pedir("set_scene_item_transform", cena, item, dict(
                alignment=9, positionX=margem, positionY=tela.base_height - margem, scaleX=escala, scaleY=escala))  # 9: canto inferior esquerdo
        self.mostrar_apoio(nome, False)
        return not existe

    def mostrar_apoio(self, nome, visivel):
        cena = self.cfg["cena_jogo"]
        self._pedir("set_scene_item_enabled", cena, self._pedir("get_scene_item_id", cena, nome, 0).scene_item_id, visivel)

    def correr_rodape(self, nome):
        """Passa o video do rodape desde o inicio, na cena do jogo."""
        cena = self.cfg["cena_jogo"]
        self._pedir("set_scene_item_enabled", cena, self._pedir("get_scene_item_id", cena, nome, 0).scene_item_id, True)
        self._pedir("trigger_media_input_action", nome, "OBS_WEBSOCKET_MEDIA_INPUT_ACTION_RESTART")

    def cao(self, dados):
        """Muda a expressao do cao: `dados` sao o estado e os segundos, ou o evento (ver `cao.py`). Se a fonte nao existir no OBS, a ordem nao faz nada."""
        self._pedir("call_vendor_request", "obs-browser", "emit_event",
                    dict(event_name=EVENTO, event_data=dados))

    def confronto(self, fonte, dados):
        """Abre o cartao head to head; a pagina fecha-o sozinha. False se a fonte nao existir no OBS."""
        if fonte not in {f["inputName"] for f in self._pedir("get_input_list").inputs}:
            return False
        self._pedir("call_vendor_request", "obs-browser", "emit_event", dict(event_name=H2H, event_data=dados))
        return True

    def pagina_do_cao(self):
        """O ficheiro que a fonte do cao mostra."""
        dados = self._pedir("get_input_settings", "MOE Cao").input_settings
        return dados["local_file"] if dados.get("is_local_file") else dados["url"]

    def paginas(self):
        """Os enderecos das fontes Browser do OBS. Podem ter codigos de acesso: nao os escrever em lado nenhum."""
        nomes = [f["inputName"] for f in self._pedir("get_input_list").inputs if f["inputKind"] == "browser_source"]
        return [self._pedir("get_input_settings", n).input_settings.get("url", "") for n in nomes]

    def imagem(self):
        r = self._pedir("get_source_screenshot", self.cfg["fonte_captureage"], "jpg", *self.medida, 95)
        return Image.open(io.BytesIO(base64.b64decode(r.image_data.split(",", 1)[1])))
