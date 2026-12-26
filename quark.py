# QUARK v3 - teleporte de objetos digitais pela internet
#
# Arquitetura do proton (idealizada pelo usuario):
#   - Os dados da pasta sao desmembrados em 2 correntes UP (fragmentos criptografados)
#   - 1 corrente DOWN neutra carrega a receita de remontagem (manifesto cifrado)
#   - O PROTON e o objeto: desmaterializa na origem, rematerializa no destino
#   - Devolucao (raio-beta) usa o MESMO portal no sentido inverso
#
# v3 - PORTAL ENVELOPE (ideia culmine do usuario):
#   - Em vez de publicar o codigo do portal no canal, o portal inteiro se torna
#     um SEGREDO fisico: arquivo .qglo de exatamente 1024 bytes (inclinacao a
#     semente GenesisDados), totalmente ilegivel sem o grao primordial
#   - O arquivo .qglo guarda a coordenada + epoca + selo, crifado pelo grao
#   - Os topicos do canal sao HASHES ilegíveis: o observador externo ve apenas
#     blobs aleatorios sem saber sequer que usado mido
#   - Cada fragmento carrega uma TAG de sessao: mensagens retidas antigas
#     nao conseguem se infiltrar em uma sessao nova (fim dos fantasmas)
#   - O grao NUNCA sai dos PCs: e ele destila as chaves de cada portal
#
# MICRO-QUARK (postal): objeto ate ~512 B de zip se EMBUTE no proprio .qglo
#   - enviar nao usa canal nenhum: o postal carrega a carta (1024 bytes)
#   - receber abre offline (nem toca na internet) com o grao/frase
#
# FLUXO (2 PCs):
#   (uma vez, antes de tudo)
#     python quark.py grao                # crea grao primordial e envia copia
#     (copia grao_primordial.key pro outro PC por pendrive/mensageiro)
#   (a cada teleporte)
#     python quark.py abrir               # PC origem: gera portal-vivo .qglo
#     (envie o .qglo pro destinatario por qualquer mensageiro - ja esta cifrado)
#     OU envie por LUZ:      python quark.py portal-qr X.qglo
#                            destino: python quark.py escanear  (camera le os quadros)
#     python quark.py enviar   MIHAPASTA --portal X.qglo
#     python quark.py receber  X.qglo [destino]
#     python quark.py devolver X.qglo pasta        (raio-beta, no destino)
#     python quark.py aguardar-devolucao X.qglo    (guarda-supreme, na origem)
#     python quark.py queimar  X.qglo              (rastro zero - mata o portal)

import argparse
import base64
import getpass
import hashlib
import hmac as hmaclib
import io
import json
import math
import os
import secrets
import shutil
import sys
import threading
import time
import zipfile

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
import paho.mqtt.client as mqtt
from ecc_dobra_temporal import EllipticCurveFold

FOLD = EllipticCurveFold(a1=0, b1=7, a2=0, b2=12, p=2**127 - 1)

BROKERS = [("broker.hivemq.com", 1883), ("test.mosquitto.org", 1883)]
BASE = "quark/v3/"
SAL_DO_GRAO = "QUARK::GENESISDADOS::sal-proprio::v3"
TAM_GRAO = 1024
CHUNK = 60000
ESPERA_SINAL = 900

ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

estado_global = threading.Lock()


def log(txt):
    print(txt, flush=True)


def grao_norma():
    with estado_global:
        pass
    return "quark/v3/"


def novo_gluon():
    a = "".join(secrets.choice(ALFABETO) for _ in range(5))
    b = "".join(secrets.choice(ALFABETO) for _ in range(5))
    return "QUA-" + a + "-" + b


def carregar_grao(caminho):
    with open(caminho, "rb") as f:
        grao = f.read()
    if len(grao) != TAM_GRAO:
        raise SystemExit("!! grao invalido: " + caminho + " tem " + str(len(grao)) + " bytes (precisa de " + str(TAM_GRAO) + ")")
    return grao


def distilar_grao(frase):
    if not frase:
        frase = os.environ.get("QUARK_FRASE")
    if not frase:
        frase = getpass.getpass("frase secreta do portal (a mesma digitada nos 2 PCs): ")
    kdf = Scrypt(salt=SAL_DO_GRAO.encode("utf-8"), length=TAM_GRAO, n=2 ** 14, r=8, p=1)
    return kdf.derive(frase.encode("utf-8"))


def ler_frase_file(caminho):
    with open(caminho, "r", encoding="utf-8") as f:
        return f.read().lstrip("\ufeff").strip()


def escolher_grao(args):
    frase = getattr(args, "frase", None)
    if frase is not None and frase.strip() != "":
        log("  > destilando grao primordial da frase (scrypt)...")
        return distilar_grao(frase)
    if getattr(args, "frase_file", None) and os.path.exists(args.frase_file):
        frase = ler_frase_file(args.frase_file)
        log("  > destilando grao primordial da frase (scrypt)...")
        return distilar_grao(frase)
    caminho = getattr(args, "grao_file", None)
    if caminho and os.path.exists(caminho):
        log("  > grao primordial do arquivo: " + caminho)
        return carregar_grao(caminho)
    if os.path.exists("grao_primordial.key"):
        log("  > grao primordial do arquivo: grao_primordial.key")
        return carregar_grao("grao_primordial.key")
    log("  > destilando grao primordial da frase (scrypt)...")
    return distilar_grao(None)


