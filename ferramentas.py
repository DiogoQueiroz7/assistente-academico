import csv
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from langchain_core.tools import tool

from modelos import Atividade, Nota

PASTA_DADOS = Path(__file__).parent / "data"
ARQUIVO_ATIVIDADES = PASTA_DADOS / "atividades.csv"
ARQUIVO_NOTAS = PASTA_DADOS / "notas.csv"

DIAS_DA_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
                  "sexta-feira", "sábado", "domingo"]


# ---------- Funções de apoio (não são ferramentas do agente) ----------

def hoje():
    # Usa o horário de MS, porque o servidor do Render está em outro fuso
    return datetime.now(ZoneInfo("America/Campo_Grande")).date()


def formatar_data(dia):
    # Ex.: sexta-feira, 04/12/2026
    return f"{DIAS_DA_SEMANA[dia.weekday()]}, {dia.strftime('%d/%m/%Y')}"


def ler_csv(arquivo):
    # Na primeira vez o arquivo é criado a partir do arquivo de exemplo
    if not arquivo.exists():
        shutil.copy(arquivo.with_name(arquivo.stem + "_exemplo.csv"), arquivo)

    with open(arquivo, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def gravar_csv(arquivo, linhas):
    with open(arquivo, "w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=linhas[0].keys())
        escritor.writeheader()
        escritor.writerows(linhas)


# ---------- Ferramentas do agente ----------

@tool
def cadastrar_atividade(atividade: Atividade) -> str:
    """Cadastra uma prova, trabalho, lista ou outra atividade com a data de entrega."""
    print("@tool: cadastrar_atividade")

    if atividade.data_entrega < hoje():
        return f"Não cadastrei: a data {formatar_data(atividade.data_entrega)} já passou."

    linhas = ler_csv(ARQUIVO_ATIVIDADES)
    codigo = len(linhas) + 1

    linhas.append({
        "codigo": codigo,
        "disciplina": atividade.disciplina,
        "tipo": atividade.tipo,
        "descricao": atividade.descricao,
        "data_entrega": atividade.data_entrega,
        "concluida": "não",
    })
    gravar_csv(ARQUIVO_ATIVIDADES, linhas)

    return f"Atividade {codigo} cadastrada: {atividade.tipo} de {atividade.disciplina} para {formatar_data(atividade.data_entrega)}."


@tool
def listar_atividades(dias: int = 30, disciplina: str = "") -> str:
    """
    Lista as atividades pendentes que vencem nos próximos dias, junto com as
    atrasadas, em ordem de data. Pode filtrar por disciplina.
    """
    print("@tool: listar_atividades")

    limite = hoje() + timedelta(days=dias)
    pendentes = []

    for linha in ler_csv(ARQUIVO_ATIVIDADES):
        data_entrega = date.fromisoformat(linha["data_entrega"])
        if linha["concluida"] == "não" and data_entrega <= limite and disciplina.lower() in linha["disciplina"].lower():
            pendentes.append(linha)

    if not pendentes:
        return f"Nenhuma atividade pendente nos próximos {dias} dias."

    # A data está no formato AAAA-MM-DD, então dá para ordenar pelo texto
    pendentes.sort(key=lambda linha: linha["data_entrega"])

    resultado = []
    for linha in pendentes:
        data_entrega = date.fromisoformat(linha["data_entrega"])
        faltam = (data_entrega - hoje()).days

        if faltam < 0:
            situacao = "atrasada"
        else:
            situacao = f"faltam {faltam} dia(s)"

        resultado.append(
            f"Código {linha['codigo']}: {linha['tipo']} de {linha['disciplina']} ({linha['descricao']}) - "
            f"{formatar_data(data_entrega)} - {situacao}"
        )

    return "\n".join(resultado)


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


@tool
def alterar_data_atividade(codigo: int, nova_data: date) -> str:
    """Muda a data de entrega de uma atividade pelo código (ex.: prova adiada)."""
    print("@tool: alterar_data_atividade")

    if nova_data < hoje():
        return f"Não alterei: a data {formatar_data(nova_data)} já passou."

    linhas = ler_csv(ARQUIVO_ATIVIDADES)

    for linha in linhas:
        if linha["codigo"] == str(codigo):
            linha["data_entrega"] = nova_data
            gravar_csv(ARQUIVO_ATIVIDADES, linhas)
            return f"Atividade {codigo} ({linha['descricao']}) mudou para {formatar_data(nova_data)}."

    return f"Atividade {codigo} não encontrada."


@tool
def registrar_nota(nota: Nota) -> str:
    """
    Registra a nota de uma avaliação (prova, trabalho etc.) de uma disciplina.
    Se a avaliação já tiver nota, a nota é trocada pela nova.
    """
    print("@tool: registrar_nota")

    if nota.nota < 0 or nota.nota > 10:
        return f"Não registrei: a nota precisa ser de 0 a 10 (recebi {nota.nota})."
    if nota.peso <= 0:
        return "Não registrei: o peso precisa ser maior que zero."

    linhas = ler_csv(ARQUIVO_NOTAS)

    # Se a avaliação já tem nota, só troca o valor
    for linha in linhas:
        if linha["disciplina"].lower() == nota.disciplina.lower() and linha["avaliacao"].lower() == nota.avaliacao.lower():
            linha["nota"] = nota.nota
            linha["peso"] = nota.peso
            gravar_csv(ARQUIVO_NOTAS, linhas)
            return f"Nota de {nota.avaliacao} em {nota.disciplina} atualizada para {nota.nota}."

    linhas.append({
        "disciplina": nota.disciplina,
        "avaliacao": nota.avaliacao,
        "nota": nota.nota,
        "peso": nota.peso,
    })
    gravar_csv(ARQUIVO_NOTAS, linhas)

    return f"Nota {nota.nota} de {nota.avaliacao} (peso {nota.peso}) registrada em {nota.disciplina}."


@tool
def calcular_media(disciplina: str, media_minima: float = 6, peso_proxima: float = 0) -> str:
    """
    Mostra as notas e a média ponderada de uma disciplina.
    Se peso_proxima for maior que zero, calcula também a nota que o aluno precisa
    tirar na próxima avaliação (que tem esse peso) para chegar à média mínima.
    """
    print("@tool: calcular_media")

    notas = [linha for linha in ler_csv(ARQUIVO_NOTAS) if disciplina.lower() in linha["disciplina"].lower()]

    if not notas:
        return f"Nenhuma nota registrada para {disciplina}."

    soma_notas = 0
    soma_pesos = 0
    resultado = [f"Notas de {disciplina}:"]

    for linha in notas:
        nota = float(linha["nota"])
        peso = float(linha["peso"])
        soma_notas += nota * peso
        soma_pesos += peso
        resultado.append(f"- {linha['avaliacao']}: {nota} (peso {peso})")

    media = soma_notas / soma_pesos
    resultado.append(f"Média atual: {round(media, 2)} (mínima: {media_minima})")

    if peso_proxima > 0:
        # Média final = (soma_notas + x * peso_proxima) / (soma_pesos + peso_proxima)
        # Isolando o x, temos a nota necessária:
        precisa = (media_minima * (soma_pesos + peso_proxima) - soma_notas) / peso_proxima

        if precisa > 10:
            resultado.append(f"Não dá para chegar à média {media_minima}: precisaria tirar {round(precisa, 2)}.")
        elif precisa <= 0:
            resultado.append(f"Mesmo tirando 0 na próxima avaliação, a média fica acima de {media_minima}.")
        else:
            resultado.append(f"Precisa tirar pelo menos {round(precisa, 2)} na próxima avaliação (peso {peso_proxima}).")

    return "\n".join(resultado)
