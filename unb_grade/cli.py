# cli.py — interface de linha de comando do UnB Grade
# Responsabilidade: receber comandos do terminal e acionar os módulos certos

import json
import re
import typer
from rich.console import Console
from rich.table import Table
from rich import box

from unb_grade.fetcher import buscar_multiplas_disciplinas
from unb_grade.agent import sugerir_grade

app = typer.Typer(
    name="unb-grade",
    help="Ferramenta de montagem de grade horária da UnB com IA.",
)

console = Console()

ARQUIVO_DADOS = "grade_raw.json"

DIAS = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]
CORES = ["cyan", "green", "yellow", "magenta", "blue", "bright_cyan", "white"]


def parse_dia_horario(texto_dia: str) -> dict | None:
    """
    Recebe uma string como 'Segunda-feira 10:00 às 11:50'
    e retorna {'dia': 'Seg', 'inicio': '10:00', 'fim': '11:50'}
    """
    texto = texto_dia.strip().lower()
    
    mapeamento_dias = {
        "segunda": "Seg",
        "terça": "Ter",
        "quarta": "Qua",
        "quinta": "Qui",
        "sexta": "Sex",
        "sábado": "Sáb",
        "domingo": "Dom"
    }
    
    dia = None
    for chave, valor in mapeamento_dias.items():
        if chave in texto:
            dia = valor
            break
            
    if not dia:
        return None
        
    # Busca por horários no formato HH:MM
    horas = re.findall(r"\d{2}:\d{2}", texto_dia)
    if len(horas) == 2:
        return {
            "dia": dia,
            "inicio": horas[0],
            "fim": horas[1]
        }
    return None


def buscar_dados_locais(codigo: str, turma_str: str, dados_locais: list) -> dict | None:
    """
    Busca a turma específica de uma disciplina dentro do JSON local
    e retorna todas as informações reais dela (professores, horários, etc).
    """
    for disc in dados_locais:
        if disc.get("code") == codigo:
            for c in disc.get("classes", []):
                # Compara como strings removendo zeros à esquerda (ex: "01" == "1")
                if c.get("_class", "").strip().lstrip("0") == turma_str.strip().lstrip("0"):
                    return {
                        "codigo": codigo,
                        "nome": disc.get("name"),
                        "turma": c.get("_class"),
                        "professor": ", ".join(c.get("teachers", [])),
                        "horarios_brutos": c.get("days", [])
                    }
    return None


def renderizar_grade(dados_agente: dict, dados_locais: list) -> None:
    """
    Monta a grade horária de forma determinística puxando os dados reais
    dos arquivos locais, validando contra as escolhas da IA.
    """
    opcoes = dados_agente.get("opcoes", [])

    if not opcoes:
        console.print("[red]Nenhuma combinação de grade foi sugerida pelo agente.[/red]")
        return

    console.print(f"\n[bold green]✓ Encontradas {len(opcoes)} opção(ões) de grade:[/bold green]")

    for opcao in opcoes:
        id_opcao = opcao.get("id_opcao", "?")
        desc = opcao.get("descricao", "")
        escolhas = opcao.get("escolhas", [])

        console.print("\n" + "=" * 60)
        console.print(f"[bold yellow]Opção #{id_opcao}[/bold yellow] - {desc}")
        console.print("=" * 60)

        # Reconstrói os dados reais a partir das escolhas do Gemini
        grade_reconstruida = []
        for e in escolhas:
            codigo = e.get("codigo")
            turma = e.get("turma")
            info_real = buscar_dados_locais(codigo, turma, dados_locais)
            if info_real:
                grade_reconstruida.append(info_real)
            else:
                console.print(f"[yellow]⚠️ Escolha da IA desconsiderada por dados inconsistentes: {codigo} (Turma {turma})[/yellow]")

        if not grade_reconstruida:
            console.print("[dim]Grade vazia ou inválida.[/dim]")
            continue

        # Cores estáticas das matérias
        cor_por_codigo = {
            disc["codigo"]: CORES[i % len(CORES)]
            for i, disc in enumerate(grade_reconstruida)
        }

        # Coleta slots de horários e mapeia celulas
        slots = set()
        celulas = {}  # (dia, slot) -> lista de codigos (para detectar colisão)
        
        for disc in grade_reconstruida:
            for hb in disc["horarios_brutos"]:
                horario_parsed = parse_dia_horario(hb)
                if horario_parsed:
                    dia = horario_parsed["dia"]
                    slot = (horario_parsed["inicio"], horario_parsed["fim"])
                    
                    slots.add(slot)
                    
                    if (dia, slot) not in celulas:
                        celulas[(dia, slot)] = []
                    celulas[(dia, slot)].append(disc["codigo"])

        slots_ordenados = sorted(slots)

        # Cria a tabela Rich
        tabela = Table(
            box=box.ROUNDED,
            show_lines=True,
            title_style="bold white",
        )

        tabela.add_column("Horário", style="dim", min_width=13)
        for dia in DIAS:
            tabela.add_column(dia, justify="center", min_width=10)

        tem_conflito_na_grade = False

        for slot in slots_ordenados:
            inicio, fim = slot
            linha = [f"{inicio} - {fim}"]

            for dia in DIAS:
                codigos = celulas.get((dia, slot), [])
                if not codigos:
                    linha.append("")
                elif len(codigos) == 1:
                    codigo = codigos[0]
                    cor = cor_por_codigo.get(codigo, "white")
                    linha.append(f"[bold {cor}]{codigo}[/bold {cor}]")
                else:
                    # Conflito detectado no slot!
                    tem_conflito_na_grade = True
                    conflitos_str = "/".join(codigos)
                    linha.append(f"[bold red blink]{conflitos_str}[/bold red blink]")

            tabela.add_row(*linha)

        console.print(tabela)

        # Alerta se houver conflito visual na tabela
        if tem_conflito_na_grade:
            console.print("[bold red]⚠ ERRO DE CONFLITO: Esta grade contém choque de horários![/bold red]")

        # Legenda das disciplinas desta opção
        console.print("\n[bold]Legenda (Dados reais da API):[/bold]")
        for disc in grade_reconstruida:
            cor = cor_por_codigo.get(disc["codigo"], "white")
            console.print(
                f"  [bold {cor}]{disc['codigo']}[/bold {cor}] — "
                f"{disc['nome']} | Turma {disc['turma']} | {disc['professor']}"
            )