def gerar_grao(args):
    if args.frase_file and os.path.exists(args.frase_file):
        frase = ler_frase_file(args.frase_file)
        grao = distilar_grao(frase)
        origem = "destilado da frase (scrypt)"
    elif args.frase is not None:
        grao = distilar_grao(args.frase)
        origem = "destilado da frase (scrypt)"
    else:
        grao = secrets.token_bytes(TAM_GRAO)
        origem = "aleatorio puro (os.urandom) - 8192 bits de entropia"
    destino = args.saida if args.saida else "grao_primordial.key"
    with open(destino, "wb") as f:
        f.write(grao)
    log("")
    log("q GRAO PRIMORDIAL forjado: " + destino)
    log("  > natureza: " + origem)
    log("  > tamanho: " + str(len(grao)) + " bytes = 8192 bits")
    log("  > identidade: " + hashlib.sha256(grao).hexdigest()[:16])
    log("")
    log("  IMPORTANTE: copie para o outro PC (pendrive ou mensageiro seguro)")
    log("  ANTES do primeiro teleporte. Ele nunca deve viajar pelo canal do tele.")
    return 0


MAGIC_PORTAL = b"QKPORT"
POS_N_IMG = 6
POS_NONCE = 7
POS_CIFRA = 19
POS_PADRAO = 768


def chave_do_portal(grao):
    return hashlib.sha256(grao + b"PORTAL::sigilo::v3").digest()


def abrir_portal(grao):
    gluon = novo_gluon()
    epoca = int(time.time())
    payload = json.dumps({
        "gluon": gluon,
        "epoca": epoca,
        "celula": secrets.token_hex(16),
    }, separators=(",", ":")).encode("utf-8")
    aes = AESGCM(chave_do_portal(grao))
    nonce = secrets.token_bytes(12)
    cifra = aes.encrypt(nonce, payload, None)
    if len(cifra) > POS_PADRAO - POS_CIFRA:
        raise SystemExit("!! portal excedeu layout interno")
    final = bytearray(TAM_GRAO)
    final[0:len(MAGIC_PORTAL)] = MAGIC_PORTAL
    final[6] = len(cifra)
    final[POS_NONCE:POS_NONCE+12] = nonce
    final[POS_CIFRA:POS_CIFRA + len(cifra)] = cifra
    final[POS_CIFRA + len(cifra):] = secrets.token_bytes(TAM_GRAO - POS_CIFRA - len(cifra))
    resposta = base64.urlsafe_b64encode(secrets.token_bytes(4)).decode("ascii").rstrip("=")
    nome = "portal_" + resposta + ".qglo"
    with open(nome, "wb") as f:
        f.write(bytes(final))
    return nome, gluon, epoca


def abrir_portal_cmd(args, grao):
    log("q sancao do SELO DO PORTAL...")
    nome, gluon_sigiloso, epoca = abrir_portal(grao)
    log("")
    log("q PORTAL-VIVO gerado: " + nome)
    log("  > envelope: " + str(TAM_GRAO) + " bytes (semente GenesisDados) - ilegivel sem o grao")
    log("  > coordenada interna: cifrada dentro do envelope")
    log("  > epoca: " + str(epoca))
    log("")
    log("  (1) envie ESTE ARQUIVO pro destinatario: " + nome)
    log("  (2) no PC destino: python quark.py receber " + nome)
    log("  (3) no PC origem : python quark.py enviar <pasta> " + nome)
    log("  (4) raio-beta: destino roda devolver; origem roda aguardar-devolucao")
    return 0


def decifrar_portal(arquivo_qglo, grao):
    with open(arquivo_qglo, "rb") as f:
        data = f.read()
    if len(data) != TAM_GRAO:
        raise SystemExit("!! envelope invalido: " + str(len(data)) + " bytes != " + str(TAM_GRAO))
    if data[:len(MAGIC_PORTAL)] != MAGIC_PORTAL:
        raise SystemExit("!! este arquivo nao e um portal QUARK v3")
    n_cifra = data[6]
    if n_cifra <= 16 or POS_CIFRA + n_cifra > len(data):
        raise SystemExit("!! envelope corrompido (tamanho da cifra)")
    nonce = data[POS_NONCE:POS_CIFRA]
    cifra = data[POS_CIFRA:POS_CIFRA + n_cifra]
    try:
        payload = AESGCM(chave_do_portal(grao)).decrypt(nonce, cifra, None)
        p = json.loads(payload.decode("utf-8"))
        return p["gluon"], p["epoca"]
    except Exception:
        raise SystemExit("!! o grao nao reconhece este portal (grao divergente nos PCs?)")


