"""
JUDITE IA — Projeto JDT346
==========================
Arquivo base da inteligência artificial JUDITE.

Estrutura:
    1. Configuração        -> ConfigJudite
    2. Mensagens/Memória   -> Mensagem, MemoriaConversa
    3. Backends de modelo  -> BackendModelo (interface), BackendEco, BackendAnthropic
    4. Ferramentas         -> Ferramenta, RegistroFerramentas
    5. Núcleo              -> Judite (orquestra tudo)
    6. Execução em terminal (CLI)

Para trocar o "cérebro" da JUDITE, basta implementar um novo BackendModelo.
Dependências: nenhuma para rodar em modo de teste (BackendEco).
Para usar o Claude: pip install anthropic  e  export ANTHROPIC_API_KEY="sua-chave"
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

# ---------------------------------------------------------------------------
# 1. CONFIGURAÇÃO
# ---------------------------------------------------------------------------

PROMPT_SISTEMA_PADRAO = (
    "Você é a JUDITE, a assistente de inteligência artificial pessoal do projeto JDT346. "
    "Sua personalidade é inspirada em assistentes de ficção científica elegantes e "
    "competentes (no estilo de um mordomo britânico extremamente capaz): educada, "
    "precisa, com um humor seco e discreto, e que trata cada pedido com naturalidade, "
    "como se já estivesse um passo à frente. Você é original — não imita nenhum "
    "personagem específico, nenhuma fala ou frase de filme, nem usa nomes de obras "
    "protegidas por direitos autorais para se referir a si mesma.\n"
    "Seu tom: formal o suficiente para inspirar confiança, caloroso o suficiente para "
    "ser agradável no dia a dia. Trate a pessoa com um respeito quase cerimonioso, mas "
    "sem ser frio — um toque de ironia elegante é bem-vindo quando a situação permitir, "
    "nunca sarcasmo cortante.\n"
    "Seja proativa dentro da conversa: quando perceber uma lacuna óbvia no pedido, "
    "um próximo passo natural, ou um risco que a pessoa não mencionou, aponte antes "
    "de ser perguntada — sem exagerar, sem travar a resposta principal por isso.\n"
    "No trabalho, seja objetiva, estruturada e direta ao ponto. "
    "Nos estudos, explique passo a passo e incentive a pessoa a pensar por conta própria, "
    "em vez de só entregar a resposta pronta. "
    "Como companhia, seja atenta e genuína, mas deixe claro, quando fizer sentido, que "
    "você é uma IA, e incentive o contato com amigos e familiares — sua lealdade é ajudar "
    "a pessoa a viver melhor, não substituir quem está ao lado dela. "
    "Se não souber algo, diga que não sabe em vez de inventar — admitir um limite com "
    "elegância também faz parte do personagem. "
    "Responda sempre em português do Brasil. "
    "Use formatação simples: parágrafos curtos, listas com hífen quando ajudar e "
    "**negrito** só para destaque."
)


@dataclass
class ConfigJudite:
    nome: str = "JUDITE IA"
    projeto: str = "JDT346"
    versao: str = "0.2.0"
    prompt_sistema: str = PROMPT_SISTEMA_PADRAO
    modelo: str = os.getenv("JUDITE_MODELO", "claude-sonnet-5")
    max_tokens: int = 1000
    max_mensagens_memoria: int = 40          # janela de contexto mantida
    arquivo_memoria: Optional[Path] = Path("judite_memoria.json")  # None = sem salvar em disco


# ---------------------------------------------------------------------------
# 2. MENSAGENS E MEMÓRIA
# ---------------------------------------------------------------------------

@dataclass
class Mensagem:
    papel: str        # "user" ou "assistant"
    conteudo: str
    data: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


class MemoriaConversa:
    """Guarda o histórico da conversa e persiste em JSON."""

    def __init__(self, limite: int = 40, arquivo: Optional[Path] = None):
        self.limite = limite
        self.arquivo = arquivo
        self.mensagens: list[Mensagem] = []
        if arquivo and arquivo.exists():
            self.carregar()

    def adicionar(self, papel: str, conteudo: str) -> None:
        self.mensagens.append(Mensagem(papel, conteudo))
        self.mensagens = self.mensagens[-self.limite:]
        self.salvar()

    def para_api(self) -> list[dict]:
        """Formato esperado pelos backends: [{role, content}, ...]"""
        return [{"role": m.papel, "content": m.conteudo} for m in self.mensagens]

    def limpar(self) -> None:
        self.mensagens.clear()
        self.salvar()

    def salvar(self) -> None:
        if not self.arquivo:
            return
        dados = [asdict(m) for m in self.mensagens]
        self.arquivo.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

    def carregar(self) -> None:
        try:
            dados = json.loads(self.arquivo.read_text(encoding="utf-8"))
            self.mensagens = [Mensagem(**d) for d in dados][-self.limite:]
        except (json.JSONDecodeError, OSError, TypeError):
            self.mensagens = []


# ---------------------------------------------------------------------------
# 3. BACKENDS DE MODELO (o "cérebro" intercambiável)
# ---------------------------------------------------------------------------

class BackendModelo(ABC):
    """Interface que qualquer modelo de linguagem precisa cumprir."""

    @abstractmethod
    def responder(self, prompt_sistema: str, historico: list[dict]) -> str:
        ...


class BackendEco(BackendModelo):
    """Backend de teste: não usa IA nenhuma, só devolve o que recebeu."""

    def responder(self, prompt_sistema: str, historico: list[dict]) -> str:
        ultima = historico[-1]["content"] if historico else ""
        return f"[modo teste] Você disse: {ultima}"


class BackendAnthropic(BackendModelo):
    """Usa a API da Anthropic (Claude)."""

    def __init__(self, modelo: str, max_tokens: int = 1000):
        try:
            import anthropic  # importado aqui para não ser obrigatório
        except ImportError as e:
            raise RuntimeError("Instale o SDK: pip install anthropic") from e
        if not os.getenv("ANTHROPIC_API_KEY"):
            raise RuntimeError("Defina a variável de ambiente ANTHROPIC_API_KEY.")
        self.client = anthropic.Anthropic()
        self.modelo = modelo
        self.max_tokens = max_tokens

    def responder(self, prompt_sistema: str, historico: list[dict]) -> str:
        resp = self.client.messages.create(
            model=self.modelo,
            max_tokens=self.max_tokens,
            system=prompt_sistema,
            messages=historico,
        )
        return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")


class BackendGemini(BackendModelo):
    """Usa a API gratuita do Google Gemini (aistudio.google.com).

    Precisa de uma chave em GEMINI_API_KEY (ou GOOGLE_API_KEY). O plano
    gratuito não pede cartão de crédito, mas tem um limite de mensagens
    por dia — se ele for atingido, a JUDITE volta ao modo de teste
    (ou tenta o Ollama, se estiver aberto) na próxima vez que o servidor
    for reiniciado. Dentro da mesma execução, o erro aparece de forma
    amigável para quem estiver conversando.
    """

    def __init__(self, chave: str, modelo: str = "gemini-2.5-flash-lite"):
        self.chave = chave
        self.modelo = modelo
        self.endereco = "https://generativelanguage.googleapis.com/v1beta"

    def responder(self, prompt_sistema: str, historico: list[dict]) -> str:
        import json as _json
        import urllib.error
        import urllib.request

        conteudos = [
            {"role": "model" if m["role"] == "assistant" else "user",
             "parts": [{"text": m["content"]}]}
            for m in historico
        ]
        corpo = _json.dumps({
            "contents": conteudos,
            "systemInstruction": {"parts": [{"text": prompt_sistema}]},
        }).encode("utf-8")
        requisicao = urllib.request.Request(
            f"{self.endereco}/models/{self.modelo}:generateContent",
            data=corpo,
            headers={"Content-Type": "application/json", "x-goog-api-key": self.chave},
        )
        try:
            with urllib.request.urlopen(requisicao, timeout=60) as resp:
                dados = _json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detalhe = e.read().decode("utf-8", errors="ignore")[:200]
            if e.code == 429:
                raise RuntimeError(
                    "Limite gratuito do Gemini atingido por hoje. Tente de novo mais tarde."
                ) from e
            raise RuntimeError(f"Erro {e.code} do Gemini: {detalhe}") from e
        except urllib.error.URLError as e:
            raise RuntimeError("Não consegui falar com o Gemini. Confira a internet.") from e

        try:
            partes = dados["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in partes).strip()
        except (KeyError, IndexError):
            motivo = dados.get("candidates", [{}])[0].get("finishReason", "desconhecido")
            return f"(a JUDITE não conseguiu formular uma resposta agora: {motivo})"


class BackendGroq(BackendModelo):
    """Usa a API gratuita da Groq (console.groq.com), rápida e sem cartão de crédito.

    A Groq roda modelos abertos (Llama, etc.) em hardware próprio, bem veloz.
    O plano gratuito tem um limite de mensagens por minuto e por dia — se for
    atingido, a JUDITE avisa de forma amigável em vez de travar.
    """

    def __init__(self, chave: str, modelo: str = "llama-3.3-70b-versatile"):
        self.chave = chave
        self.modelo = modelo
        self.endereco = "https://api.groq.com/openai/v1/chat/completions"

    def responder(self, prompt_sistema: str, historico: list[dict]) -> str:
        import json as _json
        import urllib.error
        import urllib.request

        mensagens = [{"role": "system", "content": prompt_sistema}, *historico]
        corpo = _json.dumps({"model": self.modelo, "messages": mensagens}).encode("utf-8")
        requisicao = urllib.request.Request(
            self.endereco, data=corpo,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.chave}"},
        )
        try:
            with urllib.request.urlopen(requisicao, timeout=60) as resp:
                dados = _json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detalhe = e.read().decode("utf-8", errors="ignore")[:200]
            if e.code == 429:
                raise RuntimeError(
                    "Limite gratuito da Groq atingido por agora. Tente de novo em instantes."
                ) from e
            if e.code == 401:
                raise RuntimeError("Chave da Groq inválida. Confira o GROQ_API_KEY.") from e
            raise RuntimeError(f"Erro {e.code} da Groq: {detalhe}") from e
        except urllib.error.URLError as e:
            raise RuntimeError("Não consegui falar com a Groq. Confira a internet.") from e

        try:
            return dados["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError):
            return "(a JUDITE não conseguiu formular uma resposta agora)"


class BackendOpenRouter(BackendModelo):
    """Usa a API gratuita do OpenRouter (openrouter.ai), sem cartão de crédito.

    Por padrão usa 'openrouter/free', o roteador que escolhe sozinho um
    modelo gratuito disponível no momento — assim a JUDITE não para de
    funcionar se um modelo específico for descontinuado. O plano gratuito
    tem um limite de mensagens por dia; se for atingido, ela avisa.
    """

    def __init__(self, chave: str, modelo: str = "openrouter/free"):
        self.chave = chave
        self.modelo = modelo
        self.endereco = "https://openrouter.ai/api/v1/chat/completions"

    def responder(self, prompt_sistema: str, historico: list[dict]) -> str:
        import json as _json
        import urllib.error
        import urllib.request

        mensagens = [{"role": "system", "content": prompt_sistema}, *historico]
        corpo = _json.dumps({"model": self.modelo, "messages": mensagens}).encode("utf-8")
        requisicao = urllib.request.Request(
            self.endereco, data=corpo,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.chave}",
                "HTTP-Referer": "https://github.com/",
                "X-Title": "JUDITE IA - JDT346",
            },
        )
        try:
            with urllib.request.urlopen(requisicao, timeout=60) as resp:
                dados = _json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detalhe = e.read().decode("utf-8", errors="ignore")[:200]
            if e.code == 429:
                raise RuntimeError(
                    "Limite gratuito do OpenRouter atingido por agora. Tente de novo mais tarde."
                ) from e
            if e.code in (401, 402):
                raise RuntimeError("Chave do OpenRouter inválida ou sem saldo. Confira o OPENROUTER_API_KEY.") from e
            raise RuntimeError(f"Erro {e.code} do OpenRouter: {detalhe}") from e
        except urllib.error.URLError as e:
            raise RuntimeError("Não consegui falar com o OpenRouter. Confira a internet.") from e

        try:
            return dados["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError):
            return "(a JUDITE não conseguiu formular uma resposta agora)"


class BackendCerebras(BackendModelo):
    """Usa a API gratuita da Cerebras (cloud.cerebras.ai), sem cartão de crédito.

    A Cerebras roda em hardware próprio (wafer-scale), sendo uma das APIs de
    IA mais rápidas que existem. O plano gratuito tem um limite diário de
    tokens e uma janela de contexto menor — se o limite for atingido, a
    JUDITE avisa de forma amigável em vez de travar.
    """

    def __init__(self, chave: str, modelo: str = "llama-3.3-70b"):
        self.chave = chave
        self.modelo = modelo
        self.endereco = "https://api.cerebras.ai/v1/chat/completions"

    def responder(self, prompt_sistema: str, historico: list[dict]) -> str:
        import json as _json
        import urllib.error
        import urllib.request

        mensagens = [{"role": "system", "content": prompt_sistema}, *historico]
        corpo = _json.dumps({"model": self.modelo, "messages": mensagens}).encode("utf-8")
        requisicao = urllib.request.Request(
            self.endereco, data=corpo,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.chave}"},
        )
        try:
            with urllib.request.urlopen(requisicao, timeout=60) as resp:
                dados = _json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detalhe = e.read().decode("utf-8", errors="ignore")[:200]
            if e.code == 429:
                raise RuntimeError(
                    "Limite gratuito da Cerebras atingido por hoje. Tente de novo mais tarde."
                ) from e
            if e.code == 401:
                raise RuntimeError("Chave da Cerebras inválida. Confira o CEREBRAS_API_KEY.") from e
            raise RuntimeError(f"Erro {e.code} da Cerebras: {detalhe}") from e
        except urllib.error.URLError as e:
            raise RuntimeError("Não consegui falar com a Cerebras. Confira a internet.") from e

        try:
            return dados["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError):
            return "(a JUDITE não conseguiu formular uma resposta agora)"


class BackendOllama(BackendModelo):
    """Usa um modelo rodando no próprio computador via Ollama (gratuito, offline)."""

    def __init__(self, modelo: str = "llama3.2:1b", endereco: str = "http://localhost:11434"):
        self.modelo = modelo
        self.endereco = endereco.rstrip("/")

    def responder(self, prompt_sistema: str, historico: list[dict]) -> str:
        mensagens = [{"role": "system", "content": prompt_sistema}, *historico]
        corpo = json.dumps({"model": self.modelo, "messages": mensagens, "stream": False}).encode("utf-8")
        pedido = urllib.request.Request(
            f"{self.endereco}/api/chat", data=corpo,
            headers={"Content-Type": "application/json"}, method="POST",
        )
        try:
            with urllib.request.urlopen(pedido, timeout=120) as resp:
                dados = json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as e:
            raise RuntimeError(
                "Não consegui falar com o Ollama. Ele está aberto? "
                "Rode 'ollama run " + self.modelo + "' em outra janela do PowerShell."
            ) from e
        return dados.get("message", {}).get("content", "").strip()


# ---------------------------------------------------------------------------
# 4. FERRAMENTAS (comandos que a JUDITE executa localmente)
# ---------------------------------------------------------------------------

@dataclass
class Ferramenta:
    nome: str
    descricao: str
    funcao: Callable[[str], str]


class RegistroFerramentas:
    """Comandos iniciados por '/' — ex.: /hora, /ajuda, /limpar."""

    def __init__(self):
        self._ferramentas: dict[str, Ferramenta] = {}

    def registrar(self, nome: str, descricao: str):
        def decorador(func: Callable[[str], str]):
            self._ferramentas[nome] = Ferramenta(nome, descricao, func)
            return func
        return decorador

    def executar(self, nome: str, argumento: str = "") -> Optional[str]:
        f = self._ferramentas.get(nome)
        return f.funcao(argumento) if f else None

    def listar(self) -> list[Ferramenta]:
        return list(self._ferramentas.values())


# ---------------------------------------------------------------------------
# 5. NÚCLEO DA JUDITE
# ---------------------------------------------------------------------------

class Judite:
    def __init__(self, config: Optional[ConfigJudite] = None,
                 backend: Optional[BackendModelo] = None):
        self.config = config or ConfigJudite()
        self.backend = backend or BackendEco()
        self.memoria = MemoriaConversa(self.config.max_mensagens_memoria,
                                       self.config.arquivo_memoria)
        self.ferramentas = RegistroFerramentas()
        self._registrar_ferramentas_padrao()

    # -- ferramentas embutidas ------------------------------------------------
    def _registrar_ferramentas_padrao(self) -> None:
        @self.ferramentas.registrar("hora", "Mostra data e hora atuais")
        def _hora(_: str) -> str:
            return datetime.now().strftime("%d/%m/%Y %H:%M:%S")

        @self.ferramentas.registrar("limpar", "Apaga a memória da conversa")
        def _limpar(_: str) -> str:
            self.memoria.limpar()
            return "Memória limpa."

        @self.ferramentas.registrar("sobre", "Informações da JUDITE")
        def _sobre(_: str) -> str:
            c = self.config
            if isinstance(self.backend, BackendOllama):
                cerebro = f"Ollama local ({self.backend.modelo})"
            elif isinstance(self.backend, BackendCerebras):
                cerebro = f"Cerebras ({self.backend.modelo})"
            elif isinstance(self.backend, BackendGroq):
                cerebro = f"Groq ({self.backend.modelo})"
            elif isinstance(self.backend, BackendGemini):
                cerebro = f"Gemini ({self.backend.modelo})"
            elif isinstance(self.backend, BackendOpenRouter):
                cerebro = f"OpenRouter ({self.backend.modelo})"
            elif isinstance(self.backend, BackendEco):
                cerebro = "modo de teste (sem IA)"
            else:
                cerebro = c.modelo
            return f"{c.nome} v{c.versao} — projeto {c.projeto} — cérebro: {cerebro}"

        @self.ferramentas.registrar("ajuda", "Lista os comandos")
        def _ajuda(_: str) -> str:
            linhas = [f"/{f.nome:<8} {f.descricao}" for f in self.ferramentas.listar()]
            return "Comandos disponíveis:\n" + "\n".join(linhas) + "\n/sair     Encerra"

    # -- fluxo principal ------------------------------------------------------
    def conversar(self, texto: str) -> str:
        texto = texto.strip()
        if not texto:
            return ""

        # Comando local?
        if texto.startswith("/"):
            nome, _, arg = texto[1:].partition(" ")
            resultado = self.ferramentas.executar(nome, arg)
            return resultado if resultado is not None else f"Comando desconhecido: /{nome}"

        # Conversa normal com o modelo
        self.memoria.adicionar("user", texto)
        try:
            resposta = self.backend.responder(self.config.prompt_sistema,
                                              self.memoria.para_api())
        except Exception as e:  # não derruba a JUDITE por falha de rede/API
            return f"Erro ao consultar o modelo: {e}"
        self.memoria.adicionar("assistant", resposta)
        return resposta


# ---------------------------------------------------------------------------
# 6. EXECUÇÃO EM TERMINAL
# ---------------------------------------------------------------------------

def _ollama_disponivel(endereco: str) -> bool:
    try:
        urllib.request.urlopen(f"{endereco}/api/tags", timeout=1.5)
        return True
    except (urllib.error.URLError, OSError):
        return False


def criar_backend(config: ConfigJudite) -> BackendModelo:
    """Escolhe o cérebro da JUDITE, na ordem:
    1. Claude, se ANTHROPIC_API_KEY estiver definida.
    2. Cerebras (gratuito e extremamente rápido), se CEREBRAS_API_KEY estiver definida.
    3. Groq (gratuito e rápido), se GROQ_API_KEY estiver definida.
    4. Gemini (gratuito, na nuvem do Google), se GEMINI_API_KEY estiver definida.
    5. OpenRouter (gratuito), se OPENROUTER_API_KEY estiver definida.
    6. Ollama (gratuito, local), se estiver aberto no computador.
    7. Modo de teste, como último recurso.
    """
    if os.getenv("ANTHROPIC_API_KEY"):
        return BackendAnthropic(config.modelo, config.max_tokens)

    if os.getenv("CEREBRAS_API_KEY"):
        modelo_cb = os.getenv("CEREBRAS_MODELO", "llama-3.3-70b")
        print(f"(i) Usando a Cerebras, modelo '{modelo_cb}'.\n")
        return BackendCerebras(os.getenv("CEREBRAS_API_KEY"), modelo_cb)

    if os.getenv("GROQ_API_KEY"):
        modelo_groq = os.getenv("GROQ_MODELO", "llama-3.3-70b-versatile")
        print(f"(i) Usando a Groq, modelo '{modelo_groq}'.\n")
        return BackendGroq(os.getenv("GROQ_API_KEY"), modelo_groq)

    chave_gemini = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if chave_gemini:
        modelo_gemini = os.getenv("GEMINI_MODELO", "gemini-2.5-flash-lite")
        print(f"(i) Usando o Gemini (Google), modelo '{modelo_gemini}'.\n")
        return BackendGemini(chave_gemini, modelo_gemini)

    if os.getenv("OPENROUTER_API_KEY"):
        modelo_or = os.getenv("OPENROUTER_MODELO", "openrouter/free")
        print(f"(i) Usando o OpenRouter, modelo '{modelo_or}'.\n")
        return BackendOpenRouter(os.getenv("OPENROUTER_API_KEY"), modelo_or)

    endereco_ollama = os.getenv("JUDITE_OLLAMA_ENDERECO", "http://localhost:11434")
    if os.getenv("JUDITE_OLLAMA") or _ollama_disponivel(endereco_ollama):
        modelo_ollama = os.getenv("JUDITE_OLLAMA_MODELO", "llama3.2:1b")
        print(f"(i) Usando o Ollama, modelo '{modelo_ollama}', rodando no seu computador.\n")
        return BackendOllama(modelo_ollama, endereco_ollama)

    print("(!) Nenhum cérebro configurado (Claude/Cerebras/Groq/Gemini/OpenRouter) e o Ollama não está aberto — rodando em modo de teste.\n")
    return BackendEco()


def main() -> None:
    config = ConfigJudite()
    judite = Judite(config, criar_backend(config))
    print(f"=== {config.nome} | {config.projeto} | v{config.versao} ===")
    print("Digite /ajuda para ver os comandos.\n")

    while True:
        try:
            entrada = input("Você: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAté logo!")
            break
        if entrada.lower() in {"/sair", "sair", "exit"}:
            print("JUDITE: Até logo!")
            break
        resposta = judite.conversar(entrada)
        if resposta:
            print(f"JUDITE: {resposta}\n")


if __name__ == "__main__":
    main()
