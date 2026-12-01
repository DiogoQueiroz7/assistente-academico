# Tutorial - Assistente Acadêmico

Este tutorial mostra como o projeto foi desenvolvido, como configurar o ambiente, como rodar no computador e como publicar no Render.

## 1. Visão geral

O Assistente Acadêmico é um agente que ajuda o estudante a organizar provas, trabalhos e notas. O usuário conversa em linguagem natural e o agente decide qual ferramenta usar.

```mermaid
flowchart LR
    U[Usuário] --> I[Interface Streamlit<br>app.py]
    I --> A[Agente LangChain<br>agente.py]
    A <--> L[LLM no Groq<br>gpt-oss-20b]
    A --> F[Ferramentas<br>ferramentas.py]
    F --> D[(CSV<br>data/)]
```

Fluxo de uma pergunta:

1. O usuário escreve no chat do Streamlit.
2. O `app.py` chama a função `responder()` do `agente.py`.
3. O agente manda a pergunta para o LLM junto com as instruções e a lista de ferramentas.
4. O LLM escolhe a ferramenta (por exemplo `cadastrar_atividade`) e os parâmetros.
5. A ferramenta roda em Python, lê ou grava o CSV e devolve um texto com o resultado.
6. O LLM usa esse resultado para escrever a resposta final, que aparece na tela.

## 2. Preparando o ambiente

Programas necessários:

