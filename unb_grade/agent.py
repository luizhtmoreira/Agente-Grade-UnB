# agent.py — integração com a API do Gemini
# Responsabilidade: receber os dados das turmas e retornar grades otimizadas

import os
import json

from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

# System prompt atualizado: suporte a múltiplas opções de grades dinâmicas e genéricas
SYSTEM_PROMPT = """
Você é um assistente especialista em montagem de grades horárias da Universidade de Brasília (UnB).
Seu objetivo é analisar as disciplinas e turmas fornecidas e sugerir opções de grades horárias sem conflitos.

IMPORTANTE: Você DEVE retornar APENAS um objeto JSON válido, sem nenhum texto antes ou depois.

O JSON deve seguir exatamente este formato:
{
  "opcoes": [
    {
      "id_opcao": 1,
      "descricao": "Breve resumo desta opção (ex: Grade focada nas manhãs de terça/quinta, com folga na sexta)",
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
      ]
    }
  ],
  "conflitos_gerais": ["Explicação de quais disciplinas colidem de forma que impossibilitam estarem na mesma grade"]
}

Regras Lógicas e Genéricas:
1. NUNCA coloque disciplinas com horários sobrepostos na mesma opção de grade.
2. Cada opção de grade deve conter no máximo UMA turma para cada disciplina selecionada. NUNCA repita a mesma disciplina (com turmas iguais ou diferentes) na mesma opção de grade.
3. Tente maximizar o número de disciplinas incluídas em cada opção de grade.
4. Se houver diferentes formas de combinar as disciplinas (por exemplo, escolher entre duas disciplinas que conflitam entre si), crie opções de grades separadas (até 3 opções) mostrando essas alternativas.
5. Os dias devem ser abreviados exatamente como: Seg, Ter, Qua, Qui, Sex, Sáb.
6. Os horários devem estar no formato HH:MM.
7. Respeite estritamente as preferências de turno e dias informados pelo usuário.
"""


def sugerir_grade(disciplinas: list[dict], restricao: str = "") -> dict:
    """
    Envia os dados das disciplinas para o Gemini e retorna as opções de grade
    como um dicionário Python (convertido do JSON retornado pelo modelo).

    Parâmetros:
        disciplinas — lista de dicts retornada pelo fetcher
        restricao   — preferência do usuário em linguagem natural

    Retorno: dicionário contendo as opções de grade geradas.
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

    Retorne as opções de grade possíveis no formato JSON especificado.
    """

    resposta = client.models.generate_content(
        model="gemini-2.5-flash-lite",
        contents=mensagem,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",  # força o modelo a retornar JSON válido
        ),
    )

    return json.loads(resposta.text)
