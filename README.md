# ProductMind — API de produtos e agente de chat

API REST desenvolvida com FastAPI para consultar um catálogo de produtos e conversar com um agente de IA. O agente pode pesquisar produtos por identificador ou consultar o catálogo completo. As interações são registradas no MongoDB.

## Funcionalidades

- Consulta de produtos por identificador e listagem do catálogo.
- Cache Redis de consultas individuais por produto, com validade de 10 minutos.
- Chat com chamadas de ferramentas para pesquisar produtos.
- Histórico de interações no MongoDB, incluindo pergunta, resposta, ferramentas utilizadas e duração.
- Limite de 10 mensagens de chat por minuto para cada valor de `X-User-Id`.
- Documentação interativa da API gerada pelo FastAPI.

## Tecnologias

- Python 3.13 ou superior
- FastAPI e Uvicorn
- PostgreSQL e SQLAlchemy
- Redis
- MongoDB
- OpenAI SDK, configurável para um provedor compatível com a API de Chat Completions
- Alembic para migrações do PostgreSQL

## Como funciona

| Componente | Responsabilidade |
|---|---|
| PostgreSQL | Armazena o catálogo de produtos. |
| Redis | Mantém em cache consultas de produto por identificador por 600 segundos e controla o limite de chat por 60 segundos. |
| MongoDB | Armazena o histórico de chat na coleção `interacoes`, no banco `produts_agents`. |
| Provedor de IA | Gera respostas e decide quando usar as ferramentas de consulta de produtos. |

O `docker-compose.yml` deste projeto inicia **somente o PostgreSQL**. Redis e MongoDB devem estar disponíveis separadamente, por exemplo, em instalações locais ou serviços gerenciados.

## Configuração local

### Pré-requisitos

- Python 3.13 ou superior
- [uv](https://docs.astral.sh/uv/)
- Docker, caso queira iniciar o PostgreSQL pelo Docker Compose
- PostgreSQL, Redis, MongoDB e acesso a um provedor de IA compatível

### 1. Configure as variáveis de ambiente

No PowerShell, na raiz do projeto:

```powershell
Copy-Item .env.example .env
```

Edite o `.env` e substitua os valores de exemplo:

| Variável | Descrição |
|---|---|
| `DB_USERNAME` | Usuário do PostgreSQL. |
| `DB_PASSWORD` | Senha do PostgreSQL; obrigatória para iniciar o serviço do Compose. |
| `DB_HOST` | Host do PostgreSQL. Para o Compose local, use `localhost`. |
| `DB_PORT` | Porta do PostgreSQL; normalmente `5432`. |
| `DB_NAME` | Nome do banco usado pela aplicação. Para o Compose deste projeto, use `produtos_db`. |
| `DB_SSLMODE` | Modo SSL do PostgreSQL. Use `disable` para o PostgreSQL local do Compose; para um serviço gerenciado, use o valor exigido pelo provedor. |
| `REDIS_URL` | URI de conexão Redis, por exemplo `redis://localhost:6379/0`. |
| `MONGODB_URI` | URI completa de conexão MongoDB. Inclua usuário e senha na URI se a instância exigir autenticação. |
| `LLM_API_KEY` | Chave de acesso ao provedor de IA. |
| `LLM_BASE_URL` | URL base compatível com a API OpenAI, por exemplo `https://api.openai.com/v1`. |
| `LLM_MODEL` | Identificador do modelo disponível no provedor configurado. |

Não versionar o `.env` nem colocar credenciais diretamente no código.

### 2. Inicie o PostgreSQL local

O Compose lê as configurações do `.env`:

```powershell
docker compose up -d db
```

Configure o Redis e o MongoDB separadamente e confirme que as respectivas URIs no `.env` apontam para instâncias acessíveis.

### 3. Instale as dependências e crie o esquema

```powershell
uv sync
uv run alembic upgrade head
```

Opcionalmente, insira os produtos de exemplo no PostgreSQL usando um cliente SQL:

```text
src/produts_agents/scripts/script_insert.sql
```

### 4. Inicie a API

```powershell
uv run uvicorn src.produts_agents.main:app --reload
```

A API ficará disponível em `http://127.0.0.1:8000`.

## Endpoints

| Método | Caminho | Descrição |
|---|---|---|
| `GET` | `/v1/produtos` | Lista os produtos do catálogo. |
| `GET` | `/v1/produtos/{id}` | Consulta um produto pelo identificador. |
| `POST` | `/v1/chat` | Envia uma mensagem ao agente de produtos. |

### Exemplos

Listar produtos:

```powershell
curl.exe http://127.0.0.1:8000/v1/produtos
```

Consultar um produto:

```powershell
curl.exe http://127.0.0.1:8000/v1/produtos/1
```

Enviar uma mensagem ao chat:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/v1/chat" `
  -H "Content-Type: application/json" `
  -H "X-User-Id: usuario-exemplo" `
  -d '{"mensagem":"Quais produtos estão disponíveis?"}'
```

O corpo do chat deve conter `mensagem` com entre 1 e 1000 caracteres. Uma resposta bem-sucedida tem o formato:

```json
{
  "resposta": "..."
}
```

### Identificação e limite de uso do chat

O endpoint de chat exige o cabeçalho `X-User-Id`, com um valor de 1 a 50 caracteres. O código atual usa esse valor para identificar o usuário e aplicar o limite de 10 mensagens por minuto; **o cabeçalho não autentica a identidade do usuário**.

Erros relevantes:

- `401`: cabeçalho `X-User-Id` ausente ou inválido.
- `404`: produto não encontrado.
- `422`: corpo ou parâmetros inválidos.
- `429`: limite de mensagens excedido.
- `502`: falha ou resposta inválida do provedor de IA.

## Documentação interativa

Com a API em execução:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## Estrutura do projeto

```text
alembic/                  Migrações do PostgreSQL
src/produts_agents/
  main.py                 Criação da aplicação FastAPI e registro das rotas
  routes/                 Endpoints de produtos e chat
  services/               Regras de negócio e fluxo do agente
  tools/                  Ferramentas de busca de produtos para o agente
  repositories/           Acesso a PostgreSQL, Redis e MongoDB
  models/                 Modelos de domínio e validação de entrada/saída
  scripts/                SQL para inserir produtos de exemplo
docker-compose.yml        Serviço PostgreSQL para desenvolvimento local
```