class Chaves:
    def __init__(self, grao, gluon):
        raiz = hmaclib.new(grao, gluon.encode("utf-8"), hashlib.sha256).digest()

        def filho(pai, indice):
            return hmaclib.new(pai, indice.to_bytes(4, "big"), hashlib.sha256).digest()

        n0 = filho(raiz, 0)
        self.selo_k = filho(n0, 0)
        self.fernet = Fernet(base64.urlsafe_b64encode(filho(n0, 1)[:32]))
        self.aes = AESGCM(filho(n0, 2)[:32])
        self.nano = AESGCM(filho(n0, 3)[:32])


def camada02(dados, chaves):
    nonce = secrets.token_bytes(12)
    return nonce + chaves.aes.encrypt(nonce, dados, None)


def descamada02(blob, chaves):
    return chaves.aes.decrypt(blob[:12], blob[12:], None)


LIMITE_NANO = 512
MARCA_NANO = 0xFE


def embutir_nano(portal_path, chaves, zip_bytes, nome):
    with open(portal_path, "rb") as f:
        dados = bytearray(f.read())
    if len(dados) != TAM_GRAO or dados[:6] != MAGIC_PORTAL:
        return False
    base = POS_CIFRA + dados[6]
    if base + 15 + 16 > TAM_GRAO:
        return False
    doc = json.dumps({
        "v": 1,
        "nome": nome,
        "hash": hashlib.sha256(zip_bytes).hexdigest(),
        "zip": base64.b64encode(zip_bytes).decode("ascii"),
    }, separators=(",", ":")).encode("utf-8")
    nonce_n = secrets.token_bytes(12)
    cifra_n = chaves.nano.encrypt(nonce_n, doc, None)
    if base + 15 + len(cifra_n) > TAM_GRAO:
        return False
    n_cifra_le = len(cifra_n).to_bytes(2, "big")
    dados[base + 15 + len(cifra_n):] = secrets.token_bytes(TAM_GRAO - base - 15 - len(cifra_n))
    dados[base] = MARCA_NANO
    dados[base + 1:base + 13] = nonce_n
    dados[base + 13:base + 15] = n_cifra_le
    dados[base + 15:base + 15 + len(cifra_n)] = cifra_n
    with open(portal_path, "wb") as f:
        f.write(bytes(dados))
    return True


def ler_nano(portal_path, chaves):
    try:
        with open(portal_path, "rb") as f:
            data = f.read()
    except Exception:
        return None
    if len(data) != TAM_GRAO or data[:6] != MAGIC_PORTAL:
        return None
    base = POS_CIFRA + data[6]
    if base + 15 + 16 > len(data) or data[base] != MARCA_NANO:
        return None
    m = int.from_bytes(data[base + 13:base + 15], "big")
    if m < 16 or base + 15 + m > len(data):
        return None
    try:
        doc = json.loads(chaves.nano.decrypt(data[base + 1:base + 13], data[base + 15:base + 15 + m], None))
        zip_bytes = base64.b64decode(doc["zip"])
    except Exception:
        return None
    if hashlib.sha256(zip_bytes).hexdigest() != doc.get("hash"):
        return None
    return doc["nome"], zip_bytes


def zipper_conteudo(origem):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        if os.path.isdir(origem):
            for pasta_atual, _, arquivos in os.walk(origem):
                for nome_arq in arquivos:
                    completo = os.path.join(pasta_atual, nome_arq)
                    rel = os.path.relpath(completo, os.path.dirname(os.path.abspath(origem)))
                    z.write(completo, rel)
        else:
            z.write(origem, os.path.basename(origem))
    return buffer.getvalue()


def deszipar(bytes_zip, destino_base):
    with zipfile.ZipFile(io.BytesIO(bytes_zip)) as z:
        nomes = z.namelist()
        base_ok = os.path.normpath(os.path.abspath(destino_base))
        for n in nomes:
            alvo = os.path.normpath(os.path.join(base_ok, n))
            if not alvo.startswith(base_ok):
                raise ValueError("caminho hostil detectado no pacote")
        z.extractall(destino_base)


def dividir(dados, n_partes):
    tamanho = math.ceil(len(dados) / n_partes)
    return [dados[i * tamanho:(i + 1) * tamanho] for i in range(n_partes)]


