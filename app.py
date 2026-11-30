import uuid

import streamlit as st

st.set_page_config(page_title="Assistente Acadêmico")

# Se faltar a chave do Groq, o agente não sobe: mostra o erro na tela
try:
    from agente import responder
except Exception as erro:
    st.error(f"Não foi possível iniciar o agente: {erro}")
    st.stop()

# Cada aba do navegador tem a sua conversa (recarregar a página começa outra)
if "conversa" not in st.session_state:
    st.session_state.conversa = str(uuid.uuid4())
    st.session_state.mensagens = []


def mostrar(mensagem):
    st.markdown(f"**{mensagem['autor']}:**  \n{mensagem['texto']}")
    if mensagem.get("ferramentas"):
        st.caption("Ferramentas usadas: " + ", ".join(mensagem["ferramentas"]))


st.title("Assistente Acadêmico")

for mensagem in st.session_state.mensagens:
    mostrar(mensagem)

pergunta = st.chat_input("Digite sua mensagem")

if pergunta:
    usuario = {"autor": "Você", "texto": pergunta}
    st.session_state.mensagens.append(usuario)
    mostrar(usuario)

    with st.spinner("Aguarde..."):
        try:
            resposta, ferramentas = responder(pergunta, st.session_state.conversa)
        except Exception as erro:
            resposta, ferramentas = f"Erro ao consultar o agente: {erro}", []

    agente = {"autor": "Agente", "texto": resposta, "ferramentas": ferramentas}
    st.session_state.mensagens.append(agente)
    mostrar(agente)
