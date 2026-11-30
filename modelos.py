from datetime import date

from pydantic import BaseModel, Field


class Atividade(BaseModel):
    disciplina: str = Field(description="Nome da disciplina")
    tipo: str = Field(description="Tipo da atividade: prova, trabalho, lista, seminário etc.")
    descricao: str = Field(description="Descrição curta da atividade")
    data_entrega: date = Field(description="Data da prova ou da entrega, no formato AAAA-MM-DD")


# Os limites da nota e do peso são conferidos dentro da ferramenta registrar_nota,
# para o agente receber uma mensagem de erro em vez de a chamada ser recusada.
class Nota(BaseModel):
    disciplina: str = Field(description="Nome da disciplina")
    avaliacao: str = Field(description="Nome da avaliação, por exemplo: Prova 1, Trabalho final")
    nota: float = Field(description="Nota de 0 a 10")
    peso: float = Field(default=1, description="Peso da avaliação na média (maior que zero)")
