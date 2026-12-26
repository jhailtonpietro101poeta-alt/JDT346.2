# JUDITE IA — Do terminal ao APK (Projeto JDT346)

Guia completo, em ordem, para levar a JUDITE do seu computador Windows até um app instalado no seu celular Android.

> **O que já foi testado:** os arquivos deste projeto (servidor, segurança, limites e a tela de chat, inclusive num celular simulado, em modo claro e escuro). **O que não deu para testar aqui:** as etapas que acontecem em sites de terceiros (GitHub, Render, PWABuilder) e a instalação no seu aparelho. Elas seguem a documentação atual de cada serviço, mas os nomes de botões e menus podem mudar um pouco. Se algo não bater com o que você vê na tela, me mande um print.

---

## 0. Visão geral

```
 CELULAR (o APK)                 NUVEM (Render)                      CLAUDE
┌──────────────────┐  internet  ┌───────────────────────┐   API    ┌──────────┐
│ Tela de chat     │ ─────────► │ servidor.py           │ ───────► │ modelo   │
│ Guarda o         │ ◄───────── │ judite_ia.py          │ ◄─────── │ (cérebro)│
│ histórico        │            │ Guarda a CHAVE da API │          └──────────┘
└──────────────────┘            └───────────────────────┘
```

**Por que assim?** A chave da API é como o cartão de crédito da JUDITE. Se ela ficasse dentro do APK, qualquer pessoa com o arquivo conseguiria extraí-la e gastar seus créditos. Por isso o app só mostra a tela, e quem conversa com o Claude é o servidor, que guarda a chave em segredo.

**O tipo de APK que vamos gerar:** um app "casca" (chamado TWA) que abre o seu site em tela cheia, sem barra de navegador. Vantagem: quando você melhora a JUDITE no servidor, o app se atualiza sozinho, sem gerar um APK novo.

| Etapa | O que você faz | Tempo aproximado |
|---|---|---|
| 1 | Preparar a pasta do projeto | 5 min |
| 2 | Rodar no PC | 20 min |
| 3 | Personalizar a JUDITE | 15 min |
| 4 | Enviar o projeto para o GitHub | 25 min |
| 5 | Colocar online no Render | 25 min |
| 6 | Testar no celular (já como app) | 10 min |
| 7 | Gerar o APK | 20 min |
| 8 | Instalar o APK no celular | 10 min |
| 9 | Tirar a barra do navegador do app | 15 min |
| 10 | Como atualizar depois | — |

**Custos:** GitHub, Render (plano gratuito), PWABuilder e a instalação do APK são gratuitos. O único custo é o uso da API do Claude, que você paga com créditos comprados no Console (o mínimo é um valor baixo, e para testar sobra bastante).

### Checklist antes de começar

- [ ] PC com Windows 10 ou 11 e internet
- [ ] Celular Android
- [ ] Python instalado (você já fez)
- [ ] Conta no Console da Anthropic com créditos e uma chave de API (`sk-ant-...`), criada em *Settings → API keys* em platform.claude.com
- [ ] Um e-mail para criar a conta no GitHub

---

## 1. Preparar a pasta do projeto

1. Baixe o arquivo `judite-jdt346.zip`.
2. Clique com o botão direito no zip → **Extrair tudo…**. Na caixa do destino, apague o que estiver escrito e digite `C:\JDT346` (o Windows cria a pasta). Confirme com **Extrair**.
3. Se você já tinha uma pasta `C:\JDT346` com o `judite_ia.py` antigo, os arquivos novos substituem os antigos. Se você editou o prompt do arquivo antigo, guarde o texto dele antes.

Estrutura final:

