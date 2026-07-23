# cli.py — interface de linha de comando do UnB Grade
# Responsabilidade: receber comandos do terminal e acionar os módulos certos

import json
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
CORES = ["cyan", "green", "yellow", "magenta", "blue", "red", "bright_cyan"]


def renderizar_grade(dados: dict) -> None:
    """
    Recebe o dicionário retornado pelo agente e imprime
    todas as opções de grades visuais no terminal usando Rich.
    """
    opcoes = dados.get("opcoes", [])

    if not opcoes:
        console.print("[red]Nenhuma combinação de grade foi gerada.[/red]")
        return

    console.print(f"\n[bold green]✓ Encontradas {len(opcoes)} opção(ões) de grade:[/bold green]")

    # Renderiza cada opção de grade separadamente
    for opcao in opcoes:
        id_opcao = opcao.get("id_opcao", "?")
        desc = opcao.get("descricao", "")
        grade = opcao.get("grade", [])

        console.print("\n" + "=" * 60)
        console.print(f"[bold yellow]Opção #{id_opcao}[/bold yellow] - {desc}")
        console.print("=" * 60)

        if not grade:
            console.print("[dim]Grade vazia para esta opção.[/dim]")
            continue

        # Mapeia cada código de disciplina a uma cor
        cor_por_codigo = {
            disc["codigo"]: CORES[i % len(CORES)]
            for i, disc in enumerate(grade)
        }

        # Coleta todos os slots de horário únicos
        slots = set()
        for disc in grade:
            for h in disc.get("horarios", []):
                slots.add((h["inicio"], h["fim"]))
        slots_ordenados = sorted(slots)

        # Monta o dicionário de células: (dia, slot) -> codigo
        celulas = {}
        for disc in grade:
            for h in disc.get("horarios", []):
                dia = h["dia"]
                slot = (h["inicio"], h["fim"])
                celulas[(dia, slot)] = disc["codigo"]

        # Cria a tabela
        tabela = Table(
            box=box.ROUNDED,
            show_lines=True,
            title_style="bold white",
        )

        tabela.add_column("Horário", style="dim", min_width=13)
        for dia in DIAS:
            tabela.add_column(dia, justify="center", min_width=10)

        for slot in slots_ordenados:
            inicio, fim = slot
            linha = [f"{inicio} - {fim}"]

            for dia in DIAS:
                codigo = celulas.get((dia, slot), "")
                if codigo:
                    cor = cor_por_codigo.get(codigo, "white")
                    linha.append(f"[bold {cor}]{codigo}[/bold {cor}]")
                else:
                    linha.append("")

            tabela.add_row(*linha)

        console.print(tabela)

        # Legenda das disciplinas desta opção
        console.print("\n[bold]Legenda:[/bold]")
        for disc in grade:
            cor = cor_por_codigo.get(disc["codigo"], "white")
            console.print(
                f"  [bold {cor}]{disc['codigo']}[/bold {cor}] — "
                f"{disc['nome']} | Turma {disc['turma']} | {disc['professor']}"
            )

    # Exibe conflitos gerais entre as disciplinas enviadas
    conflitos = dados.get("conflitos_gerais", [])
    if conflitos:
        console.print("\n" + "-" * 60)
        console.print("[bold red]Análise de Conflitos Físicos (Matérias que se chocam):[/bold red]")
        for c in conflitos:
            console.print(f"  • {c}")
        console.print("-" * 60)

    console.print()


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
    dados = sugerir_grade(disciplinas=disciplinas, restricao=restricao)

    renderizar_grade(dados)


if __name__ == "__main__":
    app()