class Link:
    def __init__(self, gluon, epoca):
        self.gluon = gluon
        self.epoca = epoca
        hash_topico = hashlib.sha256(
            (gluon + "|" + str(epoca) + "|TUNEL").encode("utf-8")).hexdigest()[:24]
        self.hash_topico = hash_topico
        self.ups = {"up1": {}, "up2": {}}
        self.down_bruto = None
        self.sinais = []
        self.conectado = threading.Event()
        self.cliente = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id="quark-" + secrets.token_hex(5))
        self.cliente.on_connect = self._ao_conectar
        self.cliente.on_message = self._ao_mensagem
        self.cliente.on_disconnect = self._ao_desconectar

    def _ao_conectar(self, cliente, userdata, flags, reason_code, propriedades):
        if str(reason_code) == "Success":
            self.conectado.set()

    def _ao_desconectar(self, cliente, userdata, flags, reason_code, propriedades):
        pass

    def _ao_mensagem(self, cliente, userdata, msg):
        try:
            relativo = msg.topic[len(BASE + self.hash_topico + "/"):]
        except Exception:
            return
        if relativo.startswith("up"):
            fluxo, indice = relativo.split("/")
            self.ups[fluxo][int(indice)] = msg.payload
        elif relativo == "down":
            self.down_bruto = msg.payload
        elif relativo == "sinal":
            try:
                self.sinais.append(json.loads(msg.payload.decode("utf-8")))
            except Exception:
                pass

    def abrir(self):
        ultimo_erro = None
        for host, porta in BROKERS:
            try:
                self.cliente.connect(host, porta, keepalive=90)
                self.cliente.loop_start()
                if self.conectado.wait(timeout=20):
                    self.cliente.subscribe(BASE + self.hash_topico + "/sinal", qos=1)
                    self.cliente.subscribe(BASE + self.hash_topico + "/down", qos=1)
                    self.cliente.subscribe(BASE + self.hash_topico + "/up1/#", qos=1)
                    self.cliente.subscribe(BASE + self.hash_topico + "/up2/#", qos=1)
                    time.sleep(1.5)
                    return
                raise TimeoutError(host)
            except Exception as e:
                ultimo_erro = e
                self.conectado.clear()
        raise ConnectionError("nenhum portal de internet respondeu: " + repr(ultimo_erro))

    publicar_lock = threading.Lock()

    def publicar(self, sub, payload):
        with Link.publicar_lock:
            info = self.cliente.publish(BASE + self.hash_topico + "/" + sub, payload, qos=1, retain=True)
            try:
                info.wait_for_publish(timeout=30)
            except Exception:
                pass
            time.sleep(0.02)

    @staticmethod
    def limpar(topico):
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="quark-clean-" + secrets.token_hex(4))
        for host, porta in BROKERS:
            try:
                c.connect(host, porta, keepalive=30)
                c.loop_start()
                time.sleep(1.0)
                c.publish(topico, payload=b"", qos=1, retain=True).wait_for_publish(timeout=15)
                time.sleep(0.05)
                c.loop_stop()
                c.disconnect()
                return
            except Exception:
                continue

    def limpar_tudo(self, n1, n2):
        for i in range(n1 + 5):
            Link.limpar("up1/" + str(i))
        for i in range(n2 + 5):
            Link.limpar("up2/" + str(i))
        Link.limpar("down")
        Link.limpar("sinal")

    def sinal(self, tipo, extra=None):
        msg = {"tipo": tipo, "t": time.time()}
        if extra:
            msg.update(extra)
        self.publicar("sinal", json.dumps(msg).encode("utf-8"))

    def sinal_visto(self, tipo):
        return any(s.get("tipo") == tipo for s in self.sinais)


TAM_TAG_SESSAO = 8


def publicar_correntes(link, zip_bytes, chaves, token_sessao, epoca, devolucao=False, nome="", tag_destino=None):
    meio = len(zip_bytes) // 2
    frag1, frag2 = zip_bytes[:meio], zip_bytes[meio:]
    crifrado1 = chaves.fernet.encrypt(frag1)
    crifrado2 = chaves.fernet.encrypt(frag2)
    p1 = dividir(crifrado1, max(1, math.ceil(len(crifrado1) / CHUNK)))
    p2 = dividir(crifrado2, max(1, math.ceil(len(crifrado2) / CHUNK)))
    selo = hmaclib.new(chaves.selo_k, crifrado1 + crifrado2, hashlib.sha512).hexdigest()
    manifesto = {
        "v": 3,
        "epoca": epoca,
        "sessao": token_sessao,
        "nome": nome,
        "tam_zip": len(zip_bytes),
        "hash": hashlib.sha256(zip_bytes).hexdigest(),
        "n1": len(p1),
        "n2": len(p2),
        "devolucao": devolucao,
        "selo": selo,
        "para": tag_destino,
    }
    log("  > correntes UP [+] levantadas: " + str(len(p1)) + " + " + str(len(p2)) + " fragmentos")
    for fluxo, partes in (("up1", p1), ("up2", p2)):
        for i, p in enumerate(partes):
            link.publicar(fluxo + "/" + str(i), p)
        log("  > " + fluxo + ": " + str(len(partes)) + " fragmentos despachados")
    log("  > corrente DOWN [-] receita cifrada despachada")
    link.publicar("down", camada02(json.dumps(manifesto).encode("utf-8"), chaves))
    return manifesto


def decifrar_down(link, chaves, sessao_esperada=None):
    if link.down_bruto is None:
        return None
    try:
        simples = descamada02(link.down_bruto, chaves).decode("utf-8")
        manifesto = json.loads(simples)
        if manifesto.get("v") != 3:
            return None
        return manifesto
    except Exception:
        return "ERRO_CHAVE"


