# Arquitetura

Critérios AR-01 a AR-08. O objetivo é explicar como o sistema é formado, onde a estrutura falha e qual falha custa mais.

## 1. Descobrir a régua antes de medir

Nesta ordem:

1. **Declarada**: ADR, `ARCHITECTURE.md`, README, `AGENTS.md`, configuração de linter de fronteira. Aponte desvio como violação.
2. **Do framework**: Rails, Django, Laravel, Spring, Next. Aponte só desvio do próprio framework. Active Record juntar domínio e persistência é desenho, não falha. Django não tem `controllers/`.
3. **Inferida** das pastas e dos imports. Diga que é inferência.
4. **Nenhuma.** Aponte só problemas que independem de estilo: ciclo, erro engolido, hotspot, duplicação de regra, estado sem dono.

"Não usa hexagonal", "não tem camada de serviço" e "é monólito" não são achados. Um utilitário de 2 mil linhas sem camadas está certo.

| Estilo | Sinal forte | Sinal que desmente |
| --- | --- | --- |
| Camadas | Imports só descem: entrada, serviço, repositório | Repositório importa controller |
| Hexagonal | Interfaces no domínio, `adapters/`; domínio sem ORM nem HTTP | `domain/` importa o ORM |
| Monólito modular | Topo por domínio, um deploy, API por módulo | Um módulo importa os internals do outro |
| Microsserviços | Vários deploys, clientes HTTP ou fila, dados por serviço | Banco comum ou deploy conjunto obrigatório |
| Feature-Sliced | `app/ pages/ widgets/ features/ entities/ shared/`, só em frontend | Backend ou biblioteca: não se aplica |

Nome de pasta é indício fraco. Direção de import e fronteira de processo são indícios fortes.

## 2. Montar o mapa

Procure o que executa e o que guarda dados, não pastas: pontos de entrada (`main`, `bin`, `[project.scripts]`, `Program.cs`, `@SpringBootApplication`), implantação (Dockerfile, compose, k8s, Terraform, workflow de deploy), bancos, filas e APIs externas. Pacote de monorepo que não roda sozinho não é um componente à parte.

Trate o mapa como hipótese. Em um estudo com 17 sistemas Java, um agente recuperou a arquitetura com F1 de 0,604 e errou mais por omissão do que por invenção ([ESEM 2026](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ESEM.2026.62)). Escreva "encontrei estas integrações", não "estas são todas". Injeção de dependência, autoload, reflexão e filas não aparecem no grafo de imports.

## 3. Avaliar cada critério

**AR-01 Mapa que bate com o código.** Confira de 3 a 5 afirmações do documento contra o disco. Documento que contradiz o código é pior que documento ausente: média. Ausente em projeto pequeno: baixa. Documentação em wiki externa: `nao_verificado`.

**AR-02 Camadas respeitadas.** Use `dependencias_entre_pastas` e abra os imports na contramão. Procure SQL ou ORM em controller e tela, domínio importando framework web ou banco, regra de negócio em handler. Alta se por causa do desvio uma validação, permissão ou regra fica de fora. Média se o desvio é recorrente ou atinge o núcleo que o projeto declarou isolado. Baixa se é isolado.

**AR-03 Sem ciclos.** Ciclo entre módulos ou domínios: alta. Entre arquivos do mesmo módulo: baixa. Só de tipo: ignore (o coletor já descarta `import type` e `TYPE_CHECKING`). Import dentro de função costuma ser remendo de ciclo.

**AR-04 Concentração nos hotspots.** Cruze `hotspots`, `maiores_arquivos` e `mais_dependidos` e exija dois sinais além do tamanho. Depois leia: quantos motivos diferentes fazem esse arquivo mudar? Factory, contrato compartilhado, rotas, tradução e código gerado podem ser grandes sem ser falha. Limite de linhas é convenção: ferramentas usam 300 (ESLint), 600 (detekt), 750 e 1000 (Sonar). Não cite número como regra. Código ruim que ninguém toca tem prioridade baixa.

**AR-05 Regra em um só lugar.** `duplicacao` aponta blocos repetidos (`piores_pares`) e trechos com a mesma estrutura em que só mudam números, textos ou o nome da função (`parecidos`); interessa a cópia de **regra** (cálculo, validação, permissão). Duplicação acidental ou em teste não é achado. Média; alta se as cópias já divergiram e a diferença muda valor cobrado, permissão ou validação. Mostre a diferença. `acoplamento_de_mudanca` entre pastas sem relação óbvia é outro indício.

**AR-06 Fronteira verificada.** Conta como atendido só com três coisas: configuração, chamada no CI e nível de erro. `internal/` em Go, módulos Gradle e projetos .NET já impõem fronteira. Projeto de um módulo: não se aplica. Média quando há estilo declarado. Se já existe violação, não abra dois achados: junte ao de AR-02 e ponha a ferramenta em `evitar_retorno`.

| Stack | Ferramenta para a correção |
| --- | --- |
| JS/TS | dependency-cruiser; Nx `enforce-module-boundaries`; Steiger (Feature-Sliced) |
| Python | import-linter |
| Java, Kotlin | ArchUnit; Spring Modulith; Konsist |
| Go | pasta `internal/`; go-arch-lint; depguard |
| C# | NetArchTest; ArchUnitNET |
| PHP, Ruby | Deptrac; Packwerk |

Em código com violações, a regra entra com linha de base congelada: bloqueia as novas e reduz as antigas aos poucos. A mensagem da regra deve dizer como corrigir, porque o agente usa esse texto.

**AR-07 Erro tratado.** É a falha estrutural com melhor evidência de dano ([OSDI 2014](https://www.eecg.utoronto.ca/~stumm/Papers/Yuan-OSDI-14.pdf)). Parta de `erro-engolido` e procure a estratégia: tratador na fronteira, tipos de erro, timeout e nova tentativa em chamada externa, idempotência no que cobra ou grava. Pergunte em cada fluxo de dinheiro ou dado: se esta linha falhar, o que o sistema passa a acreditar? Captura genérica na fronteira (middleware, laço de worker, `main`) está correta. Crítica quando o sistema registra sucesso de algo que falhou e isso envolve dinheiro ou perda de dado.

**AR-08 Dono de estado, dados e configuração.** Estado mutável em variável de módulo (some no restart, diverge entre instâncias), duas aplicações escrevendo na mesma tabela, transação que começa em uma camada e termina em outra, leitura de variável de ambiente espalhada, valor de produção fixo. Web e worker do mesmo sistema no mesmo banco não é banco compartilhado.

## 4. Escrever a correção

Separe o remendo da trava: `passos` resolve a ocorrência e `evitar_retorno` impede a próxima (regra de import, lint, teste). Em refatoração de hotspot sem teste, o primeiro passo é sempre um teste que descreve o comportamento atual. Proponha uma extração por PR, começando pela responsabilidade que mais muda. Não proponha reescrita.
