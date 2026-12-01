"""
Assistente Acadêmico: agente que ajuda o estudante a organizar
provas, trabalhos e notas.

Para testar pelo terminal: python agente.py
A interface gráfica fica no app.py.
"""

import os
from datetime import timedelta

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.agents.middleware import ModelRequest, dynamic_prompt
from langchain_groq import ChatGroq
from langgraph.checkpoint.memory import InMemorySaver

from ferramentas import (
    alterar_data_atividade,
    cadastrar_atividade,
    calcular_media,
    concluir_atividade,
    formatar_data,
    hoje,
    listar_atividades,
    registrar_nota,
)

# Lê a GROQ_API_KEY do arquivo .env
load_dotenv()

if not os.getenv("GROQ_API_KEY"):
    raise RuntimeError("GROQ_API_KEY não encontrada. Crie o arquivo .env com a sua chave do Groq.")

# LLM do Groq que sabe chamar ferramentas.
# temperature=0 deixa as respostas mais estáveis e max_retries=5 tenta de novo
# quando o plano gratuito do Groq recusa por limite de uso.
modelo = ChatGroq(
    model=os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
    temperature=0,
    max_retries=5,
)

ferramentas = [
    cadastrar_atividade,
    listar_atividades,
    concluir_atividade,
    alterar_data_atividade,
    registrar_nota,
    calcular_media,
]

SYSTEM_PROMPT = """
Você é o Assistente Acadêmico, um agente que ajuda estudantes a organizar
provas, trabalhos e notas. Responda em português, de forma curta e direta.

REGRAS
- Atividades, datas e notas sempre vêm das ferramentas. Não responda de
  memória nem copie uma resposta anterior: chame a ferramenta de novo.
- Use a lista de datas no fim destas instruções para entender "amanhã",
  "sexta", "semana que vem" e o dia da semana de cada data. Nunca invente datas.
- Para cadastrar uma atividade é preciso saber a disciplina e a data. Se faltar
  uma delas, pergunte. Se o usuário disser só o dia (ex.: "dia 10"), use a
  próxima data com esse dia. Se não houver descrição, use o tipo (ex.: "Prova").
  Mande as datas para as ferramentas no formato AAAA-MM-DD.
- Para "esta semana" use dias=7 em listar_atividades. Se o período não for
  dito, use dias=30. Para montar um plano de estudos, liste as atividades antes.
- Para concluir ou mudar a data de uma atividade sem o código, liste as
  atividades para achar o código. Se houver mais de uma parecida, pergunte qual.
- Registre cada nota com registrar_nota. Se o peso não for dito, use peso 1.
- Para qualquer pergunta sobre notas ou média, chame calcular_media, mesmo que
  já tenha respondido algo parecido. Para "quanto preciso tirar", use
  peso_proxima igual ao peso da próxima avaliação (1 se não for dito).
  A média mínima é 6, a não ser que o usuário diga outra.
  Nunca calcule a média por conta própria.
- Se uma ferramenta devolver um erro, explique o problema ao usuário.
- Se o pedido não for sobre provas, trabalhos, prazos, notas ou estudos,
  diga educadamente que você só ajuda com isso.

FORMATO DAS RESPOSTAS
- Datas no formato dd/mm/aaaa, com o dia da semana. Números com vírgula (7,5).
- Ao listar atividades, mostre uma por linha, com o código.
- Não escreva o nome das ferramentas na resposta e não termine perguntando
  se o usuário precisa de mais alguma coisa.
""".strip()


# Antes de cada chamada ao LLM, junta às instruções a data de hoje e dos
# próximos 14 dias (o LLM não sabe que dia é hoje)
@dynamic_prompt
def instrucoes_com_data(request: ModelRequest) -> str:
    datas = [formatar_data(hoje() + timedelta(days=i)) for i in range(15)]
    return SYSTEM_PROMPT + "\n\nHOJE: " + datas[0] + "\nPRÓXIMOS DIAS:\n" + "\n".join(datas[1:])


# Guarda o histórico de cada conversa enquanto o programa estiver aberto
memoria = InMemorySaver()

agente = create_agent(
    model=modelo,
    tools=ferramentas,
    middleware=[instrucoes_com_data],
    checkpointer=memoria,
)


def responder(pergunta, conversa):
    """Manda a pergunta para o agente e devolve a resposta e as ferramentas usadas."""

    # O thread_id separa as conversas: cada uma tem o seu histórico
    resultado = agente.invoke(
        {"messages": [{"role": "user", "content": pergunta}]},
        {"configurable": {"thread_id": conversa}},
    )
    mensagens = resultado["messages"]

    # Volta pelas mensagens até a pergunta, anotando as ferramentas que rodaram
    usadas = []
    for mensagem in reversed(mensagens):
        if mensagem.type == "human":
            break
        if mensagem.type == "tool":
            usadas.insert(0, mensagem.name)

    return mensagens[-1].content, usadas


# Chat pelo terminal, sem a interface
if __name__ == "__main__":
    print("Assistente Acadêmico (digite sair para encerrar)")

    while True:
        pergunta = input("\nVocê: ")
        if pergunta.lower() == "sair":
            break

        try:
            resposta, _ = responder(pergunta, "terminal")
            print("Agente:", resposta)
        except Exception as erro:
            print("Erro:", erro)