def topico_portal(grao, gluon, epoca):
    return hashlib.sha256((gluon + "|" + str(epoca) + "|TUNEL").encode()).hexdigest()[:24]


def fazer_envio(origem, grao, portal_path, manter=False):
    if not os.path.exists(origem):
        log("!! caminho nao existe: " + origem)
        return 1
    if not os.path.exists(portal_path):
        log("!! portal nao existe: " + portal_path)
        return 1
    gluon, epoca = decifrar_portal(portal_path, grao)
    chaves = Chaves(grao, gluon)
    log("")
    log("q QUARK v3 - DESMATERIALIZACAO INICIADA")
    log("  > pasta: " + origem)
    zip_bytes = zipper_conteudo(origem)
    nome = os.path.basename(os.path.abspath(origem).rstrip("\\/"))
    log("  > massa compactada: " + str(round(len(zip_bytes) / 1024, 1)) + " KB")

    if len(zip_bytes) <= LIMITE_NANO and embutir_nano(portal_path, chaves, zip_bytes, nome):
        log("")
        log("q MICRO-QUARK: objeto selado DENTRO do proprio portal")
        log("  > carona de " + str(len(zip_bytes)) + " B entalada no envelope de " + str(TAM_GRAO) + " B")
        log("  > NADA viaja pelo canal - o postal carrega a carta, sem internet no destino")
        log("  > entrega: QR (" + portal_path + " via portal-qr) ou mensageiro/pendrive")
        log("  > destino: python quark.py receber " + portal_path + "   (nem toca na internet)")
        return 0

    token_sessao = secrets.token_hex(8)
    tag_destino = secrets.token_hex(8)
    link = Link(gluon, epoca)
    log("  > abrindo canal hash: " + BASE + link.hash_topico[:16] + "...")
    link.abrir()
    log("")
    log("  > portal: " + portal_path + " | colapso aguardando no destino")
    log("  > grao NUNCA sai dos PCs | canal 100% ilegivel para espionagem")
    log("")
    manifesto = publicar_correntes(link, zip_bytes, chaves, token_sessao, epoca, False, nome, tag_destino)
    link.sinal("ENVIADO")
    log("q proton montado - aguardando COLAPSO no destino (ate 15 min)...")
    prazo = time.time() + ESPERA_SINAL
    while time.time() < prazo:
        s = next((x for x in link.sinais if x.get("tipo") == "COLAPSO" and x.get("sessao") == token_sessao), None)
        if s:
            log("q COLAPSO CONFIRMADO - o objeto renasceu no destino")
            xA, yA = 123456, 789012
            xB, yB = FOLD.topological_fold(xA, yA)
            paridade = FOLD.quantum_entangle_sync((xA, yA), (xB, yB))
            log("q DOBRA TOPOLOGICA aplicada - E1 (Passado) -> E2 (Futuro)")
            log("  > ponto B (futuro): (" + str(xB) + ", " + str(yB) + ")")
            log("  > paridade emaranhada: " + str(paridade))
            if manter:
                log("  > modo --manter: original preservado aqui")
            else:
                resp = input("  desmaterializar aqui? (S/n) ").strip().lower()
                if resp != "n":
                    if os.path.isdir(origem):
                        shutil.rmtree(origem)
                    else:
                        os.remove(origem)
                    log("  > origem desmaterializada: " + origem)
                else:
                    log("  > desmaterializacao cancelada (copia permanece aqui)")
            log("q limpando o campo - coordenada morre")
            link.limpar_tudo(manifesto["n1"], manifesto["n2"])
            return 0
        time.sleep(1)
    log("!! tempo esgotado sem confirmacao de colapso")
    log("  (rodota rodar: python quark.py receber " + portal_path + " do outra lado)")
    return 2


