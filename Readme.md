# Chatbot WhatsApp para Barbearia

Aplicacao Flask que automatiza o atendimento de uma barbearia pelo WhatsApp usando Twilio. O bot apresenta servicos, agenda e cancela horarios, controla usuarios e exporta dados para o Google Sheets.

> Este projeto e um ponto de partida para estudo e uso em um ambiente real. Antes de publicar ou operar em producao, revise as credenciais, os numeros de administrador e as regras de privacidade aplicaveis.

## Funcionalidades

- Menu de servicos e precos.
- Agendamento e cancelamento de horarios.
- Persistencia de usuarios, estados de conversa, agendamentos e banimentos no MongoDB.
- Painel administrativo pelo proprio WhatsApp.
- Exportacao de agendamentos, banidos e relatorios para o Google Sheets.
- Controle da janela de atendimento de 24 horas e otimizacao de custos.
- Endpoint Flask para receber webhooks do Twilio.

## Fluxo do bot e telas do WhatsApp

Abaixo estao os principais momentos do fluxo do cliente, organizados na ordem em que o atendimento acontece. Os elementos do painel administrativo e da planilha ficam no final, para manter a narrativa mais natural do uso do bot.

### 1) Boas-vindas

![Welcome do bot](https://i.imgur.com/18noUAv.png)

### 2) Cardapio de servicos

![Cardapio de servicos](https://i.imgur.com/NtIAk5Y.png)

### 3) Escolha do tipo de corte

![Escolha do tipo de corte](https://i.imgur.com/0U68xm8.png)

### 4) Escolha do dia e horario

![Escolha do dia e horario](https://i.imgur.com/bCVudrk.png)

### 5) Confirmacao do agendamento

![Agendamento confirmado](https://i.imgur.com/8zGoCBQ.png)

### 6) Painel administrativo

![Painel administrativo](https://i.imgur.com/LTcURv1.png)

### 7) Planilha de exemplo exportada

![Planilha de exemplo](https://i.imgur.com/rtiWIP4.png)

---

## Visao geral do fluxo

O bot segue um fluxo conversacional simples e objetivo:

1. Cliente entra no atendimento e recebe a mensagem de boas-vindas.
2. Seleciona um servico no cardapio.
3. Se for corte de cabelo, escolhe o tipo de corte.
4. Escolhe o dia da semana e o horario disponivel.
5. Confirma o agendamento e recebe a mensagem final.
6. O administrador pode gerenciar agendamentos, banimentos e exportar dados para a planilha.

---

## Requisitos

- Python 3.10 ou superior.
- Uma conta MongoDB Atlas ou uma instancia MongoDB acessivel pela aplicacao.
- Uma conta Twilio com WhatsApp habilitado, pelo Sandbox ou por um remetente aprovado.
- Uma conta Google Cloud com a Google Sheets API habilitada.
- Um documento Google Sheets compartilhado com a conta de servico usada pela aplicacao.
- Uma URL publica HTTPS para receber o webhook quando o bot for usado fora da sua maquina.

## Instalacao local

### 1. Clone o repositorio

```bash
git clone <https://github.com/imlucsz/whatsapp-automation-Hair-salon.git>
cd whatsapp-automation-Hair-salon
```

### 2. Crie e ative um ambiente virtual

No Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

No macOS ou Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instale as dependencias

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure as variaveis de ambiente

Crie um arquivo `.env` na raiz do projeto. Ele nunca deve ser commitado. Use este modelo:

```dotenv
MONGO_URI=mongodb+srv://usuario:senha@cluster.mongodb.net/?retryWrites=true&w=majority
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=seu_token_da_twilio
GOOGLE_SHEETS_ID=id_da_planilha
GOOGLE_SHEETS_CREDENTIALS_FILE=credentials.json
```

`GOOGLE_SHEETS_CREDENTIALS_FILE` e opcional no codigo e, se omitido, o bot procura `credentials.json` na raiz. Esse arquivo deve ser a chave JSON de uma conta de servico do Google e tambem nao pode ser commitado.

### 5. Prepare o Google Sheets

1. No Google Cloud Console, crie um projeto ou selecione um existente.
2. Ative a **Google Sheets API**.
3. Crie uma conta de servico e gere uma chave no formato JSON.
4. Salve a chave como `credentials.json` ou informe outro caminho em `GOOGLE_SHEETS_CREDENTIALS_FILE`.
5. Compartilhe a planilha indicada por `GOOGLE_SHEETS_ID` com o e-mail da conta de servico, com permissao de editor.

### 6. Configure o MongoDB

Crie um cluster, usuario e senha no MongoDB Atlas (ou use uma instancia local). Em **Network Access**, permita o endereco IP do ambiente que executara a aplicacao. Coloque a string de conexao completa em `MONGO_URI`.

O banco `barbearia` e as colecoes usadas pelo bot sao criados conforme a aplicacao acessa o banco. Alguns indices de agendamento tambem sao criados automaticamente.

## Executando

Com o ambiente virtual ativo e o `.env` configurado:

```bash
python app.py
```

A aplicacao ficara disponivel localmente em `http://127.0.0.1:5000`. A rota `/` aceita `GET` e `POST`, mas o fluxo do WhatsApp usa `POST` enviado pelo Twilio.

Para executar com Gunicorn em um ambiente Linux ou de deploy:

```bash
gunicorn app:app
```

O comando de deploy deste projeto tambem esta definido no `Procfile`.

## Configurando o webhook do Twilio

1. Inicie a aplicacao com uma URL HTTPS publica. Para testes locais, use uma ferramenta de tunelamento como ngrok ou Cloudflare Tunnel.
2. No console da Twilio, abra a configuracao do remetente WhatsApp ou do WhatsApp Sandbox.
3. Em **When a message comes in**, informe a URL publica terminando em `/`.
4. Selecione o metodo `POST` e salve.
5. Envie uma mensagem para o numero configurado e acompanhe os logs da aplicacao.

Exemplo de URL:

```text
https://seu-dominio.example.com/
```

Para uso em producao, utilize HTTPS, valide a assinatura dos webhooks da Twilio e configure logs e monitoramento adequados.

## Administradores

Os numeros autorizados para o painel administrativo estao definidos diretamente em `app.py`. Altere-os para numeros no formato internacional, por exemplo `+5511999999999`, antes de colocar o bot em funcionamento.

O painel oferece exportacao para Sheets, manutencao de agendamentos, banimento de usuarios e relatorios. Operacoes destrutivas devem ser protegidas e testadas antes do uso em producao.

## Estrutura principal

| Arquivo | Responsabilidade |
| --- | --- |
| `app.py` | Inicializacao do Flask, Twilio e roteamento das mensagens |
| `handlers.py` | Regras de cada etapa da conversa |
| `BarbeariaDB.py` | Persistencia e consultas no MongoDB |
| `adminManager.py` | Fluxo do painel administrativo |
| `google_sheets.py` | Integracao e formatacao das planilhas |
| `sheetrender.py` | Preparacao das exportacoes e respostas administrativas |
| `messages.py` | Textos enviados ao cliente |
| `constants.py` | Servicos, precos, horarios e fuso horario |
| `requirements.txt` | Dependencias Python |
| `Procfile` | Comando para plataformas de deploy |

## Deploy

O `Procfile` usa:

```text
web: gunicorn app:app --log-file=-
```

Em qualquer plataforma de hospedagem:

1. Configure o comando de build para instalar `requirements.txt`.
2. Configure todas as variaveis do `.env` como secrets da plataforma.
3. Disponibilize `credentials.json` por secret file ou use `GOOGLE_SHEETS_CREDENTIALS_FILE` apontando para o caminho seguro fornecido pela plataforma.
4. Configure o webhook do Twilio para a URL HTTPS do servico.
5. Confirme que o MongoDB permite conexoes do ambiente de deploy.

Nunca coloque tokens, senhas ou o conteudo de `credentials.json` no README, em commits ou em issues.

## Seguranca antes de publicar

- Nao publique `.env` nem `credentials.json`.
- Revogue e gere novamente qualquer credencial que tenha sido compartilhada ou exposta.
- Restrinja o acesso da conta de servico e do MongoDB ao minimo necessario.
- Remova ou altere os numeros de administrador antes de disponibilizar o projeto.
- Evite dados reais de clientes em exemplos, screenshots e exports.
- Adicione validacao de assinatura Twilio e autenticacao adequada ao painel antes de um uso comercial.

## Licenca

Este projeto esta distribuido sob a [Licenca MIT](LICENSE).

