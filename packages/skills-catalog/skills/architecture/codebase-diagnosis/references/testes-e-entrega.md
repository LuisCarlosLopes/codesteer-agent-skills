# Testes e entrega

Critérios TE-01 a TE-06 e EN-01 a EN-07.

## Testes

**TE-01 Testes das regras do negócio.** "Ter teste unitário" aqui quer dizer: testes rápidos, sem rede nem disco, das regras do sistema, que rodam com um comando e no CI. Pasta `tests/` com o exemplo do framework não conta. Não cobre proporção entre unitário e integração: avalie se a suíte é rápida, confiável e clara. Sem nenhum teste automatizado: crítica se o sistema mexe com dinheiro ou dado sensível em produção e você confirmou que não há outra verificação; alta nos demais casos. Só ponta a ponta: média.

**TE-02 Crítico e quente têm teste.** Cruze os dez primeiros `hotspots` e os fluxos de dinheiro, permissão e dados com os testes que os importam. Cobertura pode ser indireta: abra o teste de integração antes de afirmar que falta. "Hotspot sem teste" costuma ser o achado mais útil desta dimensão.

**TE-03 Verificam resultado.** `sem_assercao` é candidato, com muito falso positivo (em uma medição no Flask, 2 de 19 eram reais): asserção pode estar em função auxiliar ou fixture. Leia cada um. Procure também `assert True`, `toBeDefined()` como única verificação, `try/except` que esconde a falha e teste que simula o próprio código testado. Nunca publique a contagem bruta.

**TE-04 Desligados e focados.** `.only` versionado: alta, porque o CI fica verde rodando quase nada. `skip` condicional (sistema operacional, biblioteca opcional) é legítimo. `skip` sem motivo: baixa ou média.

**TE-05 Subconjunto rápido.** Existe comando para um arquivo ou caso? O script do projeto repassa argumentos? Qualquer teste exige subir banco? Referência: até 10 minutos no caminho do PR ([DORA](https://dora.dev/capabilities/continuous-integration/)) e cerca de 2 para o ciclo do agente. Duração não aparece nos arquivos: sem acesso ao CI, vira pergunta.

**TE-06 Determinística.** Lendo só se veem riscos: `sleep`, relógio e sorteio reais, rede externa, estado global, repetição automática configurada. Trate como baixa, salvo se a repetição automática esconder falhas: média.

Cobertura: não estime percentual lendo código. Diga "não medida" e liste os módulos sem teste. Número alto não prova qualidade; número baixo em área crítica é sinal confiável. Falta de teste de mutação nunca é falha.

## Entrega

**EN-01 Do clone ao sistema.** Siga o README no papel: cada comando, arquivo e variável existe? Há banco ou fila que sobe por compose, com dados de exemplo? Sem instrução nenhuma: alta. Comando inexistente: média. Compare também o que o código importa com o manifesto: driver de banco ou biblioteca que ninguém declarou impede a subida. Você não executou o setup, então escreva isso em `limites`.

**EN-02 Versões travadas.** Lockfile versionado, um só por ecossistema, e instalação congelada no CI (`npm ci`, `--frozen-lockfile`, `uv sync --locked`). Versão da linguagem em arquivo lido também pelo CI e pelo Dockerfile: divergência entre os três é o achado forte. Aplicação sem lockfile: alta. Biblioteca pode não versionar de propósito. Maven não tem lockfile nativo.

**EN-03 CI que falha de verdade.** Gatilho em `pull_request`, mesmo comando local, sem `|| true`, `continue-on-error` ou `--passWithNoTests`. Job pulado por `if:` conta como aprovado no GitHub. Ausência de CI, CI sem testes ou que ignora falha: alta. Para validador, scanner ou gerador do próprio projeto, leia o que ele cobre de fato: pasta que não é lida, variação que escapa, lista vazia que passa em silêncio. Workflow que publica ou grava na branch principal sem esperar os testes também conta. Obrigatoriedade do check mora na plataforma: `nao_verificado` ou pergunta ao time. Pode haver Jenkins ou pipeline em outro repositório.

**EN-04 Lint, formatação e tipos.** Configuração, script e passo no CI. Ferramenta configurada que nenhum job chama conta como `parcial`. Ausência total: média. Tipos em linguagem dinâmica: baixa, e sem prometer que o agente acerta mais (os estudos não mostram isso).

**EN-05 Paridade local.** O ideal é um comando que rode o mesmo do CI (`make check`, `pnpm verify`). Passo que só existe no YAML do CI é falha do ciclo de quem corrige, pessoa ou agente. Hook de pré-commit é conveniência, porque pode ser pulado; a garantia é o CI.

**EN-06 Variáveis de ambiente.** `sem_documentacao` lista o que o código lê e ninguém explica. Desconte o que a plataforma fornece. Validação por esquema na subida (Zod, pydantic-settings) cumpre o papel. Nunca abra o `.env` real para comparar.

**EN-07 Observável.** Log estruturado, erro registrado onde é capturado, identificador que liga as linhas de um pedido, endpoint de saúde. Agente de APM na plataforma não deixa rastro no repositório: pergunte. Biblioteca e linha de comando: não se aplica. Serviço em produção sem nenhum sinal: alta.
