# agent.py — integração com a API do Gemini
# Responsabilidade: receber os dados das turmas e retornar grades otimizadas

import os
import json

from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

# System prompt atualizado: instrui o Gemini a retornar JSON estruturado
SYSTEM_PROMPT = """
Você é um assistente especialista em montagem de grades horárias da Universidade de Brasília (UnB).
Seu objetivo é analisar as turmas disponíveis e retornar a melhor combinação sem conflitos de horário.

IMPORTANTE: Você DEVE retornar APENAS um objeto JSON válido, sem nenhum texto antes ou depois.

O JSON deve seguir exatamente este formato:
{
  "grade": [
    {
      "codigo": "FGA0142",
      "nome": "NOME DA DISCIPLINA",
      "turma": "01",
      "professor": "NOME DO PROFESSOR",
      "horarios": [
        {"dia": "Seg", "inicio": "08:00", "fim": "09:50"},
        {"dia": "Qua", "inicio": "08:00", "fim": "09:50"}
      ]
    }
  ],
  "conflitos": ["descrição de conflito caso exista"],
  "observacoes": "observações gerais sobre a grade sugerida"
}

Regras:
- Nunca inclua turmas com horários sobrepostos na mesma grade.
- Os dias devem ser abreviados: Seg, Ter, Qua, Qui, Sex, Sáb.
- Os horários devem estar no formato HH:MM.
- Respeite as restrições do usuário (turno, dias preferidos, etc).
- Prefira a combinação com mais disciplinas sem conflito.
"""


def sugerir_grade(disciplinas: list[dict], restricao: str = "") -> dict:
    """
    Envia os dados das disciplinas para o Gemini e retorna a grade sugerida
    como um dicionário Python (convertido do JSON retornado pelo modelo).

    Parâmetros:
        disciplinas — lista de dicts retornada pelo fetcher
        restricao   — preferência do usuário em linguagem natural

    Retorno: dicionário com a grade sugerida, conflitos e observações.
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

    Retorne a melhor grade possível no formato JSON especificado.
    """

    resposta = client.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents=mensagem,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",  # força o modelo a retornar JSON válido
        ),
    )

    # Converte o texto JSON retornado pelo modelo em dicionário Python
    return json.loads(resposta.text)
