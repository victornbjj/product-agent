from fastapi import HTTPException
from ..services.produto_service import ProdutoService


import json

FERRAMENTAS = [
    {
        "type": "function",
        "function": {
            "name": "buscar_por_id",
            "description": "Busca um produto pelo id e devolve nome, preço e detalhes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer", "description": "Id do produto"},
                },
                "required": ["id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_todos_produtos",
            "description": "Busca todos os produtos e devolve seus nomes, preços e detalhes.",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
]


class Ferramentas:
    def __init__(self, service: ProdutoService):
        self.service = service

    def executar(self, nome_ferramenta: str, parametros: dict) -> str:
        try:
            if nome_ferramenta == "buscar_por_id":
                produto = self.service.get_by_id(parametros["id"])
                return json.dumps(self._para_dict(produto), ensure_ascii=False)

            if nome_ferramenta == "buscar_todos_produtos":
                produtos = self.service.get_all()

                return json.dumps(
                    [self._para_dict(p) for p in produtos], ensure_ascii=False
                )
            
            
            return json.dumps(
                {"error": f"Ferramenta desconhecida: {nome_ferramenta}"},
                ensure_ascii=False,
            )

        except HTTPException as e:
            return json.dumps({"error": e.detail}, ensure_ascii=False)

        except Exception:
            return json.dumps(
                {"error": "Falha ao executar a ferramenta"}, ensure_ascii=False
            )

    def _para_dict(self, produto) -> dict:
        return produto.model_dump(mode="json")
