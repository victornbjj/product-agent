from pymongo.collection import Collection
from pymongo.errors import PyMongoError
from ..models.interacao_chat import InteracaoChat

import logging  


logger = logging.getLogger(__name__)
_indice_criado = False
LIMITE_HISTORICO = 25
class MongoRepository:

   

    def __init__(self, colecao: Collection):
        self.colecao = colecao
        global _indice_criado 
     

        if not _indice_criado:
            try:
                self.colecao.create_index("user_id")
                _indice_criado = True
            except PyMongoError:
                logger.exception("Falha ao criar indice")
    

    def inserir(self, interacao: InteracaoChat):

        interacao_texto = interacao.model_dump(exclude={"id"})
    
        return self.colecao.insert_one(interacao_texto).inserted_id

    
    def listar_por_usuario(self, user_id:str ) -> list[InteracaoChat]:

        cursor = self.colecao.find({"user_id": user_id}).sort("criado_em", -1).limit(LIMITE_HISTORICO)


        interacoes = []

        for documento in cursor:
            documento["id"] = str(documento.pop("_id"))
            interacoes.append(InteracaoChat.model_validate(documento))

        return interacoes