"""
JUDITE IA — Servidor web (projeto JDT346)
=========================================
Coloca a JUDITE na internet para o app/APK conversar com ela.
A chave da API fica SÓ aqui no servidor (variável de ambiente), nunca dentro do app.

Variáveis de ambiente:
    ANTHROPIC_API_KEY     chave da API (sem ela, roda em modo de teste)
    JUDITE_TOKEN          código de acesso que o app envia (obrigatório com a chave real)
    JUDITE_LIMITE_MINUTO  mensagens por minuto por pessoa (padrão 20)
    JUDITE_LIMITE_DIA     mensagens por dia, no total (padrão 300)
    PORT                  porta local (padrão 5000)
    TZ                    fuso horário do servidor, ex.: America/Sao_Paulo

Rodar no PC:        python servidor.py
Rodar na nuvem:     gunicorn servidor:app --workers 1 --threads 4 --timeout 120
"""

from __future__ import annotations

import hmac
import os
import time
from collections import defaultdict, deque
from datetime import datetime

from flask import Flask, jsonify, request, send_from_directory

from judite_ia import (
    BackendCerebras, BackendEco, BackendGemini, BackendGroq, BackendOllama, BackendOpenRouter,
    ConfigJudite, Judite, criar_backend,
)

app = Flask(__name__, static_folder="publico", static_url_path="")

TOKEN = os.getenv("JUDITE_TOKEN", "")
LIMITE_MINUTO = int(os.getenv("JUDITE_LIMITE_MINUTO", "20"))
LIMITE_DIA = int(os.getenv("JUDITE_LIMITE_DIA", "300"))
MAX_CARACTERES = 4000        # tamanho máximo de uma mensagem nova
MAX_CARACTERES_HIST = 8000   # tamanho máximo de cada mensagem do histórico
MAX_HISTORICO = 30           # quantas mensagens antigas o app pode reenviar

# Sem gravar em disco: quem guarda o histórico é o app (no celular).
config = ConfigJudite(arquivo_memoria=None)
backend = criar_backend(config)
judite = Judite(config, backend)  # aqui só serve para os comandos "/..."

_por_ip: dict[str, deque] = defaultdict(deque)
_dia = {"data": "", "total": 0}


# ---------------------------------------------------------------------------
# Segurança e limites
# ---------------------------------------------------------------------------

def autorizado() -> bool:
    """Confere o código de acesso enviado pelo app."""
    if not TOKEN:
        # Sem código definido, só liberamos backends que não gastam dinheiro
        # (modo de teste ou Ollama, que roda no próprio computador).
        return isinstance(backend, (BackendEco, BackendOllama))
    enviado = request.headers.get("X-Judite-Token", "")
    return hmac.compare_digest(enviado.encode("utf-8"), TOKEN.encode("utf-8"))


def ip_do_cliente() -> str:
    encaminhado = request.headers.get("X-Forwarded-For", "")
    return (encaminhado.split(",")[0].strip() or request.remote_addr or "desconhecido")


def excedeu_limite(ip: str) -> str | None:
    """Devolve um aviso se passou do limite; senão registra a mensagem e devolve None."""
    agora = time.time()
    fila = _por_ip[ip]
    while fila and agora - fila[0] > 60:
        fila.popleft()
    if len(fila) >= LIMITE_MINUTO:
        return "Muitas mensagens em pouco tempo. Aguarde um minuto."

    hoje = time.strftime("%Y-%m-%d")
    if _dia["data"] != hoje:
        _dia["data"], _dia["total"] = hoje, 0
    if _dia["total"] >= LIMITE_DIA:
        return "O limite diário de mensagens foi atingido. Tente amanhã."

    fila.append(agora)
    _dia["total"] += 1
    return None


def historico_valido(bruto) -> list[dict]:
    """Aceita só mensagens bem formadas e começa sempre por uma fala do usuário."""
    if not isinstance(bruto, list):
        return []
    limpo = []
    for item in bruto[-MAX_HISTORICO:]:
        if not isinstance(item, dict):
            continue
        papel, texto = item.get("role"), item.get("content")
        if papel in ("user", "assistant") and isinstance(texto, str) and texto.strip():
            limpo.append({"role": papel, "content": texto[:MAX_CARACTERES_HIST]})
    while limpo and limpo[0]["role"] != "user":
        limpo.pop(0)
    return limpo


# ---------------------------------------------------------------------------
# Rotas
# ---------------------------------------------------------------------------

@app.get("/")
def raiz():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/saude")
def saude():
    if isinstance(backend, BackendEco):
        modo = "teste"
    elif isinstance(backend, BackendOllama):
        modo = "ollama"
    elif isinstance(backend, BackendGemini):
        modo = "gemini"
    elif isinstance(backend, BackendCerebras):
        modo = "cerebras"
    elif isinstance(backend, BackendGroq):
        modo = "groq"
    elif isinstance(backend, BackendOpenRouter):
        modo = "openrouter"
    else:
        modo = "claude"
    return jsonify(ok=True, nome=config.nome, versao=config.versao, modo=modo)


@app.post("/api/conversar")
def conversar():
    if not autorizado():
        return jsonify(erro="Código de acesso inválido."), 401

    dados = request.get_json(silent=True) or {}
    texto = str(dados.get("mensagem", "")).strip()
    if not texto:
        return jsonify(erro="Mensagem vazia."), 400
    if len(texto) > MAX_CARACTERES:
        return jsonify(erro=f"Mensagem longa demais (máximo {MAX_CARACTERES} caracteres)."), 400

    aviso = excedeu_limite(ip_do_cliente())
    if aviso:
        return jsonify(erro=aviso), 429

    # Comandos locais: /ajuda, /sobre, /hora ...
    if texto.startswith("/"):
        nome, _, argumento = texto[1:].partition(" ")
        resultado = judite.ferramentas.executar(nome, argumento)
        if resultado is None:
            resultado = f"Comando desconhecido: /{nome}"
        return jsonify(resposta=resultado, comando=True)

    # Conversa normal com o modelo
    mensagens = historico_valido(dados.get("historico")) + [{"role": "user", "content": texto}]
    prompt = f"{config.prompt_sistema}\nData e hora atuais: {datetime.now():%d/%m/%Y %H:%M}."
    try:
        resposta = backend.responder(prompt, mensagens)
    except Exception:
        app.logger.exception("Falha ao consultar o modelo")  # detalhes ficam só no log do servidor
        return jsonify(erro="A JUDITE não conseguiu responder agora. Tente de novo em instantes."), 502
    return jsonify(resposta=resposta or "(sem resposta)", comando=False)


@app.after_request
def cabecalhos(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    if not request.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-cache"  # o navegador sempre confere se há versão nova
    return resp


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
