import logging

from fastapi import HTTPException
from pymongo.errors import PyMongoError

from ..models.chat import ChatResponse
from ..models.interacao_chat import InteracaoChat
from ..repositories.interacao_repository import MongoRepository
from ..services.agente_service import rodar_agente
from ..tools.ferramentas import Ferramentas

logger = logging.getLogger(__name__)


class ChatService:

    def __init__(self, repo: MongoRepository, executor: Ferramentas):
        self.repo = repo
        self.executor = executor

    def responder(self, user_id: str, mensagem: str) -> ChatResponse:
        resultado = rodar_agente(mensagem, self.executor)
        resposta = resultado["resposta"].strip()
        if not resposta:
            raise HTTPException(
                status_code=502,
                detail="O provedor de IA retornou uma resposta vazia.",
            )

        interacao = InteracaoChat(
            user_id=user_id,
            resposta=resposta,
            pergunta=mensagem,
            ferramentas=resultado["ferramentas"],
            tempo_ms=resultado["tempo_ms"],
        )

        try:
            self.repo.inserir(interacao=interacao)
        except PyMongoError:
            logger.exception("Falha ao gravar historico")

        return ChatResponse(resposta=resposta)
