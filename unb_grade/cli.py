# cli.py — interface de linha de comando do UnB Grade
# Responsabilidade: receber comandos do terminal e acionar os módulos certos

import json
import typer
from rich.console import Console
from rich.table import Table
from rich import print as rprint

from unb_grade.fetcher import buscar_multiplas_disciplinas
from unb_grade.agent import sugerir_grade

# O app é o objeto central do Typer — todos os comandos se registram nele
app = typer.Typer(
    name="unb-grade",
    help="Ferramenta de montagem de grade horária da UnB com IA.",
)

# Console do Rich — usado para saídas coloridas e formatadas
console = Console()

# Arquivo onde os dados brutos da busca são salvos entre os comandos
ARQUIVO_DADOS = "grade_raw.json"


@app.command()
def fetch(
    codes: str = typer.Option(
        ...,  # "..." significa obrigatório no Typer
        "--codes",
        help="Códigos das disciplinas separados por vírgula. Ex: FGA0138,FGA0003",
    ),
):
    """
    Busca disciplinas na API do Sua Grade UnB e salva os dados localmente.
    """
    # Quebra a string "FGA0138,FGA0003" em uma lista ["FGA0138", "FGA0003"]
    lista_codigos = [c.strip() for c in codes.split(",")]

    console.print(f"\n[bold cyan]Conectando à API Sua Grade UnB...[/bold cyan]")

    disciplinas_encontradas = []

    for codigo in lista_codigos:
        console.print(f"  Buscando [yellow]{codigo}[/yellow]...", end=" ")

        resultados = buscar_multiplas_disciplinas([codigo])

        if resultados and resultados[0]:
            # Cada busca retorna uma lista; pegamos o primeiro resultado exato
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

    # Salva os dados em JSON para o comando `solve` usar depois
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
    # Verifica se o arquivo de dados existe antes de continuar
    try:
        with open(ARQUIVO_DADOS, "r", encoding="utf-8") as f:
            disciplinas = json.load(f)
    except FileNotFoundError:
        console.print(
            f"\n[red]Arquivo '{ARQUIVO_DADOS}' não encontrado.[/red]\n"
            f"Execute [bold]unb-grade fetch --codes <CÓDIGOS>[/bold] primeiro.\n"
        )
        raise typer.Exit(code=1)

    console.print(f"\n[bold cyan]🤖 Agente analisando combinações de turmas...[/bold cyan]\n")

    restricao = prompt if prompt else "Sem restrições específicas."
    sugestao = sugerir_grade(disciplinas=disciplinas, restricao=restricao)

    console.print("[bold green]✓ Grade gerada:[/bold green]\n")
    console.print(sugestao)


# Ponto de entrada: quando o arquivo é executado diretamente
if __name__ == "__main__":
    app()