```
C:\JDT346
├── judite_ia.py            ← o "cérebro" da JUDITE (versão 0.2.0)
├── servidor.py             ← coloca a JUDITE na internet
├── requirements.txt        ← lista de bibliotecas
├── .gitignore              ← lista do que NÃO vai para o GitHub
├── GUIA_JUDITE_APK.md      ← este guia
└── publico\                ← tudo que o celular enxerga
    ├── index.html          ← a tela de chat
    ├── manifest.json       ← "carteira de identidade" do app (nome, ícone, cores)
    ├── sw.js               ← permite o app abrir mesmo sem internet
    ├── icons\              ← ícones (192, 512 e maskable)
    └── .well-known\
        └── assetlinks.json ← usado na Etapa 9
```

---

## 2. Rodar no PC

### 2.1 Abrir o PowerShell na pasta

Abra `C:\JDT346` no Explorador de Arquivos, clique na **barra de endereço**, digite `powershell` e aperte Enter.

### 2.2 Criar o ambiente e instalar as bibliotecas

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

- O `venv` é uma "caixinha" só do projeto, para não bagunçar o Python do PC.
- A linha do `Set-ExecutionPolicy` libera a ativação **apenas nesta janela**. Sem ela, o Windows costuma bloquear com "a execução de scripts foi desabilitada neste sistema".
- Se der certo, o começo da linha do terminal passa a mostrar `(.venv)`.
- Se `python` não for reconhecido, troque por `py`.

### 2.3 Primeiro teste (modo de teste, sem gastar nada)

```powershell
python servidor.py
```

Abra **http://localhost:5000** no navegador. Você verá a tela da JUDITE. Ela ainda só repete o que você escreve (`[modo teste]`), o que mostra que a estrutura funciona. Para parar o servidor, volte ao PowerShell e aperte **Ctrl + C**.

### 2.4 Teste de verdade, com o Claude

Ainda no mesmo PowerShell:

```powershell
$env:ANTHROPIC_API_KEY="sk-ant-cole-sua-chave-aqui"
$env:JUDITE_TOKEN="invente-um-codigo-longo-aqui"
python servidor.py
```

- `JUDITE_TOKEN` é o **código de acesso** da sua JUDITE. Invente um longo e difícil (por exemplo, quatro palavras aleatórias e alguns números). Quem souber o endereço do servidor **e** esse código pode usar seus créditos, então trate como senha.
- Abra http://localhost:5000, escreva algo e, quando a tela pedir o **código de acesso**, digite o mesmo `JUDITE_TOKEN`. Ele fica salvo só neste aparelho.

✅ **Ponto de verificação:** pergunte "Quem descobriu o Brasil?". Se ela responder com naturalidade (e não com `[modo teste]`), o cérebro está ligado.

### 2.5 (Opcional) Testar do celular na mesma rede Wi-Fi

1. No PowerShell do PC (em outra janela), rode `ipconfig` e anote o **Endereço IPv4** (algo como `192.168.0.15`).
2. No celular, conectado ao mesmo Wi-Fi, abra `http://192.168.0.15:5000`.
3. Se o Windows perguntar sobre o Firewall, permita em **redes privadas**.

Isso serve só para testar o chat. Para instalar como app é preciso endereço seguro (https), que vem na Etapa 5.

---

## 3. Personalizar a JUDITE

Abra `judite_ia.py` no Bloco de Notas ou, melhor, no **VS Code** (code.visualstudio.com).

**A personalidade** fica em `PROMPT_SISTEMA_PADRAO`, no começo do arquivo. É o texto que diz à JUDITE quem ela é. Alguns ajustes que valem a pena:

- O **seu nome** e como você gosta de ser chamado(a).
- O **tom**: mais formal para o trabalho, mais leve para conversas.
- **Limites**: o que ela não deve fazer ou dizer.
- Contexto de **estudos**: matérias, nível, provas que você vai fazer.

A versão que vem no projeto já cobre trabalho, estudos e companhia, e pede que ela lembre que é uma IA e incentive o contato com pessoas de verdade. Mantenha essa parte.

