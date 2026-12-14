import json
from openai import AsyncOpenAI
from config import settings
from schemas import AIBreakdownResponse

SYSTEM_PROMPT = """
Eres un Tech Lead senior. Divide el requerimiento del usuario en 3 a 5 subtareas técnicas concretas.
Devuelve ESTRICTAMENTE un JSON válido con esta estructura:
{
  "tasks": [
    {
      "nombre_tarea": "Título corto y único de la tarea",
      "descripcion_tarea": "Pasos técnicos breves para implementarla",
      "tipo": "frontend o backend o database o diseñado"
    }
  ]
}
"""


async def breakdown_requirement(requirement: str) -> AIBreakdownResponse:
    if not settings.LLM_API_KEY:
        raise RuntimeError("Falta configurar LLM_API_KEY en .env")

    client = AsyncOpenAI(api_key=settings.LLM_API_KEY, base_url=settings.LLM_BASE_URL)
    response = await client.chat.completions.create(
        model=settings.LLM_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Requerimiento: {requirement}"},
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
    )
    parsed_data = json.loads(response.choices[0].message.content)
    return AIBreakdownResponse(**parsed_data)
