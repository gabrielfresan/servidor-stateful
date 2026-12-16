# Carrinho de compras com recuperação de sessões

Um cliente coloca dois livros no carrinho. Outro coloca um mouse. O servidor salva os carrinhos e, segundos depois, cai. Quando volta, cada cliente consulta sua sessão pelo identificador original e encontra os itens do último salvamento. Este projeto permite experimentar essa falha pelo navegador ou reproduzi-la em um teste automatizado.

Trabalho final de Sistemas Distribuídos · FACOM/UFU · 2026/2

[Instalação](#instalação) · [Uso no navegador](#uso-no-navegador) · [Testes](#testes) · [API](#api) · [Configuração](#configuração) · [Documentos da entrega](#documentos-da-entrega)

## Documentos da entrega

- [Relatório técnico final (PDF)](docs/Relatorio_Tecnico_Final_SD.pdf). Apresenta a arquitetura, as evidências dos cinco requisitos e os resultados dos testes de recuperação.
- [Manual de execução e validação (Word)](docs/Manual_Execucao_Validacao.docx). Traz o roteiro para instalar o projeto e reproduzir os experimentos de sessão, expiração e recuperação. O repositório já é público e está disponível sem convite.
- [Resumo técnico em Markdown](docs/relatorio.md). Reúne as decisões de implementação e os resultados em uma leitura curta no GitHub.

## Instalação

Use Python 3.11 ou 3.12 e um navegador. Para obter o código, abra o repositório do grupo no GitHub e escolha **Code → Download ZIP**, extraia os arquivos e abra o terminal na pasta que contém este README e `requirements.txt`. Quem já recebeu a pasta extraída pode começar nela. O repositório é público. Para clonar pelo terminal sem precisar entrar no GitHub, execute os comandos abaixo.

```sh
git clone https://github.com/gabrielfresan/servidor-stateful.git
cd servidor-stateful
```

### Windows com PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m server.app
```

Com Python 3.12, troque `-3.11` por `-3.12`. Se o comando `py` não estiver disponível, confira `python --version` e use `python -m venv .venv`. Usar o executável diretamente dispensa alterar a política do PowerShell.

### Linux ou macOS

```sh
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m server.app
```

Se o Linux informar que `ensurepip` está ausente, instale o pacote de suporte a `venv` correspondente à versão do Python da distribuição. As dependências são instaladas uma vez por ambiente.

### Primeira execução

Abra [o carrinho](http://127.0.0.1:5000/) e deixe o terminal do servidor aberto. O endereço [de saúde](http://127.0.0.1:5000/health) deve responder com `{"status":"ok"}`. Use Ctrl+C para encerrar normalmente. Essa ação não força um salvamento extra.

## Uso no navegador

![Carrinho de Ana com dois livros no Microsoft Edge](docs/evidencias/M5/carrinho.png)

1. Crie uma sessão com o nome Ana. Adicione **livro**, quantidade **2**. O carrinho deve mostrar **livro × 2**.
2. Abra uma janela anônima, crie a sessão Bia e adicione **mouse**, quantidade **1**. Consulte as duas janelas. Cada cliente deve ver apenas seus itens.
3. Em Ana, remova uma unidade de livro. Restará uma. Remover a última tira o produto da lista. Remover mais do que existe exibe erro e preserva o estado.
4. Atualize a página. O navegador reutiliza o ID salvo naquela aba. Para observar a expiração, deixe a sessão sem operações por pelo menos 60 segundos e clique em **Consultar carrinho**. A interface avisa que a sessão expirou e permite criar outra.

O ID aparece em **Identificador da sessão**. Uma aba duplicada pode herdar o ID da original. Use janelas normal e anônima para demonstrar clientes independentes.

## Testes

A suíte cria os próprios clientes e usa arquivos temporários. O teste de falha escolhe uma porta local livre e encerra apenas o processo que ele mesmo iniciou. Pode ser executado com o servidor da interface aberto.

| Objetivo | Windows PowerShell | Linux ou macOS |
|---|---|---|
| Suíte completa | `.\.venv\Scripts\python.exe -m pytest -q` | `.venv/bin/python -m pytest -q` |
| Ver a recuperação real | `.\.venv\Scripts\python.exe -m pytest -s -v tests/test_crash.py::test_crash_between_checkpoints` | `.venv/bin/python -m pytest -s -v tests/test_crash.py::test_crash_between_checkpoints` |

**Resultado observado em Windows, com Python 3.11.15:** 10 testes aprovados. A duração varia por máquina.

### O que o teste de queda comprova

| Momento | Carrinho de Ana | Carrinho de Bia |
|---|---|---|
| Após o checkpoint automático | 2 livros | 1 mouse |
| Depois da operação seguinte | 2 livros e 1 teclado | 1 mouse |
| Após matar o processo e reiniciar | 2 livros | 1 mouse |

O teste aguarda o JSON conter os dois carrinhos antes de adicionar o teclado. Ele confere que o arquivo permaneceu idêntico até a interrupção e consulta os mesmos IDs após reiniciar. O teclado foi confirmado na memória, mas o próximo checkpoint ainda não tinha ocorrido. A perda desse item é o resultado esperado. Os testes cobrem também falha antes do primeiro checkpoint, expiração durante a parada e preservação do arquivo anterior diante de erro de gravação.

## API

| Método | Caminho | Entrada | Resultado |
|---|---|---|---|
| GET | `/health` | Nenhuma | 200 e estado do serviço |
| POST | `/api/sessions` | JSON com `cliente` | 201 e sessão com UUID |
| GET | `/api/cart` | Cabeçalho `X-Session-ID` | 200 e sessão atual |
| POST | `/api/cart/items` | ID no cabeçalho, JSON com `produto` e `quantidade` | 200 e carrinho atualizado |
| DELETE | `/api/cart/items` | Mesma entrada da adição | 200 e carrinho após remoção |

Exemplo completo no PowerShell, em outro terminal com o serviço aberto:

```powershell
$base = 'http://127.0.0.1:5000'
$s = Invoke-RestMethod "$base/api/sessions" -Method Post -ContentType 'application/json' -Body '{"cliente":"Ana"}'
$headers = @{'X-Session-ID' = $s.id}
$r = Invoke-RestMethod "$base/api/cart/items" -Method Post -Headers $headers -ContentType 'application/json' -Body '{"produto":"livro","quantidade":2}'
$r.carrinho | ConvertTo-Json -Compress
```

Saída esperada: `{"livro":2}`. O serviço retorna erros em JSON com a chave `erro`. Campos inválidos ou identificador malformado geram 400. Um UUID válido ausente ou expirado gera 404. A quantidade deve ser um inteiro positivo.

## Como funciona

O navegador mantém o UUID em `sessionStorage`. O Flask encaminha as operações ao `SessionStore`. Um lock protege os carrinhos e os horários de atividade. Uma thread elimina sessões vencidas e outra salva periodicamente uma cópia consistente em JSON. A inicialização restaura as sessões válidas antes de aceitar requisições. Veja a [arquitetura e as decisões](docs/relatorio.md).

## Configuração

| Variável | Padrão | Significado |
|---|---|---|
| `PORT` | 5000 | Porta HTTP local |
| `SESSION_TIMEOUT` | 60 | Segundos de inatividade até expirar |
| `SWEEP_INTERVAL` | 5 | Segundos entre varreduras |
| `CHECKPOINT_INTERVAL` | 10 | Segundos entre salvamentos |
| `CHECKPOINT_PATH` | `data/checkpoint.json` na raiz do projeto | Arquivo usado na gravação e na restauração |

Defina as variáveis antes de iniciar o servidor. No PowerShell use, por exemplo, `$env:PORT = '5001'`. No Linux/macOS use `PORT=5001 .venv/bin/python -m server.app`. Para o ensaio manual de queda, use timeout de 180 segundos e um arquivo de teste separado. O roteiro detalhado está na página 18 do [manual do grupo](docs/Manual_Servidor_Stateful.pdf).

## Problemas comuns

| Sintoma | O que conferir |
|---|---|
| Porta ocupada | Use outra porta e abra o novo endereço no navegador. |
| Sessão sumiu após reiniciar | Confira o caminho do checkpoint, se houve salvamento e quanto tempo a sessão ficou inativa. |
| JSON inválido na inicialização | Preserve o arquivo para diagnóstico. Restaure um backup válido ou selecione outro caminho para começar vazio. |
| Navegador perdeu conexão | Reinicie o servidor com o mesmo arquivo e clique em consultar na mesma aba. |
| Duas janelas mostram o mesmo carrinho | Confira os IDs e crie o segundo cliente em um contexto independente. |

## Trabalho em equipe

Comece em uma branch do grupo, crie uma branch curta para a mudança e rode a suíte antes de abrir o pull request. Use o diff para revisar somente os arquivos relacionados. Não envie ambientes virtuais nem checkpoints de clientes ao GitHub. A pasta `docs` contém os [contratos](docs/contratos.md), o relatório e as notas de M1 a M5.

Este protótipo roda em um processo local. O UUID identifica a sessão e não substitui autenticação. Múltiplos processos não compartilham a memória nem coordenam a escrita do checkpoint. A recuperação cobre a queda do processo com o disco preservado.
