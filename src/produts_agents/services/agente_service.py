import json
import logging
import time
from typing import Any, TypedDict

from fastapi import HTTPException
from openai import OpenAIError

from ..llm_cliente import cliente, model
from ..tools.ferramentas import FERRAMENTAS, Ferramentas

MAX_VOLTAS = 5
logger = logging.getLogger(__name__)

FERRAMENTA_SEM_ARGUMENTOS = "buscar_todos_produtos"


class ResultadoAgente(TypedDict):
    resposta: str
    ferramentas: list[dict[str, Any]]
    tempo_ms: int


def valida_argumentos(
    nome_ferramenta: str, arg_brutos: str | None
) -> dict[str, Any]:
    argumentos_brutos = (arg_brutos or "").strip()
    if not argumentos_brutos:
        if nome_ferramenta == FERRAMENTA_SEM_ARGUMENTOS:
            return {}

        raise ValueError(
            f"A ferramenta '{nome_ferramenta}' exige argumentos."
        )

    try:
        argumentos = json.loads(argumentos_brutos)
    except json.JSONDecodeError as erro:
        raise ValueError(
            f"Argumentos JSON inválidos para a ferramenta '{nome_ferramenta}'."
        ) from erro

    if not isinstance(argumentos, dict):
        raise ValueError(
            f"Os argumentos da ferramenta '{nome_ferramenta}' "
            "devem ser um objeto JSON."
        )

    return argumentos


def _criar_resultado(
    resposta: str, ferramentas: list[dict[str, Any]], inicio: float
) -> ResultadoAgente:
    return {
        "resposta": resposta,
        "ferramentas": ferramentas,
        "tempo_ms": int((time.perf_counter() - inicio) * 1000),
    }


def rodar_agente(
    mensagem: str, executor: Ferramentas
) -> ResultadoAgente:
    inicio = time.perf_counter()
    ferramentas_usadas: list[dict[str, Any]] = []

    mensagens = [
        {
            "role": "system",
            "content": """
            Você é um assistente virtual que ajuda os usuários a encontrar produtos. Você pode usar as ferramentas disponíveis para buscar informações sobre produtos.
            Responda de forma clara e objetiva. Não inverte informações como preço, nomes de produtos, etc. Se caso não souber a resposta, diga que não contem essa informação é que
            irá repassar a pergunta para um atendente humano. Não invente respostas. Se a pergunta não for sobre produtos, responda de forma educada e empatica que 
            não tem na sua base de informações;""",
        },
        {"role": "user", "content": mensagem},
    ]

    for _ in range(MAX_VOLTAS):
        try:
            r = cliente.chat.completions.create(
                model=model,
                messages=mensagens,
                tools=FERRAMENTAS,
            )
        except OpenAIError as erro:
            logger.exception("Falha ao consultar o provedor de IA")
            raise HTTPException(
                status_code=502,
                detail="O provedor de IA está indisponível. Tente novamente.",
            ) from erro

        if not r.choices:
            logger.error("O provedor de IA retornou uma resposta sem escolhas")
            raise HTTPException(
                status_code=502,
                detail="O provedor de IA retornou uma resposta inválida.",
            )

        msg = r.choices[0].message

        if not msg.tool_calls:
            resposta = (msg.content or "").strip()
            if not resposta:
                logger.error("O provedor de IA retornou uma resposta vazia")
                raise HTTPException(
                    status_code=502,
                    detail="O provedor de IA retornou uma resposta vazia.",
                )
            return _criar_resultado(resposta, ferramentas_usadas, inicio)

        mensagens.append(msg)

        for chamada in msg.tool_calls:
            nome = chamada.function.name
            try:
                argumentos = valida_argumentos(
                    nome, chamada.function.arguments
                )
            except ValueError as erro:
                logger.exception("O provedor retornou argumentos inválidos")
                raise HTTPException(
                    status_code=502,
                    detail="O provedor retornou uma chamada de ferramenta inválida.",
                ) from erro

            resultado = executor.executar(nome, argumentos)
            ferramentas_usadas.append({"nome": nome, "argumentos": argumentos})
            mensagens.append(
                {
                    "role": "tool",
                    "tool_call_id": chamada.id,
                    "content": resultado,
                }
            )

    logger.error("O agente excedeu o limite de chamadas ao provedor")
    raise HTTPException(
        status_code=502,
        detail="O agente não conseguiu concluir a consulta.",
    )