**O modelo:** o padrão é `claude-sonnet-5`. Você pode trocar sem mexer no código, criando a variável `JUDITE_MODELO` (no PC com `$env:JUDITE_MODELO="..."`, e no Render na Etapa 5). Modelos menores, como `claude-haiku-4-5-20251001`, costumam ser mais rápidos e baratos. Modelos maiores, como `claude-opus-5`, são mais capazes e mais caros. Confira os preços atuais na documentação da Anthropic antes de escolher.

Depois de qualquer mudança: **Ctrl + C** no terminal e `python servidor.py` de novo para testar.

---

## 4. Enviar o projeto para o GitHub

O Render pega o seu código do GitHub. Você só precisa fazer o cadastro e o envio uma vez.

### 4.1 Instalar o Git

Baixe em **git-scm.com/download/win** e instale deixando tudo no padrão (Next, Next…). Depois **feche e abra o PowerShell** e confira:

```powershell
git --version
```

### 4.2 Criar a conta e o repositório

1. Crie uma conta em **github.com** (é gratuita).
2. Clique no **+** (canto superior direito) → **New repository**.
3. Nome: `judite-jdt346`.
4. Marque **Private** (privado).
5. **Não** marque nenhuma opção de README, `.gitignore` ou licença (o repositório precisa nascer vazio).
6. Clique em **Create repository**.

### 4.3 Dizer ao Git quem você é (uma vez só)

```powershell
git config --global user.name "Seu Nome"
git config --global user.email "seu-email@exemplo.com"
```

### 4.4 Enviar os arquivos

No PowerShell, dentro de `C:\JDT346`:

```powershell
git init
git add .
git status
```

⚠️ **Confira a lista do `git status`.** Devem aparecer `judite_ia.py`, `servidor.py`, `requirements.txt`, `.gitignore`, o guia e a pasta `publico`. **Não** devem aparecer `.venv`, `.env`, chaves nem arquivos `.keystore`. O `.gitignore` já cuida disso, mas confira.

Se estiver certo:

```powershell
git commit -m "JUDITE IA - primeira versão"
git branch -M main
git remote add origin https://github.com/SEU-USUARIO/judite-jdt346.git
git push -u origin main
```

Troque `SEU-USUARIO` pelo seu nome de usuário no GitHub. Uma janela do navegador vai abrir para você entrar na conta e autorizar. Depois, atualize a página do repositório no GitHub: os arquivos devem aparecer lá.

> **Regra de ouro:** a chave da API (`sk-ant-...`) nunca entra em arquivo nenhum do projeto. Ela só vai para as *variáveis de ambiente* do Render. Se um dia ela vazar, apague-a em *Settings → API keys* no Console e crie outra.

---

## 5. Colocar online no Render

### 5.1 Conta

1. Acesse **render.com** → **Get Started**.
2. Entre com o **GitHub** e autorize o acesso. Se puder escolher, dê acesso só ao repositório `judite-jdt346`.

### 5.2 Criar o serviço

1. Clique em **New +** → **Web Service**.
2. Escolha o repositório `judite-jdt346` e conecte.
3. Preencha:

| Campo | Valor |
|---|---|
| Name | `judite-jdt346` (vira o endereço `https://judite-jdt346.onrender.com`; se o nome estiver ocupado, escolha outro) |
| Language / Runtime | **Python 3** |
| Branch | `main` |
| Region | a mais próxima do Brasil que estiver disponível |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `gunicorn servidor:app --workers 1 --threads 4 --timeout 120` |
| Instance Type | **Free** |

### 5.3 Variáveis de ambiente (o cofre da JUDITE)

Na mesma tela (ou depois, em **Environment**), adicione:

| Nome | Valor |
|---|---|
| `ANTHROPIC_API_KEY` | sua chave `sk-ant-...` (Claude, pago) |
| `JUDITE_TOKEN` | o código de acesso que você inventou |
| `TZ` | `America/Sao_Paulo` (para a hora certa no comando `/hora`) |

