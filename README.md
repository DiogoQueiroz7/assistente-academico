# Assistente Acadêmico

Projeto final da disciplina de Agentes Inteligentes - TADS IFMS.

Agente inteligente que ajuda o estudante a organizar a vida acadêmica. Pela conversa, ele cadastra provas e trabalhos, mostra o que está para vencer, marca atividades como concluídas, muda datas, registra notas e calcula a média e a nota que falta para passar.

Integrantes:

- Diogo Queiroz
- Fernando Tinno
- Gabriel Alves
- João Victor Carrenho

Aplicação publicada no Render: https://assistente-academico-lm2w.onrender.com (no plano gratuito a primeira abertura pode demorar cerca de 1 minuto).

O passo a passo do desenvolvimento, da configuração do ambiente, da execução local e do deploy está no [TUTORIAL.md](TUTORIAL.md).

## Tecnologias

- Python 3.13
- LangChain (`create_agent`) com o modelo `openai/gpt-oss-20b` no Groq
- Streamlit para a interface
- Render para a publicação

## Estrutura

| Arquivo | O que tem |
|---|---|
| `agente.py` | configuração do LLM, instruções do agente, memória da conversa e teste pelo terminal |
| `ferramentas.py` | ferramentas (tools) que o agente usa |
| `modelos.py` | modelos Pydantic `Atividade` e `Nota` |
| `app.py` | interface gráfica em Streamlit |
| `data/` | dados de exemplo em CSV |

## Ferramentas do agente

| Ferramenta | O que faz |
|---|---|
| `cadastrar_atividade` | cadastra uma prova, trabalho, lista etc. com a data de entrega |
| `listar_atividades` | lista as atividades pendentes e atrasadas, em ordem de data |
| `concluir_atividade` | marca uma atividade como concluída |
| `alterar_data_atividade` | muda a data de uma atividade (ex.: prova adiada) |
| `registrar_nota` | registra a nota de uma avaliação, com peso |
| `calcular_media` | mostra a média da disciplina e quanto precisa tirar na próxima avaliação |

As atividades e as notas ficam em `data/atividades.csv` e `data/notas.csv`. Na primeira execução esses arquivos são criados a partir dos dados de exemplo (`*_exemplo.csv`).

## Como rodar no computador

Pré-requisitos: Python 3.13 (ou 3.12) e uma chave gratuita do Groq, criada em https://console.groq.com/keys.

1. Baixar o projeto e entrar na pasta:

```bash
git clone https://github.com/DiogoQueiroz7/assistente-academico.git
cd assistente-academico
```

2. Criar e ativar o ambiente virtual:

```bash
python -m venv .venv
```

- Windows (PowerShell): `.venv\Scripts\Activate.ps1`
- Linux ou Mac: `source .venv/bin/activate`

3. Instalar as dependências:

```bash
pip install -r requirements.txt
```

4. Criar o arquivo `.env` (pode copiar o `.env.example`) com a chave do Groq:

```
GROQ_API_KEY=sua_chave
```

5. Abrir a interface:

```bash
streamlit run app.py
```

O navegador abre em http://localhost:8501. Para conversar pelo terminal, sem a interface, use `python agente.py`.

## Exemplos de perguntas

- O que eu tenho para fazer esta semana?
- Tenho prova de Banco de Dados na sexta que vem
- A prova de Banco de Dados foi adiada para segunda, dia 7
- Já entreguei o trabalho de APIs
- Tirei 7 na Prova 1 de Banco de Dados e 9 no trabalho, que vale peso 2
- Quanto preciso tirar na Prova 2 de Banco de Dados se ela tiver peso 3?
- Monte um plano de estudos para a próxima semana
