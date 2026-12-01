import json
import time

from ..llm_cliente import cliente, model
from ..tools.ferramentas import FERRAMENTAS, Ferramentas

MAX_VOLTAS = 5


def rodar_agente(mensagem: str, executor: Ferramentas) -> dict:
    inicio = time.perf_counter()
    ferramentas_usadas = []

    mensagens = [
        {
            "role": "system",
            "content": "Você é um assistente virtual que ajuda os usuários a encontrar produtos. Você pode usar as ferramentas disponíveis para buscar informações sobre produtos. Responda de forma clara e objetiva.",
        },
        {"role": "user", "content": mensagem},
    ]

    for _ in range(MAX_VOLTAS):
        r = cliente.chat.completions.create(
            model=model,
            messages=mensagens,
            tools=FERRAMENTAS,
        )

        msg = r.choices[0].message

        if not msg.tool_calls:
            return {
                "resposta": msg.content,
                "ferramentas_usadas": ferramentas_usadas,
                "tempo_execucao": time.perf_counter() - inicio,
            }

        mensagens.append(msg)

        for chamada in msg.tool_calls:
            nome = chamada.function.name
            argumentos = json.loads(chamada.function.arguments)
            resultado = executor.executar(nome, argumentos)
            ferramentas_usadas.append(nome)
            mensagens.append(
                {
                    "role": "tool",
                    "tool_call_id": chamada.id,
                    "content": resultado,
                }
            )
            return {
                "resposta": "Não consegui concluir a consulta. Tente reformular a pergunta.",
                "ferramentas": ferramentas_usadas,
                "tempo_ms": int((time.perf_counter() - inicio) * 1000),
            }