**Sem crédito para o Claude ainda?** Existem três alternativas gratuitas, sem cartão de crédito. Use **uma só** delas (defina apenas uma variável, além do `JUDITE_TOKEN`):

| Opção | Variável | Onde criar a chave | Observação |
|---|---|---|---|
| **Groq** | `GROQ_API_KEY` | console.groq.com | Respostas bem rápidas; roda modelos Llama |
| **Gemini** | `GEMINI_API_KEY` | aistudio.google.com (menu **Get API key**) | Boa qualidade; contexto grande |
| **OpenRouter** | `OPENROUTER_API_KEY` | openrouter.ai/keys | Reúne vários modelos gratuitos |

A JUDITE detecta sozinha qual está disponível, nesta ordem de preferência: **Claude → Groq → Gemini → OpenRouter → Ollama → modo de teste**. Se você configurar mais de uma, a de maior prioridade é usada.

Os planos gratuitos têm um limite de mensagens por dia (ou por minuto) definido pelo provedor — se for atingido, a JUDITE avisa na hora, sem travar. A qualidade das respostas é boa nas três, mas o Claude tende a ser mais preciso.

**Se uma delas der erro de acesso bloqueado (Cloudflare) ou de chave inválida que não se resolve**, é normal — são serviços gratuitos de terceiros, e cada um tem suas próprias instabilidades ocasionais. Nesse caso, tente outra da lista.

Opcionais: `JUDITE_MODELO` (modelo do Claude), `GROQ_MODELO` (padrão `llama-3.3-70b-versatile`), `GEMINI_MODELO` (padrão `gemini-2.5-flash-lite`), `OPENROUTER_MODELO` (padrão `openrouter/free`, que escolhe sozinho um modelo gratuito disponível), `JUDITE_LIMITE_DIA` (padrão 300 mensagens por dia) e `JUDITE_LIMITE_MINUTO` (padrão 20).

### 5.4 Publicar

Clique em **Create Web Service** e acompanhe a aba **Logs**. A primeira publicação leva alguns minutos. Quando aparecer que o serviço está no ar (*live*), ele terá o endereço `https://SEU-NOME.onrender.com`.

### 5.5 Conferir

1. Abra `https://SEU-NOME.onrender.com/saude`. Deve aparecer algo como `{"modo":"claude","nome":"JUDITE IA",...}`.
   - Se aparecer `"modo":"teste"`, a `ANTHROPIC_API_KEY` não foi lida. Confira o nome da variável (sem espaços) e reinicie o serviço.
2. Abra `https://SEU-NOME.onrender.com`, digite o código de acesso e converse.

### 5.6 O que esperar do plano gratuito

- O serviço **dorme após 15 minutos sem uso**. A primeira mensagem depois disso demora cerca de 30 a 60 segundos, e a tela avisa "Acordando o servidor…". Depois fica rápido.
- O plano gratuito não tem disco permanente. Não tem problema: o histórico das conversas fica **no seu celular**, não no servidor.
- Se a demora incomodar, os planos pagos do Render mantêm o serviço sempre ligado.

---

## 6. Testar no celular (já funciona como app)

Antes de gerar o APK, veja a JUDITE funcionando no celular:

1. No **Chrome** do Android, abra `https://SEU-NOME.onrender.com`.
2. Digite o código de acesso e converse.
3. Toque no menu **⋮** → **Instalar app** (ou **Adicionar à tela inicial**).
4. O ícone roxo com o "J" aparece na tela inicial e abre em tela cheia.

✅ **Ponto de verificação:** se isso funcionou, as próximas etapas vão dar certo, porque o APK é essa mesma tela empacotada.

---

## 7. Gerar o APK com o PWABuilder

O **PWABuilder** (pwabuilder.com) é uma ferramenta gratuita que transforma um site com `manifest.json` em pacote Android.

