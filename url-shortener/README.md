# URL shortener

Projeto de estudo em Python com FastAPI, organizado por módulos de funcionalidade.
O fluxo de persistência usa `async`/`await`, SQLAlchemy async e psycopg 3.

## Estrutura modular

```text
shortener/
  router.py                # POST /short e GET /get_original_url/{short_code}
  services.py              # criação e consulta de links
  repository.py            # contrato de persistência e implementação PostgreSQL
  in_memory_repository.py  # armazenamento para testes e exemplos
  schemas.py               # request, resposta e validação de URLs
  models.py                # tabela links no SQLAlchemy
  dependencies.py          # composição e injeção das dependências
  encoding.py              # conversão Base62
  id_generator.py          # gerador Snowflake
health/
  router.py                # GET /health
  services.py              # consulta de saúde do banco
  dependencies.py
database/
  base.py                  # metadata compartilhada pelos modelos
  config.py                # .env e URL de conexão
  session.py               # engine async, sessões e encerramento
common/
  exceptions.py
  schemas.py               # respostas de erro
  exception_handlers.py
main.py                    # montagem da aplicação
migrations/                # histórico Alembic existente
tests/
```

O fluxo do encurtador é `router → ShortenerService → repository`. Cada módulo
reúne os arquivos da própria funcionalidade. As camadas DDD e os casos de uso
separados foram substituídos por serviços com métodos diretos; URLs e códigos
são strings, com validação de URLs nos schemas e na entrada do serviço.

As rotas, os formatos de resposta e a tabela `links` continuam compatíveis com
a versão anterior. Não é necessária uma nova migração de banco para esta
reorganização. Decisão: [ADR 0006](docs/adr/0006-feature-modules.md).

## Instalação e banco de dados

Requer Python 3.14 ou superior, uv e Docker com Compose. A API roda localmente e
o PostgreSQL 17 roda no Docker.

```sh
cp .env.example .env
uv sync
docker compose up -d --wait postgres
uv run alembic upgrade head
uv run fastapi dev
```

O Compose usa um volume nomeado para preservar os dados e publica o PostgreSQL
em `127.0.0.1:5433` (porta interna `5432`). API e Alembic carregam o `.env`;
variáveis já exportadas no ambiente têm precedência. Os valores de desenvolvimento são:

| Variável | Padrão |
| --- | --- |
| `POSTGRES_HOST` | `localhost` |
| `POSTGRES_PORT` | `5433` |
| `POSTGRES_DB` | `url_shortener` |
| `POSTGRES_USER` | `url_shortener` |
| `POSTGRES_PASSWORD` | `url_shortener` |
| `SNOWFLAKE_WORKER_ID` | `0` |

Opcionalmente, `DATABASE_URL` sobrescreve a conexão da API e do Alembic; aceita
`postgresql://` ou `postgresql+psycopg://`. Ela não altera a configuração do
container. Ao mudar usuário, senha ou banco do Compose, mantenha essa URL
compatível. As variáveis de inicialização do PostgreSQL só se aplicam a volumes
novos; editar o `.env` não altera usuários e bancos de um volume existente.

Para parar o banco preservando o volume:

```sh
docker compose down
```

## Testar as rotas

```sh
curl -i -X POST http://127.0.0.1:8000/short \
  -H 'Content-Type: application/json' \
  -d '{"original_url":"https://example.com/path"}'
```

A rota responde com HTTP `201` e um JSON com `id`, `original_url` e `short_code`.
URLs inválidas retornam `422`. A documentação interativa fica em
http://127.0.0.1:8000/docs.

Os links são salvos no PostgreSQL e sobrevivem a reinícios da API. O gerador
Snowflake é reutilizado entre requisições no mesmo processo. Use um único processo
com `SNOWFLAKE_WORKER_ID=0` para desenvolvimento local; processos adicionais
precisam de IDs exclusivos.

`GET /get_original_url/{short_code}` consulta a URL original com `await` e retorna
um redirect `302` para ela. Códigos inexistentes retornam `404` com o envelope
padronizado de erro.

