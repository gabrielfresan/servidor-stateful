# Contratos comuns (manual, páginas 6–7)

Sessão: `{"id":"UUID","cliente":"Ana","criada_em":1790000000.0,"ultima_atividade":1790000000.0,"carrinho":{"livro":2}}`.

M2: SessionStore(timeout=60, clock=time.time). create/get/add/remove retornam cópias; get/add/remove renovam atividade apenas em operação válida. SessionNotFound para sessão ausente ou expirada; ValueError para entrada inválida. expire retorna IDs removidos. snapshot retorna dicionário com cópia profunda de sessões válidas. restore substitui estado por sessões válidas e retorna contagem. Todas as operações de estado sob o mesmo lock. Expiração: agora - ultima_atividade >= timeout. Snapshot e restore não renovam atividade. M3 e M4 nunca acessam o dicionário diretamente.

| Método e rota | Entrada | Sucesso |
|---|---|---|
| GET /health | nenhuma | 200 status ok |
| POST /api/sessions | cliente | 201 sessão |
| GET /api/cart | X-Session-ID | 200 sessão |
| POST /api/cart/items | X-Session-ID, produto, quantidade | 200 sessão |
| DELETE /api/cart/items | mesmos campos | 200 sessão |

JSON de erro: {"erro":"mensagem"}. 400 para entrada inválida ou token ausente; 404 sessão inexistente/expirada; 503 indisponibilidade. Quantidade inteira positiva, sem booleanos. Remoção excessiva inválida. UUID não é autenticação de produção.

Checkpoint: {"versao":1,"salvo_em":1790000010.0,"sessoes":{}}. M4 valida integralmente antes de restore; ausência retorna 0; corrupção interrompe inicialização sem sobrescrever. Gravação em temporário no mesmo diretório, flush, fsync e os.replace. Uma única thread escritora.

M3 start_timeout(store, interval, stop_event); M4 start_checkpoint(store, path, interval, stop_event). Retornam thread iniciada; Event.wait(interval). M1 carrega antes de iniciar threads, sinaliza e aguarda no encerramento. Sem reloader, múltiplos workers ou checkpoint final automático.