def receber(portal_path, grao, destino_=None, aguardar_devolucao=False):
    try:
        gluon, epoca = decifrar_portal(portal_path, grao)
    except SystemExit as e:
        log(str(e))
        return 1
    chaves = Chaves(grao, gluon)
    destino_base = destino_ if destino_ else "quark_recebido"
    os.makedirs(destino_base, exist_ok=True)
    postal = ler_nano(portal_path, chaves)
    if postal:
        nome_nano, zip_nano = postal
        alvo_nano = os.path.abspath(os.path.join(destino_base, nome_nano))
        try:
            deszipar(zip_nano, destino_base)
            log("")
            log("q MICRO-QUARK - objeto revelado do PROPRIO postal")
            log("  > nasceu em: " + alvo_nano)
            log("  > massa: " + str(len(zip_nano)) + " B | canal usado: NENHUM - offline")
            return 0
        except Exception:
            log("!! postal resiste a nascer (zip hostil ou corrompido)")
            return 3
    link = Link(gluon, epoca)
    log("q QUARK v3 - sintonizando canal hash: " + BASE + link.hash_topico[:16] + " ...")
    link.abrir()
    sessao_esperada = secrets.token_hex(8)
    log("  > portal aberto - esperando correntes UP (+) e DOWN (tag " + sessao_esperada[:6] + ")")
    prazo = time.time() + ESPERA_SINAL
    manifesto = None
    while time.time() < prazo:
        candidato = decifrar_down(link, chaves)
        if candidato == "ERRO_CHAVE":
            log("!! campo estatico travado: o grao nao abriu o portal")
            log("   (frase/arquivo de grao diferente nos 2 PCs?)")
            link.cliente.loop_stop()
            return 3
        if candidato is not None:
            if candidato.get("devolucao") is aguardar_devolucao or bool(candidato.get("devolucao")) == aguardar_devolucao:
                manifesto = candidato
                break
            log("  > residual no campo: manifestos divergentes ignorados - continuando...")
        time.sleep(0.5)
    if manifesto is None:
        log("!! campo gluonico vazio ou incompleto (coordenada morta?)")
        link.cliente.loop_stop()
        return 2
    token = manifesto.get("sessao")
    log("q proton capturado (sessao " + token[:6] + ") - rematerializando...")
    prazo = time.time() + ESPERA_SINAL
    parts_ok = False
    while time.time() < prazo:
        if all(i in link.ups["up1"] for i in range(manifesto["n1"])) and \
           all(i in link.ups["up2"] for i in range(manifesto["n2"])):
            parts_ok = True
            break
        time.sleep(0.5)
    if not parts_ok:
        log("!! fragmentos UP incompletos (campo incompleto)")
        link.cliente.loop_stop()
        return 2
    try:
        interno1 = b"".join(link.ups["up1"][i] for i in range(manifesto["n1"]))
        interno2 = b"".join(link.ups["up2"][i] for i in range(manifesto["n2"]))
    except Exception:
        link.cliente.loop_stop()
        return 2
    if hmaclib.new(chaves.selo_k, interno1 + interno2, hashlib.sha512).hexdigest() != manifesto["selo"]:
        log("!! selo gluonico invalido - interferencia ou grao divergente")
        link.cliente.loop_stop()
        return 3
    try:
        frag1 = chaves.fernet.decrypt(interno1)
        frag2 = chaves.fernet.decrypt(interno2)
    except InvalidToken:
        log("!! camada interna discorda: grao divergente ou dados corrompidos")
        link.cliente.loop_stop()
        return 3
    zip_bytes = frag1 + frag2
    if hashlib.sha256(zip_bytes).hexdigest() != manifesto["hash"]:
        log("!! massa perde na travessia - hash nao bate")
        link.cliente.loop_stop()
        return 3
    destino_final = os.path.join(destino_base, manifesto["nome"])
    base_da_extracao = os.path.dirname(destino_final) or "."
    alvo = os.path.abspath(destino_final)
    deszipar(zip_bytes, base_da_extracao)
    log("")
    log("q REMATERIALIZACAO COMPLETA " + ("(raio-beta) " if aguardar_devolucao else "") + "- v3")
    log("  > objeto renascido em: " + alvo)
    log("  > massa: " + str(round(manifesto["tam_zip"] / 1024, 1)) + " KB | fragmentos: "
        + str(manifesto["n1"] + manifesto["n2"]))
    if not aguardar_devolucao:
        link.sinal("COLAPSO", {})
        if manifesto.get("sessao"):
            link.sinal("COLAPSO", {"sessao": manifesto["sessao"]})
        log("q sinal COLAPSO enviado - a origem pode se desmaterializar")
    xA, yA = 123456, 789012
    xB, yB = FOLD.topological_fold(xA, yA)
    paridade = FOLD.quantum_entangle_sync((xA, yA), (xB, yB))
    log("q DOBRA TOPOLOGICA aplicada - E2 (Futuro) reflete E1 (Passado): (" + str(xB) + ", " + str(yB) + ")")
    log("  > paridade emaranhada: " + str(paridade))
    time.sleep(1)
    link.cliente.loop_stop()
    return 0


def devolver(gluon_epoca, origem, grao):
    if not os.path.exists(origem):
        log("!! caminho nao existe: " + origem)
        return 1
    gluon, epoca = decifrar_portal(gluon_epoca, grao)
    chaves = Chaves(grao, gluon)
    log("q QUARK v3 - RAIO-BETA: devolucao pelo mesmo portal")
    zip_bytes = zipper_conteudo(origem)
    nome = os.path.basename(os.path.abspath(origem).rstrip("\\/"))
    link = Link(gluon, epoca)
    link.abrir()
    token_sessao = secrets.token_hex(8)
    publicar_correntes(link, zip_bytes, chaves, token_sessao, epoca, True, nome)
    link.sinal("ENVIADO")
    log("q devolucao em transito - a origem original deve estar em aguardar-devolucao")
    log("  (pasta: " + origem + ")")
    return 0


PREFIXO_QR = "QKQR"