```sh
curl -i http://127.0.0.1:8000/get_original_url/SEU_CODIGO
```

```sh
curl -i http://127.0.0.1:8000/health
```

`GET /health` consulta o banco com `SELECT 1`: retorna `200` com
`{"status":"ok","database":"up"}` ou `503` com o erro padronizado
`DATABASE_UNAVAILABLE`. O healthcheck do container também
executa `SELECT 1` via `psql`. Essas consultas verificam acesso ao banco; não
verificam se as migrações foram aplicadas.

## Tratamento de erros

Os handlers globais em `common/exception_handlers.py` cobrem erros da rota,
das dependências e da validação do request. O retorno tem o formato:

```json
{
  "detail": {
    "code": "DATABASE_UNAVAILABLE",
    "message": "Banco de dados temporariamente indisponível."
  }
}
```

| Situação | HTTP | Código |
| --- | --- | --- |
| Request inválido ou JSON malformado | 422 | `VALIDATION_ERROR` |
| Conexão indisponível ou pool esgotado | 503 | `DATABASE_UNAVAILABLE` |
| Relógio do gerador Snowflake voltou | 503 | `ID_GENERATION_UNAVAILABLE` |
| Outras falhas do repositório | 500 | `STORAGE_ERROR` |
| Erro inesperado, inclusive resposta inválida | 500 | `INTERNAL_ERROR` |
| Erro HTTP, como rota inexistente | Status original | `HTTP_404`, `HTTP_405`, etc. |

Erros `422` incluem `detail.details`, uma lista com `location`, `code` e `message`
dos campos inválidos. O retorno não inclui o input, o body completo nem o `ctx`
do Pydantic. Status e headers de exceções HTTP são preservados, inclusive `Allow`,
`WWW-Authenticate` e `Retry-After`. Exceções HTTP `4xx` também podem definir um
`detail` com `code` e `message` públicos.

Falhas internas têm mensagens públicas fixas; traceback e causa original ficam
nos logs do servidor. O repositório traduz erros do SQLAlchemy para exceções em
`common/exceptions.py`. Violações de unicidade de códigos gerados internamente
são falhas do servidor (`500`), sem tratá-las como indisponibilidade do banco.
Os esquemas de erro estão documentados no OpenAPI em `/docs`.

Ao testar o fallback para erros inesperados, use
`TestClient(app, raise_server_exceptions=False)` para inspecionar o JSON `500`;
o Starlette relança essas exceções depois de enviar a resposta.

Decisão: [ADR 0004](docs/adr/0004-standardized-exception-handling.md).

## Migrações e testes

O esquema é gerenciado pelo Alembic; a API não cria tabelas automaticamente.
A migração inicial cria `links` com UUID como chave primária, URL original em
texto e `short_code` de até 11 caracteres com unicidade sensível a maiúsculas.
O repositório usa `AsyncEngine`, `async_sessionmaker` e `AsyncSession` do
SQLAlchemy com psycopg 3, uma sessão por operação e rollback automático em caso
de falha. Sessões não são compartilhadas entre tarefas concorrentes. O
healthcheck também aguarda a consulta com `await`, e o lifespan aguarda o
fechamento do pool no encerramento da API.

A dependência `sqlalchemy[asyncio]` instala o suporte necessário, incluindo
`greenlet`. As URLs de conexão continuam iguais; `create_async_engine` seleciona
o modo assíncrono do psycopg. As migrações online usam esse engine e executam os
callbacks do Alembic via `run_sync`; os arquivos de migração continuam com
`def upgrade()` e `def downgrade()`.

```sh
uv run alembic current
uv run alembic revision --autogenerate -m "describe change"
uv run alembic upgrade head
uv run alembic check
```

Revise as migrações geradas antes de aplicá-las. `uv run alembic downgrade -1`
reverte a última migração; reverter a inicial remove a tabela de links.

Testes isolados, sem precisar de banco:

```sh
uv run python -m unittest discover -s tests -v
uv run ruff check .
uv run ruff format --check .
```