- Python 3.13 (https://www.python.org/downloads/). No Windows, marcar a opção "Add python.exe to PATH" na instalação.
- Git (https://git-scm.com/)
- VS Code (opcional)

Baixar o projeto:

```bash
git clone https://github.com/DiogoQueiroz7/assistente-academico.git
cd assistente-academico
```

Criar e ativar o ambiente virtual:

```bash
python -m venv .venv
```

- Windows (PowerShell): `.venv\Scripts\Activate.ps1`
- Linux ou Mac: `source .venv/bin/activate`

Se o PowerShell bloquear o script de ativação, rodar uma vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e tentar de novo.

Instalar as dependências:

```bash
pip install -r requirements.txt
```

O `requirements.txt` tem:

| Pacote | Para que serve |
|---|---|
| `langchain`, `langchain-core`, `langgraph` | criação do agente, ferramentas e memória |
| `langchain-groq` | conexão com o LLM no Groq |
| `pydantic` | modelos de dados das ferramentas |
| `python-dotenv` | ler a chave do arquivo `.env` |
| `streamlit` | interface gráfica |
| `tzdata` | fuso horário (America/Campo_Grande) no Windows |

## 3. Chave do Groq

O agente usa o modelo `openai/gpt-oss-20b`, que roda de graça no Groq e sabe chamar ferramentas.

1. Criar uma conta em https://console.groq.com.
2. Em **API Keys**, clicar em **Create API Key** e copiar a chave.
3. Na pasta do projeto, criar o arquivo `.env` (pode copiar o `.env.example`):

```
GROQ_API_KEY=sua_chave
```

O `.env` está no `.gitignore`, então a chave não vai para o GitHub.

Opcionalmente, dá para trocar o modelo pela variável `GROQ_MODEL` (por exemplo `GROQ_MODEL=openai/gpt-oss-120b`). Sem ela, o agente usa o `openai/gpt-oss-20b`.

Limites do plano gratuito, por modelo: 8 mil tokens por minuto e 200 mil tokens por dia. Cada pergunta gasta em média de 3 a 6 mil tokens. Se o limite por minuto estourar, o agente espera alguns segundos e tenta de novo sozinho (`max_retries=5`).

## 4. Etapas do desenvolvimento

### 4.1 Modelos de dados (`modelos.py`)

Os modelos Pydantic definem os dados que o LLM precisa mandar para as ferramentas. O `Field(description=...)` explica cada campo para o LLM, e o tipo `date` faz a data chegar na ferramenta já convertida.

```python
class Nota(BaseModel):
    disciplina: str = Field(description="Nome da disciplina")
    avaliacao: str = Field(description="Nome da avaliação, por exemplo: Prova 1, Trabalho final")
    nota: float = Field(description="Nota de 0 a 10")
    peso: float = Field(default=1, description="Peso da avaliação na média (maior que zero)")
```

O limite de 0 a 10 da nota é conferido dentro da ferramenta `registrar_nota` (veja a seção 7).

### 4.2 Ferramentas (`ferramentas.py`)

Cada ferramenta é uma função Python com o decorador `@tool`. A docstring é a descrição que o LLM lê para decidir quando usar a ferramenta.

```python
@tool
def concluir_atividade(codigo: int) -> str:
    """Marca uma atividade como concluída (entregue ou já feita), pelo código dela."""
    print("@tool: concluir_atividade")

    linhas = ler_csv(ARQUIVO_ATIVIDADES)

    for linha in linhas:
        if linha["codigo"] == str(codigo):
            linha["concluida"] = "sim"
            gravar_csv(ARQUIVO_ATIVIDADES, linhas)
            return f"Atividade {codigo} ({linha['descricao']}) marcada como concluída."

    return f"Atividade {codigo} não encontrada."
```

Ferramentas criadas:

| Ferramenta | O que faz | Erros tratados |
|---|---|---|
| `cadastrar_atividade` | cadastra prova, trabalho, lista etc. | data que já passou |
| `listar_atividades` | lista pendentes e atrasadas, com os dias que faltam | nenhuma atividade no período |
| `concluir_atividade` | marca como concluída | código que não existe |
| `alterar_data_atividade` | muda a data | código que não existe, data que já passou |
| `registrar_nota` | registra ou atualiza a nota de uma avaliação | nota fora de 0 a 10, peso zero |
| `calcular_media` | média ponderada e nota necessária na próxima avaliação | disciplina sem notas, média impossível de alcançar |

Decisões importantes:

- As contas (média e nota necessária) são feitas em Python, na ferramenta, e não pelo LLM. Assim o resultado é sempre o mesmo e não tem erro de conta.
- Quando dá erro, a ferramenta não quebra: devolve uma mensagem (por exemplo "Atividade 99 não encontrada.") e o agente explica para o usuário.
- Na consulta, a disciplina pode ser só parte do nome e não importa maiúscula ou minúscula: "apis" encontra "APIs e Microsserviços".
- Os dados ficam em CSV na pasta `data`. Na primeira vez, `atividades.csv` e `notas.csv` são criados a partir dos arquivos de exemplo.
- A data de hoje usa o fuso de Mato Grosso do Sul, para não depender do horário do servidor.

### 4.3 Agente (`agente.py`)

O agente junta o LLM, as ferramentas, as instruções e a memória:

```python
modelo = ChatGroq(
    model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
    temperature=0,
    max_retries=5,
)

agente = create_agent(
    model=modelo,
    tools=ferramentas,
    middleware=[instrucoes_com_data],
    checkpointer=memoria,
)
```

- **Instruções (`SYSTEM_PROMPT`)**: dizem o papel do agente, quando usar cada ferramenta, o que perguntar quando falta informação (por exemplo, a data de uma prova), como tratar erros e o formato das respostas. Também mandam o agente recusar assuntos fora da organização dos estudos.
- **Data de hoje (`@dynamic_prompt`)**: o LLM não sabe que dia é hoje. Por isso, a cada chamada, a função `instrucoes_com_data` acrescenta às instruções a data de hoje e os próximos 14 dias com o dia da semana. É isso que faz o agente entender "sexta que vem" ou "dia 10".
- **Memória (`InMemorySaver`)**: guarda o histórico de cada conversa. O `thread_id` separa as conversas, então cada aba do navegador tem a sua.
- **`responder()`**: envia a pergunta, devolve a resposta e a lista de ferramentas usadas (que aparece embaixo da resposta na interface).
- **Teste pelo terminal**: `python agente.py` abre um chat no terminal (digite `sair` para encerrar).

### 4.4 Interface (`app.py`)

A interface é simples, porque o foco do projeto é o agente:

- `st.chat_input` para o usuário digitar a mensagem;
- as mensagens aparecem com `st.markdown`, com o nome de quem escreveu (Você ou Agente) e, embaixo da resposta, as ferramentas que o agente usou;
- `st.session_state` guarda as mensagens e o código da conversa (`thread_id`) de cada usuário; recarregar a página começa uma conversa nova;
- `st.spinner` enquanto espera a resposta;
- se o agente não iniciar (falta da chave) ou der erro (limite do Groq, internet), a tela mostra a mensagem em vez de quebrar.

O arquivo `.streamlit/config.toml` esconde o botão "Deploy" do próprio Streamlit.

## 5. Executando no computador

Com o ambiente virtual ativado:

```bash
streamlit run app.py
```

O navegador abre em http://localhost:8501. Para parar, CTRL + C no terminal.

Teste pelo terminal, sem interface:

```bash
python agente.py
```

Roteiro de teste:

1. "O que eu tenho para fazer esta semana?" → lista as atividades com código e dias que faltam.
2. "Tenho prova de Banco de Dados na sexta que vem" → cadastra com a data certa.
3. "A prova de Banco de Dados foi adiada para segunda, dia 7" → muda a data.
4. "Já entreguei o trabalho de APIs" → marca como concluída.
5. "Tirei 7 na Prova 1 de Banco de Dados e 9 no trabalho, que vale peso 2" → registra as duas notas.
6. "Quanto preciso tirar na Prova 2 de Banco de Dados se ela tiver peso 3 e a média for 7?" → 5,67.
7. "Tenho um trabalho de Redes" → o agente pergunta a data antes de cadastrar.
8. "Qual a capital da França?" → o agente diz que só ajuda com os estudos.

No terminal onde o Streamlit está rodando aparece `@tool: nome_da_ferramenta` a cada ferramenta chamada.

## 6. Publicando no Render

O repositório tem o arquivo `render.yaml`, que descreve o serviço para o Render:

```yaml
services:
  - type: web
    name: assistente-academico
    runtime: python
    plan: free
    buildCommand: pip install -r requirements.txt
    startCommand: streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
    envVars:
      - key: GROQ_API_KEY
        sync: false
```

- `startCommand`: o Render informa a porta na variável `$PORT` e o serviço precisa aceitar conexões de fora (`0.0.0.0`).
- `sync: false`: o Render pede o valor da chave no painel, então ela não fica no repositório.
- O arquivo `.python-version` fixa o Python 3.13.

Passo a passo:

1. Criar uma conta em https://render.com (dá para entrar com a conta do GitHub).
2. No painel, clicar em **New** > **Blueprint**.
3. Escolher o repositório `assistente-academico`. Dá para conectar o GitHub ou colar o endereço público do repositório em **Public Git Repository**.
4. O Render lê o `render.yaml` e pede o valor de `GROQ_API_KEY`: colar a chave do Groq.
5. Clicar em **Deploy Blueprint** e esperar o build terminar (cerca de 1 minuto).
6. Abrir o endereço que aparece no serviço. O nosso ficou em https://assistente-academico-lm2w.onrender.com (o Render coloca um sufixo quando o nome já está em uso).

Com o GitHub conectado, cada `git push` na branch `main` faz um novo deploy automático. Usando o endereço público, o deploy novo é feito pelo botão **Manual Deploy** do serviço.

Observações do plano gratuito:

- Depois de 15 minutos sem acesso o serviço "dorme". O próximo acesso demora cerca de 1 minuto para abrir.
- O disco não é permanente: a cada deploy ou reinício, as atividades e notas voltam para os dados de exemplo.

## 7. Dificuldades e decisões

| Dificuldade | O que foi feito |
|---|---|
| O LLM não sabe a data de hoje e errava o dia da semana ("sexta que vem", plano de estudos) | a data de hoje e os próximos 14 dias entram nas instruções a cada chamada (`@dynamic_prompt`) |
| Limite de 8 mil tokens por minuto do Groq: a resposta demorava quando o agente fazia muitas chamadas | antes havia uma ferramenta só para a data; com a data nas instruções o agente faz menos chamadas por pergunta. Também foi usado `max_retries=5` |
| O `gpt-oss-120b` às vezes devolvia a resposta duplicada ou com um pedaço embaralhado | nos testes o `gpt-oss-20b` respondeu sem esse problema, então virou o padrão. O 120b continua disponível pela variável `GROQ_MODEL` |
| O agente às vezes respondia "de memória" (por exemplo, dizia que não havia nota sem consultar) | as instruções mandam sempre consultar as ferramentas, mesmo que a pergunta seja parecida com uma anterior |
| Com o limite 0 a 10 no modelo Pydantic, o próprio Groq recusava a chamada com nota 11 e a conversa dava erro | a validação da nota foi para dentro da ferramenta, que devolve uma mensagem que o agente explica ao usuário |
| O LLM pode errar contas | a média e a nota necessária são calculadas em Python, na ferramenta `calcular_media` |

## 8. Problemas comuns

| Problema | Solução |
|---|---|
| "GROQ_API_KEY não encontrada" | criar o arquivo `.env` na pasta do projeto (local) ou conferir a variável no painel do Render |
| Resposta demora ou aparece erro 429 | limite de tokens por minuto do Groq; esperar um pouco e tentar de novo |
| "Rate limit reached ... tokens per day" | acabou a cota diária do modelo; esperar o dia seguinte ou trocar o modelo com `GROQ_MODEL=openai/gpt-oss-120b` (cada modelo tem a sua cota) |
| `streamlit` não é reconhecido | ativar o ambiente virtual antes (`.venv\Scripts\Activate.ps1`) |
| Porta 8501 ocupada | `streamlit run app.py --server.port 8502` |
| No Render, os dados sumiram | normal no plano gratuito: o disco volta ao início a cada reinício |