1. Acesse **pwabuilder.com**, cole `https://SEU-NOME.onrender.com` e clique em **Start**. (Se o servidor estiver dormindo, abra o site antes para acordá-lo.)
2. Espere o relatório. Ele avalia *Manifest*, *Service Worker* e *Security*. O projeto já foi feito para passar nesses itens. Sugestões opcionais (como capturas de tela) podem ser ignoradas.
3. Clique em **Package for Stores** → **Android**.
4. Preencha as opções:

| Campo | Valor |
|---|---|
| Package ID | `br.com.jdt346.judite` (só minúsculas, números e pontos; é o "RG" do app e não muda depois) |
| App name | `JUDITE IA` (**sem ponto no final**: nomes terminando em ponto já causaram erro na geração do pacote) |
| Launcher name | `JUDITE` |
| App version | `1.0.0.0` e Version code `1` |
| Signing key | **Create new** (padrão) |

   Deixe o restante no padrão.
5. Clique em **Generate** e baixe o `.zip`.
6. Extraia. Dentro dele você deve encontrar, com nomes parecidos com estes:
   - `app-release-signed.apk` → **o seu APK**
   - `.aab` → formato da Play Store (não precisa agora)
   - `signing.keystore` e `signing-key-info.txt` → **a chave de assinatura e a senha dela**
   - `assetlinks.json` → usado na Etapa 9

### ⚠️ Guarde a chave de assinatura

`signing.keystore` e `signing-key-info.txt` provam que o app é seu. Sem eles, você não consegue lançar atualizações que substituam o app instalado. Faça uma cópia em um lugar seguro (pen drive, gerenciador de senhas) e **não** coloque em `C:\JDT346`, para não ir parar no GitHub.

---

## 8. Instalar o APK no celular

1. **Envie o APK para o celular:** cabo USB (copie para a pasta *Downloads*), Google Drive, e-mail ou Telegram.
2. No celular, abra o arquivo pelo app **Arquivos** (ou pelo Drive/Chrome, conforme o caso).
3. O Android vai avisar que aquele app não pode instalar apps desconhecidos. Toque em **Configurações** e ative **Permitir desta fonte**. Volte e toque em **Instalar**.
4. O **Google Play Protect** pode mostrar um aviso de app não reconhecido. Isso é comum em apps de fora da Play Store. Escolha **Mais detalhes → Instalar mesmo assim**, já que o app é seu.
5. Abra o ícone **JUDITE**. Na primeira vez ela pode pedir o código de acesso de novo.

Os nomes das telas variam por marca (Samsung, Xiaomi, Motorola…), mas o caminho é o mesmo.

---

## 9. Tirar a barra do navegador do app

Se o app abriu com uma barra de endereço no topo, é porque o Android ainda não confirmou que o site é seu. Isso se resolve com o arquivo `assetlinks.json`.

1. Abra o `assetlinks.json` que veio no zip do PWABuilder (com o Bloco de Notas) e copie **todo o conteúdo**.
2. Abra `C:\JDT346\publico\.well-known\assetlinks.json` (hoje contém só `[]`), apague o conteúdo e cole o que você copiou. Salve.
3. Envie a mudança:

   ```powershell
   cd C:\JDT346
   git add .
   git commit -m "Adiciona assetlinks"
   git push
   ```
4. Espere o Render publicar de novo e confira se o endereço `https://SEU-NOME.onrender.com/.well-known/assetlinks.json` mostra o conteúdo.
5. No celular, **feche o app por completo** e abra de novo. Se a barra continuar, desinstale e reinstale o APK. O Android às vezes leva um tempo para verificar.

**Se o zip não trouxe o arquivo**, o formato é este (troque a impressão digital SHA-256 pela da sua chave, que aparece no `signing-key-info.txt` ou é obtida com `keytool -list -v -keystore signing.keystore`):

```json
[
  {
    "relation": ["delegate_permission/common.handle_all_urls"],
    "target": {
      "namespace": "android_app",
      "package_name": "br.com.jdt346.judite",
      "sha256_cert_fingerprints": ["AA:BB:CC:...:FF"]
    }
  }
]
```

