"""Testa a criacao da fonte do cartao de apoio com um OBS falso."""
import sys
import tempfile
import types
from pathlib import Path
from types import SimpleNamespace as N

for nome in ("obsws_python", "playwright", "playwright.sync_api"):  # so interessam a quem tem o OBS e o Chrome
    sys.modules.setdefault(nome, types.ModuleType(nome))
sys.modules["playwright.sync_api"].sync_playwright = sys.modules["playwright.sync_api"].Error = Exception
sys.modules["obsws_python"].error = N(OBSSDKRequestError=type("Recusado", (Exception,), {}))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "atalaia"))

import fontes

CFG = dict(fonte="Apoio QR")
nosso, outro = (Path(tempfile.mkdtemp()) / n for n in ("nosso.webm", "outro.webm"))
outro.touch()


def preparar(existe, video=None, largura=2560):
    pedidos = {}
    respostas = dict(get_input_list=N(inputs=[dict(inputName="Apoio QR")] if existe else []), create_input=N(scene_item_id=7),
                     get_input_settings=N(input_settings=dict(local_file=video) if video else {}), get_scene_item_id=N(scene_item_id=7),
                     get_video_settings=N(base_width=largura, base_height=largura * 9 // 16))
    obs = fontes.OBS.__new__(fontes.OBS)
    obs.cfg = dict(cena_jogo="Jogo")
    obs._pedir = lambda metodo, *args: (pedidos.__setitem__(metodo, args), respostas.get(metodo))[1]
    assert obs.preparar_apoio(CFG, nosso) is not existe
    assert pedidos["set_scene_item_enabled"] == ("Jogo", 7, False)
    return pedidos


p = preparar(False)
assert p["create_input"][3]["local_file"].endswith("nosso.webm") and p["create_input"][4] is False
assert p["set_scene_item_transform"][2] == dict(alignment=9, positionX=26, positionY=1414, scaleX=1, scaleY=1)
assert preparar(False, largura=1920)["set_scene_item_transform"][2]["scaleX"] == .75
p = preparar(True, str(outro))
assert "set_scene_item_transform" not in p and "local_file" not in p["set_input_settings"][1]
assert "local_file" in preparar(True, "D:/apagado.webm")["set_input_settings"][1] and "local_file" in preparar(True)["set_input_settings"][1]
pedidos = []
obs = fontes.OBS.__new__(fontes.OBS)
obs.cfg = dict(cena_jogo="Jogo")
obs._pedir = lambda *args: (pedidos.append(args), N(scene_item_id=9))[1]
obs.correr_rodape("MOE Rodape")
assert pedidos[1:] == [("set_scene_item_enabled", "Jogo", 9, True), ("trigger_media_input_action", "MOE Rodape", "OBS_WEBSOCKET_MEDIA_INPUT_ACTION_RESTART")]
print("ok")