Para executar também os testes de integração com PostgreSQL:

```sh
TEST_DATABASE_URL=postgresql+psycopg://url_shortener:url_shortener@localhost:5433/url_shortener \
  uv run python -m unittest discover -s tests -v
```

Os testes de integração criam e removem um schema exclusivo, sem alterar as
tabelas da aplicação. Precisam de permissão para criar schemas e validam
persistência, unicidade, rollback, operações concorrentes, migrações de ida/volta
e as rotas reais. Usam `IsolatedAsyncioTestCase` e HTTPX `AsyncClient` para manter
as consultas e as requisições no mesmo event loop. `make test` executa a mesma
suíte; `make lint` e `make format` usam Ruff, instalado pelo grupo `dev` do uv.

Decisão: [ADR 0005](docs/adr/0005-async-database-access.md).

## Geração de short_code

`ShortenerService` recebe um repositório e um gerador de IDs por injeção.
O gerador Snowflake combina timestamp, worker e sequência; o serviço converte
o inteiro completo para Base62, salva o link e o retorna. O UUID do link
continua sendo gerado independentemente.

```python
import asyncio

from shortener.id_generator import SnowflakeIdGenerator
from shortener.in_memory_repository import InMemoryLinkRepository
from shortener.services import ShortenerService


async def main() -> None:
    # Crie uma vez por processo e reutilize o gerador entre chamadas.
    repository = InMemoryLinkRepository()
    generator = SnowflakeIdGenerator(worker_id=0)
    service = ShortenerService(repository, generator)
    link = await service.create_link("https://example.com")
    print(link.short_code)


asyncio.run(main())
```

- Os métodos do serviço e dos repositórios devem ser chamados com `await`,
  inclusive no adaptador em memória. Validações, codificação Base62 e fábricas
  de dependências continuam síncronas porque não fazem I/O. O gerador Snowflake
  continua seguro entre threads; o serviço o chama via `asyncio.to_thread`
  para que suas esperas e seu lock não bloqueiem o event loop.
- Cada processo gerador precisa de um `worker_id` exclusivo entre 0 e 1023,
  inclusive quando há vários workers do Uvicorn. O exemplo com `0` pressupõe
  um único processo. Não crie um gerador novo por requisição.
- Todos os geradores devem usar a mesma epoch fixa: 2025-01-01 UTC por padrão.
  Não altere a epoch depois de começar a gerar códigos.
- O gerador suporta até 4096 IDs por milissegundo por worker pelo formato;
  isso não representa uma medição de desempenho da implementação em Python.
  Ao esgotar a sequência, aguarda o próximo milissegundo.
- Relógio voltando gera `ClockMovedBackwardsError`. A geração pode continuar
  quando o relógio alcançar o último timestamp utilizado.
- O estado fica em memória. Ao reiniciar ou reutilizar um worker, garanta que
  o relógio esteja estritamente à frente de todos os timestamps usados pelo
  dono anterior. Alocação de workers, leases e persistência desse limite devem
  ser resolvidos na implantação; esta implementação não os oferece.
- Os códigos têm até 11 caracteres, distinguem maiúsculas de minúsculas e não
  devem ser truncados. Base62 é reversível e não torna os IDs imprevisíveis.
- Um repositório persistente deve garantir `UNIQUE(short_code)`, com comparação
  sensível a maiúsculas/minúsculas. Duplicatas indicam um problema de configuração
  de workers ou relógio e devem ser investigadas.

Decisões arquiteturais: [erros HTTP](docs/adr/0004-standardized-exception-handling.md),
[acesso async](docs/adr/0005-async-database-access.md) e
[módulos por funcionalidade](docs/adr/0006-feature-modules.md).
Os caminhos de camadas nos ADRs anteriores são históricos.

Referências: [SQLAlchemy — asyncio](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html),
[Alembic — asyncio](https://alembic.sqlalchemy.org/en/latest/cookbook.html#using-asyncio-with-alembic) e
[imagem oficial do PostgreSQL](https://hub.docker.com/_/postgres).