---

## 10. Como atualizar depois

Mudou o prompt, a tela ou o servidor? É só:

```powershell
cd C:\JDT346
git add .
git commit -m "descreva a mudança"
git push
```

O Render publica a nova versão sozinho, e o app já abre atualizado. **Você só precisa gerar um APK novo** se mudar o nome, o ícone ou o Package ID do app. Nesse caso, use **a mesma chave de assinatura** e aumente o *Version code*.

---

## Segurança, custos e privacidade

- **Chave da API:** só existe nas variáveis do Render (e no seu PC durante testes). Nunca em código, GitHub, mensagens ou prints.
- **Código de acesso:** para trocar, altere `JUDITE_TOKEN` no Render (*Environment*) e republique. O código antigo deixa de valer e o app vai pedir o novo (toque em **Acesso** para digitá-lo).
- **Limites embutidos:** 20 mensagens por minuto e 300 por dia (ajustáveis). Servem de freio caso alguém descubra o endereço.
- **Gasto:** acompanhe o consumo no Console e, se houver a opção de definir um limite mensal de gasto, use-a.
- **Privacidade:** o histórico fica no celular. A cada mensagem, o app envia o texto e as últimas 30 mensagens ao servidor, que as repassa à API do Claude para gerar a resposta. O servidor não grava o conteúdo das conversas. Como a JUDITE também será companhia, use bloqueio de tela no celular: quem abrir o app vê as conversas.

---

## Alternativa gratuita: rodar sem a API do Claude (com o Ollama)

Se você não puder comprar créditos e o crédito grátis de US$ 5 (resgatado com verificação de telefone, em *Settings → Billing* no Console) não estiver disponível, a JUDITE pode usar um modelo de IA que roda **de graça, no seu próprio notebook**, pelo programa **Ollama**. A resposta é mais simples que a do Claude, mas já funciona de verdade, sem custo.

1. Baixe e instale o Ollama em **ollama.com** (Windows).
2. Abra o PowerShell (em qualquer pasta) e baixe um modelo pequeno, que roda até em notebooks com pouca memória:
   ```powershell
   ollama pull llama3.2:1b
   ```
   Se seu notebook tiver pouquíssima RAM (4 GB ou menos), tente um ainda mais leve: `ollama pull qwen2.5:0.5b`.
3. Deixe essa janela aberta (o Ollama fica escutando em segundo plano) e abra **outra** janela do PowerShell, na pasta `C:\JDT346`.
4. Rode o servidor **sem** definir `ANTHROPIC_API_KEY`:
   ```powershell
   $env:JUDITE_TOKEN="invente-uma-senha-aqui"
   python servidor.py
   ```
   A JUDITE detecta o Ollama automaticamente e mostra `(i) Usando o Ollama, modelo 'llama3.2:1b'...`. Se você tiver baixado outro modelo, avise com `$env:JUDITE_OLLAMA_MODELO="qwen2.5:0.5b"` antes de rodar.
5. Confira em `http://localhost:5000/saude`: deve aparecer `"modo":"ollama"`.

**O que muda ao publicar no Render:** o plano gratuito do Render não tem um notebook seu rodando dentro dele, então o Ollama não existe lá. Essa alternativa serve para testar no seu PC. Para o app funcionar de qualquer lugar (Etapas 5 a 9), a chave da API do Claude é necessária.

**Diferenças a esperar:** respostas mais simples, às vezes em inglês mesmo perguntando em português, e mais lentas se o notebook for fraco. Ainda assim, dá para ver a JUDITE conversando de verdade enquanto você decide sobre os créditos da API.

---

## Problemas comuns

