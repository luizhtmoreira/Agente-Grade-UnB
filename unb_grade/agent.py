# agent.py — integração com a API do Gemini
# Responsabilidade: receber os dados das turmas e retornar a seleção de turmas

import os
import json

from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

# System prompt atualizado: A IA agora atua apenas como tomadora de decisão (retorna IDs/turmas)
SYSTEM_PROMPT = """
Você é um assistente especialista em montagem de grades horárias da Universidade de Brasília (UnB).
Seu papel é analisar as disciplinas disponíveis e escolher a melhor combinação de turmas sem conflito.

IMPORTANTE: Você DEVE retornar APENAS um objeto JSON válido, sem nenhum texto antes ou depois.

O JSON deve seguir exatamente este formato:
{
  "opcoes": [
    {
      "id_opcao": 1,
      "descricao": "Breve resumo da estratégia desta opção",
      "escolhas": [
        {"codigo": "FGA0142", "turma": "02"},
        {"codigo": "FGA0313", "turma": "01"}
      ]
    }
  ]
}

Regras:
1. Cada opção de grade deve conter no máximo UMA turma para cada disciplina. Nunca repita a mesma disciplina.
2. Evite ao máximo conflitos de horário. Se duas turmas possuem horários incompatíveis, escolha apenas uma delas.
3. Respeite as preferências de turno e dias informados pelo usuário.
4. Tente preencher a grade com o maior número de matérias possível respeitando as restrições.
5. Se houver caminhos alternativos viáveis, retorne até 3 opções de grades diferentes.
"""


def sugerir_grade(disciplinas: list[dict], restricao: str = "") -> dict:
    """
    Envia os dados das disciplinas para o Gemini e retorna a seleção de turmas
    como um dicionário Python (convertido do JSON retornado pelo modelo).
    """
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "Chave GEMINI_API_KEY não encontrada. "
            "Verifique se o arquivo .env está preenchido corretamente."
        )

    client = genai.Client(api_key=api_key)

    dados_json = json.dumps(disciplinas, indent=2, ensure_ascii=False)

    mensagem = f"""
    Aqui estão os dados das disciplinas disponíveis:

    {dados_json}

    Restrição do usuário: {restricao if restricao else "Nenhuma restrição específica."}

    Retorne a seleção de turmas ideal no formato JSON especificado.
    """

    resposta = client.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents=mensagem,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
        ),
    )

    return json.loads(resposta.text)