@app.command()
def fetch(
    codes: str = typer.Option(
        ...,
        "--codes",
        help="Códigos das disciplinas separados por vírgula. Ex: FGA0138,FGA0003",
    ),
):
    """
    Busca disciplinas na API do Sua Grade UnB e salva os dados localmente.
    """
    lista_codigos = [c.strip() for c in codes.split(",")]

    console.print(f"\n[bold cyan]Conectando à API Sua Grade UnB...[/bold cyan]")

    disciplinas_encontradas = []

    for codigo in lista_codigos:
        console.print(f"  Buscando [yellow]{codigo}[/yellow]...", end=" ")

        resultados = buscar_multiplas_disciplinas([codigo])

        if resultados and resultados[0]:
            disciplina = resultados[0][0] if isinstance(resultados[0], list) else resultados[0]
            total_turmas = len(disciplina.get("classes", []))
            nome = disciplina.get("name", codigo)
            console.print(f"[green]✓[/green] {nome} — {total_turmas} turma(s) encontrada(s).")
            disciplinas_encontradas.append(disciplina)
        else:
            console.print(f"[red]✗[/red] Nenhuma turma encontrada para {codigo}.")

    if not disciplinas_encontradas:
        console.print("\n[red]Nenhuma disciplina encontrada. Verifique os códigos e tente novamente.[/red]")
        raise typer.Exit(code=1)

    with open(ARQUIVO_DADOS, "w", encoding="utf-8") as f:
        json.dump(disciplinas_encontradas, f, ensure_ascii=False, indent=2)

    console.print(f"\n[bold green]✓ Dados salvos em '{ARQUIVO_DADOS}'[/bold green]")
    console.print(f"  Use [bold]unb-grade solve[/bold] para gerar sugestões de grade.\n")


@app.command()
def solve(
    prompt: str = typer.Option(
        "",
        "--prompt",
        help="Suas preferências em linguagem natural. Ex: 'apenas manhã, sem sexta'",
    ),
):
    """
    Lê os dados salvos pelo comando fetch e usa IA para sugerir a melhor grade.
    """
    try:
        with open(ARQUIVO_DADOS, "r", encoding="utf-8") as f:
            disciplinas = json.load(f)
    except FileNotFoundError:
        console.print(
            f"\n[red]Arquivo '{ARQUIVO_DADOS}' não encontrado.[/red]\n"
            f"Execute [bold]unb-grade fetch --codes <CÓDIGOS>[/bold] primeiro.\n"
        )
        raise typer.Exit(code=1)

    console.print(f"\n[bold cyan]🤖 Agente analisando combinações de turmas...[/bold cyan]")

    restricao = prompt if prompt else "Sem restrições específicas."
    dados_agente = sugerir_grade(disciplinas=disciplinas, restricao=restricao)

    # Passamos as escolhas do Gemini e o JSON bruto para renderizar determinísticamente
    renderizar_grade(dados_agente, disciplinas)


if __name__ == "__main__":
    app()