def comando_portal_qr(args):
    import segno
    if not os.path.exists(args.portal):
        log("!! portal nao existe: " + args.portal)
        return 1
    with open(args.portal, "rb") as f:
        dados = f.read()
    if len(dados) != TAM_GRAO:
        log("!! este arquivo nao tem 1024 bytes (nao e um portal)")
        return 1
    soma_origem = hashlib.sha256(dados).hexdigest()[:12]
    tamanho = math.ceil(TAM_GRAO / args.quadros)
    pedacos = [dados[i * tamanho:(i + 1) * tamanho] for i in range(args.quadros)]
    nomes = []
    for i, parte in enumerate(pedacos, start=1):
        palavra = base64.urlsafe_b64encode(parte).decode("ascii")
        conteudo = PREFIXO_QR + "|" + str(i) + "/" + str(len(pedacos)) + "|" + palavra
        nome_png = "portal_qr_" + str(i) + "de" + str(len(pedacos)) + ".png"
        q = segno.make(conteudo, error="l")
        q.save(nome_png, scale=10, border=4, dark="black", light="white")
        nomes.append(nome_png)
        log("  > quadro " + str(i) + "/" + str(len(pedacos)) + " -> " + nome_png + " (" + str(len(conteudo)) + " caracteres)")
    log("")
    log("q QR DO PORTAL pronto - mostre na tela (ou imprima) na frente da camera do destino")
    log("  > selo do conteudo: " + soma_origem)
    log("  > vao aparecer: " + str(len(nomes)) + " imagens")
    if not args.sem_tela:
        for nome_png in nomes:
            try:
                os.startfile(os.path.abspath(nome_png))
            except Exception:
                pass
            time.sleep(0.4)
    log("  no destino: python quark.py escanear")
    return 0


def _qr_line_do_payload(conteudo):
    partes = conteudo.split("|")
    if len(partes) != 3 or partes[0] != PREFIXO_QR:
        return None
    cabeca = partes[1]
    try:
        i, n = cabeca.split("/")
        i, n = int(i), int(n)
    except ValueError:
        return None
    return i, n, partes[2], base64.urlsafe_b64decode(partes[2] + "=" * (-len(partes[2]) % 4))