| Sintoma | Causa provável | Como resolver |
|---|---|---|
| `python` não é reconhecido | Python fora do PATH | Use `py` ou reinstale o Python marcando *Add python.exe to PATH* |
| "A execução de scripts foi desabilitada" ao ativar o `.venv` | Política do PowerShell | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` e ative de novo |
| `/saude` mostra `"modo":"teste"` no Render | `ANTHROPIC_API_KEY` ausente ou com nome errado | Corrija em *Environment* e reinicie |
| "Código de acesso inválido" | Código diferente do `JUDITE_TOKEN` | Toque em **Acesso** na tela e digite de novo (diferencia maiúsculas, sem espaços) |
| "A JUDITE não conseguiu responder agora" | Créditos acabaram, chave inválida ou nome de modelo errado | Veja a aba **Logs** no Render e o saldo no Console |
| "Muitas mensagens em pouco tempo" / "limite diário" | Limites do servidor | Aguarde ou aumente `JUDITE_LIMITE_MINUTO` / `JUDITE_LIMITE_DIA` |
| Primeira mensagem demora ~1 minuto | Plano gratuito acordando | Normal; espere |
| Deploy falha no Render (`No module named …`) | Biblioteca faltando ou Start Command errado | Confira o `requirements.txt` e o comando `gunicorn servidor:app …` |
| `git push` recusado | Login ou endereço do repositório errado | Confira a URL com `git remote -v` e faça login de novo |
| PWABuilder dá erro ao gerar | Nome do app terminando em ponto, Package ID inválido, site fora do ar | Ajuste o campo e abra o site antes para acordar o servidor |
| "App não instalado" | Versão anterior assinada com outra chave, ou pouco espaço | Desinstale a versão antiga e instale de novo |
| Barra de endereço no app | Verificação do site pendente | Etapa 9 |
| Sem internet | — | O app abre, mas o chat avisa que está sem conexão |
| "Não consegui falar com o Ollama" | O Ollama não está aberto ou o modelo não foi baixado | Deixe a janela do `ollama run ...` aberta e confira o nome do modelo |

---

## Caminho alternativo: Capacitor + Android Studio

Use apenas se o PWABuilder não funcionar para você. É mais trabalhoso e **não foi testado aqui**. Você precisa do **Node.js LTS** (nodejs.org) e do **Android Studio** (developer.android.com/studio, download grande).

```powershell
cd C:\JDT346
npm init -y
npm install @capacitor/core @capacitor/cli @capacitor/android
npx cap init "JUDITE IA" br.com.jdt346.judite --web-dir=publico
```

Abra o `capacitor.config.json` criado e faça o app carregar o seu servidor, acrescentando:

```json
"server": { "url": "https://SEU-NOME.onrender.com" }
```

Depois:

```powershell
npx cap add android
npx cap sync android
npx cap open android
```

No Android Studio, espere o Gradle terminar e vá em **Build → Build Bundle(s) / APK(s) → Build APK(s)**. O arquivo de teste fica em `android\app\build\outputs\apk\debug\app-debug.apk`. Para uma versão assinada, use **Build → Generate Signed Bundle / APK**. Acrescente `node_modules/` e `android/` ao `.gitignore` antes de enviar ao GitHub.

### Por que não um app 100% Python (Kivy/Buildozer)?

- O Buildozer, que gera APK a partir de Python, funciona no Linux (no Windows exige WSL ou serviços online), e bibliotecas com partes nativas, como o SDK da Anthropic, costumam dar problema no Android.
- A chave da API ficaria dentro do APK, onde pode ser extraída.

---

## Próximos passos

Com a JUDITE no ar, estas são boas evoluções, nesta ordem:

1. **Respostas em tempo real** (aparecendo palavra por palavra).
2. **Memória de longo prazo:** fatos que ela guarda sobre você entre conversas.
3. **Voz:** ditar pelo microfone do teclado já funciona; falar as respostas dá para adicionar na tela.
4. **Ferramentas:** lembretes, resumos de textos e arquivos, agenda de estudos.
5. **Vários usuários**, com login, caso você queira que outras pessoas usem.
6. **Play Store:** exige o formato `.aab` (o PWABuilder também gera), conta de desenvolvedor e política de privacidade.
