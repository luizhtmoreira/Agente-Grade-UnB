# agent.py — integração com a API do Gemini
# Responsabilidade: receber os dados das turmas e retornar grades otimizadas

import os
import json

from google import genai
from google.genai import types
from dotenv import load_dotenv

# Carrega as variáveis do arquivo .env para o ambiente do processo
load_dotenv()

# System prompt: define o comportamento do agente
SYSTEM_PROMPT = """
Você é um assistente especialista em montagem de grades horárias da Universidade de Brasília (UnB).
Seu objetivo é analisar as turmas disponíveis e sugerir combinações de grade sem conflitos de horário.

Regras:
- Nunca sugira combinações com horários sobrepostos.
- Apresente as opções de forma clara, com disciplina, turma, professor e dias/horários.
- Respeite as restrições informadas pelo usuário (ex: "apenas manhã", "sem sextas").
- Seja objetivo e direto nas sugestões.
"""


def sugerir_grade(disciplinas: list[dict], restricao: str = "") -> str:
    """
    Envia os dados das disciplinas para o Gemini e retorna sugestões de grade.

    Parâmetros:
        disciplinas — lista de dicts retornada pelo fetcher
        restricao   — preferência do usuário em linguagem natural
                      ex: "prefiro horários matutinos e sem aulas na sexta"

    Retorno: texto com as sugestões de grade geradas pelo Gemini.
    """
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "Chave GEMINI_API_KEY não encontrada. "
            "Verifique se o arquivo .env está preenchido corretamente."
        )

    # Na nova biblioteca, criamos um client centralizado com a chave
    client = genai.Client(api_key=api_key)

    # Converte os dados das disciplinas para JSON formatado
    # para que o Gemini consiga ler e entender a estrutura
    dados_json = json.dumps(disciplinas, indent=2, ensure_ascii=False)

    # Monta a mensagem que será enviada ao Gemini
    mensagem = f"""
    Aqui estão os dados das disciplinas disponíveis no formato JSON:

    {dados_json}

    Restrição do usuário: {restricao if restricao else "Nenhuma restrição específica."}

    Por favor, sugira as melhores combinações de grade sem conflitos de horário.
    """

    resposta = client.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents=mensagem,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
        ),
    )

    return resposta.text