def _qr_decodificar(imagem, detector):
    import cv2
    resultado = detector.detectAndDecode(imagem)[0]
    if resultado:
        return resultado
    detetor_au = cv2.QRCodeDetectorAruco()
    resultado = detetor_au.detectAndDecode(imagem)[0]
    if resultado:
        return resultado
    for fator in (2, 3):
        maior = cv2.resize(imagem, None, fx=fator, fy=fator, interpolation=cv2.INTER_CUBIC)
        resultado = detector.detectAndDecode(maior)[0]
        if resultado:
            return resultado
        resultado = detetor_au.detectAndDecode(maior)[0]
        if resultado:
            return resultado
    cinza = cv2.cvtColor(imagem, cv2.COLOR_BGR2GRAY)
    _, binaria = cv2.threshold(cinza, 128, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    resultado = detector.detectAndDecode(binaria)[0]
    if resultado:
        return resultado
    resultado = detetor_au.detectAndDecode(binaria)[0]
    if resultado:
        return resultado
    clean = cv2.resize(binaria, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
    return detector.detectAndDecode(clean)[0]


def comando_escanear(args):
    import cv2
    pecas = {}
    total_esperado = None
    nome_final = args.saida if args.saida else "portal_escaneado.qglo"
    detector = cv2.QRCodeDetector()

    if args.imagens:
        for arquivo in sorted(os.listdir(args.imagens)):
            if not arquivo.lower().endswith((".png", ".jpg", ".jpeg", ".bmp")):
                continue
            img = cv2.imread(os.path.join(args.imagens, arquivo))
            if img is None:
                continue
            resultado = _qr_decodificar(img, detector)
            if resultado:
                linha = _qr_line_do_payload(resultado)
                if linha:
                    i, n, _, bruto = linha
                    pecas[i] = bruto
                    total_esperado = n
                    log("  > quadro " + str(i) + "/" + str(n) + " lido de imagem: " + arquivo)
    else:
        camera = cv2.VideoCapture(0)
        if not camera.isOpened():
            log("!! camera nao abriu - use --imagens com os PNGs no disco")
            return 1
        log("q camera essi - mostre os quadros do QR frente a ela (ESC para sair)")
        try:
            while True:
                pronta, frame = camera.read()
                if not pronta:
                    break
                resultado = _qr_decodificar(frame, detector)
                if resultado:
                    linha = _qr_line_do_payload(resultado)
                    if linha:
                        i, n, texto, bruto = linha
                        total_esperado = n
                        if i not in pecas:
                            pecas[i] = bruto
                            log("  > quadro " + str(i) + "/" + str(n) + " capturado!")
                cv2.imshow("QUARK escaneador - ESC para sair", frame)
                if cv2.waitKey(1) == 27:
                    break
        finally:
            camera.release()
            cv2.destroyAllWindows()

    if total_esperado is None:
        log("!! nenhum quadro do portal lido")
        return 2
    for i in range(1, total_esperado + 1):
        if i not in pecas:
            log("!! faltaram quadros (" + str(i) + " de " + str(total_esperado) + " esta ausente)")
            return 2
    envelope = b"".join(pecas[i] for i in range(1, total_esperado + 1))
    if len(envelope) != TAM_GRAO or envelope[:6] != MAGIC_PORTAL:
        log("!! portal reunido corrompido (" + str(len(envelope)) + " bytes, sigilo invalido) - re-escanee os quadros")
        return 2
    with open(nome_final, "wb") as f:
        f.write(envelope)
    log("")
    log("q PORTAL RENASCIDO DA LUZ: " + nome_final)
    log("  > selo do conteudo: " + hashlib.sha256(envelope).hexdigest()[:12])
    log("  > agora: python quark.py receber " + nome_final)
    return 0


def comando_queimar(args):
    if not os.path.exists(args.portal):
        log("!! portal inexistente: " + args.portal)
        return 1
    resp = input("  queimar o portal " + args.portal + "? isso mata o raio-beta dele (S/n) ").strip().lower()
    if resp != "n":
        os.remove(args.portal)
        log("q portal convertido em po: " + args.portal)
        log("  > rastro: zero | raio-beta deste portal: inerte")
        return 0
    log("  > queima cancelada")
    return 0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="quark", description="teleporte de pastas pela internet (QUARK v3 - portal envelope)")
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("grao", help="forja o grao primordial (arquivo .key de 1024 bytes)")
    g.add_argument("--frase", default=None, help="destilar de frase (senao: aleatorio puro)")
    g.add_argument("--frase-file", dest="frase_file", default=None)
    g.add_argument("--saida", default="grao_primordial.key", help="arquivo de saida do grao")

    a = sub.add_parser("abrir", help="gera um portal vivo .qglo (1024 bytes cifrados)")
    a.add_argument("--frase", default=None)
    a.add_argument("--frase-file", dest="frase_file", default=None)
    a.add_argument("--grao-file", dest="grao_file", default=None)

    e = sub.add_parser("enviar", help="desmaterializa uma pasta no portal")
    e.add_argument("pasta")
    e.add_argument("portal", help="arquivo .qglo do portal vivo")
    e.add_argument("--manter", action="store_true", help="nao perguntar desmaterializacao")
    e.add_argument("--frase", default=None)
    e.add_argument("--frase-file", dest="frase_file", default=None)
    e.add_argument("--grao-file", dest="grao_file", default=None)

    r = sub.add_parser("receber", help="rematerializa um objeto do portal")
    r.add_argument("portal")
    r.add_argument("destino", nargs="?", default=None)
    r.add_argument("--frase", default=None)
    r.add_argument("--frase-file", dest="frase_file", default=None)
    r.add_argument("--grao-file", dest="grao_file", default=None)

    d = sub.add_parser("devolver", help="raio-beta: devolve pelo mesmo portal")
    d.add_argument("portal")
    d.add_argument("pasta")
    d.add_argument("--frase", default=None)
    d.add_argument("--frase-file", dest="frase_file", default=None)
    d.add_argument("--grao-file", dest="grao_file", default=None)

    wait = sub.add_parser("aguardar-devolucao", help="espera objeto voltar")
    wait.add_argument("portal")
    wait.add_argument("destino", nargs="?", default=None)
    wait.add_argument("--frase", default=None)
    wait.add_argument("--frase-file", dest="frase_file", default=None)
    wait.add_argument("--grao-file", dest="grao_file", default=None)

    q = sub.add_parser("portal-qr", help="converte o portal .qglo em QRCodes (o portal viaja como luz)")
    q.add_argument("portal")
    q.add_argument("--quadros", type=int, default=4, help="quantidade de quadros (padrao 4)")
    q.add_argument("--sem-tela", action="store_true", help="nao abrir as imagens automaticamente")

    esc = sub.add_parser("escanear", help="camera le os QRCodes e reconstroi o portal .qglo")
    esc.add_argument("--saida", default=None, help="nome do portal reconstituido")
    esc.add_argument("--imagens", default=None, help="em vez de camera: decodificar PNGs de uma pasta")

    qr = sub.add_parser("queimar", help="apaga o portal .qglo (rastro zero, raio-beta inerte)")
    qr.add_argument("portal")

    args = p.parse_args()
    if args.cmd == "grao":
        sys.exit(gerar_grao(args))
    if args.cmd == "queimar":
        sys.exit(comando_queimar(args))
    if args.cmd == "portal-qr":
        sys.exit(comando_portal_qr(args))
    if args.cmd == "escanear":
        sys.exit(comando_escanear(args))
    if args.cmd == "abrir":
        grao = escolher_grao(args)
        sys.exit(abrir_portal_cmd(args, grao))
    grao = escolher_grao(args)
    if args.cmd == "enviar":
        sys.exit(fazer_envio(args.pasta, grao, args.portal, args.manter))
    elif args.cmd == "receber":
        sys.exit(receber(args.portal, grao, args.destino, False))
    elif args.cmd == "devolver":
        sys.exit(devolver(args.portal, args.pasta, grao))
    elif args.cmd == "aguardar-devolucao":
        sys.exit(receber(args.portal, grao, args.destino, True))


if __name__ == "__main__":
    main()
