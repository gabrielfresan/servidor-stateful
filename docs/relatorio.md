# Recuperação de carrinhos por checkpoint

## Objetivo e hipótese

Preservar sessões individuais entre requisições e recuperar, após a queda do servidor, o último estado persistido das sessões ainda válidas. Se uma alteração foi respondida ao cliente depois do último checkpoint, a hipótese é que ela se perca na queda. Duas operações sobre carrinhos distintos devem continuar isoladas antes e depois da falha.

## Arquitetura e decisões

Um processo Flask atende os clientes HTTP e mantém as sessões em RAM. O navegador apresenta o UUID original em cada requisição. A cópia devolvida ao cliente não permite modificar o dicionário interno. Leituras válidas renovam a atividade, portanto a interface consulta apenas quando o usuário abre a página ou solicita uma operação. Uma consulta automática contínua impediria observar o timeout.

O armazenamento usa exclusão mútua para que uma sequência de leitura e atualização de quantidade seja indivisível. A cópia profunda do estado acontece sob o mesmo lock; a gravação ocorre fora dele para liberar as operações dos clientes. A varredura remove sessões inativas. Cada acesso também verifica o prazo para que o intervalo da varredura não estenda a validade.

O checkpoint contém versão, instante de gravação e sessões. Um temporário no mesmo diretório recebe o JSON e é sincronizado antes da substituição por os.replace. Assim, uma falha na construção do novo arquivo preserva a versão anterior. No reinício, toda a estrutura é validada antes da substituição do estado em memória. A recuperação mantém os UUIDs e a atividade original, descartando sessões vencidas durante a parada.

## Método e resultados

A suíte exercita os módulos com relógio controlado, operações concorrentes, respostas HTTP e falhas de escrita injetadas. O experimento principal abre um servidor em subprocesso e dois clientes HTTP independentes. Aguarda o checkpoint automático, adiciona um teclado, mata o processo, confere que o arquivo não mudou e inicia outro processo sobre o mesmo caminho.

Na execução local de 09/12/2026, Windows e Python 3.11.15, dez testes passaram. Após reiniciar, Ana recuperou dois livros e Bia recuperou um mouse. A consulta com o ID original de Ana não retornou o teclado, embora sua inclusão tivesse sido confirmada antes da queda. O ensaio de concorrência somou cem operações sem perder incrementos. Uma sessão que atingiu o timeout durante a parada foi descartada no restore. Em erro simulado de substituição do arquivo, o checkpoint anterior permaneceu idêntico.

## Limitações e conclusão

A durabilidade depende do último salvamento concluído. Se o disco falhar, este projeto não possui uma segunda cópia em outra máquina. Um intervalo menor entre checkpoints reduz a janela usual de perda e eleva a frequência de cópias e escritas. Uma falha persistente de gravação pode estender a janela além do intervalo configurado. Os resultados demonstram recuperação de processo e isolamento de clientes dentro desse escopo.

## Referências e reprodução

- [Manual do projeto](Manual_Servidor_Stateful.pdf) e [contratos da equipe](contratos.md).
- [Python, threading](https://docs.python.org/3/library/threading.html) e [operações de arquivos](https://docs.python.org/3/library/os.html).
- [Flask, testes de aplicações](https://flask.palletsprojects.com/en/stable/testing/).
- [Instalação, comandos e resultados esperados](../README.md).
