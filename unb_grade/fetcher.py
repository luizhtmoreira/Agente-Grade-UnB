# fetcher.py — consumo da API do Sua Grade UnB
# Responsabilidade: buscar turmas, horários e professores via HTTP

import httpx

# Endereço base da API — todas as URLs começam com isso
BASE_URL = "https://api.suagradeunb.com.br"


def obter_periodo_atual() -> dict:
    """
    Consulta a API e retorna o ano e período letivo atual em formato bruto.
    Exemplo de retorno: {"year/period": ["2026/2", "2027/1"]}
    """
    url = f"{BASE_URL}/courses/year-period/"
    resposta = httpx.get(url)
    resposta.raise_for_status()
    return resposta.json()


def obter_ano_e_periodo_atual() -> tuple[int, int]:
    """
    Versão conveniente de obter_periodo_atual().
    Retorna o período atual como uma tupla (ano, periodo).

    Exemplo de retorno: (2026, 2)
    """
    dados = obter_periodo_atual()

    # dados["year/period"] é uma lista como ["2026/2", "2027/1"]
    # pegamos o primeiro item (período atual) e quebramos no "/"
    periodo_str = dados["year/period"][0]   # → "2026/2"
    ano, periodo = periodo_str.split("/")   # → unpacking: ano="2026", periodo="2"

    return int(ano), int(periodo)           # → (2026, 2)


def buscar_disciplina(
    codigo: str,
    ano: int | None = None,
    periodo: int | None = None,
) -> dict:
    """
    Busca uma disciplina na API pelo código.

    Se ano e periodo não forem informados, busca automaticamente o período atual.

    Parâmetros:
        codigo  — ex: "FGA0138"
        ano     — ex: 2026 (opcional)
        periodo — ex: 2    (opcional)

    Retorno: lista de disciplinas com suas turmas.
    """
    # Se o usuário não informou o período, a API nos diz qual é o atual
    if ano is None or periodo is None:
        ano, periodo = obter_ano_e_periodo_atual()

    url = f"{BASE_URL}/courses/"

    # O httpx monta automaticamente a query string:
    # ?search=FGA0138&year=2026&period=2
    parametros = {
        "search": codigo,
        "year": ano,
        "period": periodo,
    }

    resposta = httpx.get(url, params=parametros)
    resposta.raise_for_status()

    return resposta.json()


def buscar_multiplas_disciplinas(
    codigos: list[str],
    ano: int | None = None,
    periodo: int | None = None,
) -> list[dict]:
    """
    Busca várias disciplinas de uma vez e retorna uma lista com os resultados.

    Se ano e periodo não forem informados, busca automaticamente o período atual.

    Parâmetros:
        codigos — ex: ["FGA0138", "FGA0003", "CIC0004"]
        ano     — ex: 2026 (opcional)
        periodo — ex: 2    (opcional)
    """
    # Descobre o período uma única vez para não chamar a API várias vezes
    if ano is None or periodo is None:
        ano, periodo = obter_ano_e_periodo_atual()

    resultados = []

    for codigo in codigos:
        dados = buscar_disciplina(codigo, ano, periodo)
        resultados.append(dados)

    return resultados
