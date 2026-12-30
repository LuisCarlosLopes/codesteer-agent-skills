# Esquema de achados.json

Contrato entre a análise e `scripts/gerar-relatorio.py`. O script recusa o arquivo se algo aqui não for cumprido e lista o que corrigir. Texto em pt-BR; entre crases vira código; nenhum outro HTML ou Markdown é interpretado.

## Raiz

```json
{
  "projeto": { "nome": "", "commit": "", "branch": "", "stack": "", "tamanho": "" },
  "resumo": {
    "manchete": "Conclusão em uma frase, com o que decide o próximo passo",
    "texto": "2 a 4 frases: estado geral, maior risco, por onde começar",
    "por_dimensao": { "agentes": "", "arquitetura": "", "seguranca": "", "testes": "", "entrega": "" }
  },
  "criterios": [ { "id": "AG-01", "status": "atende", "nota": "O que foi observado" } ],
  "achados": [],
  "proximos_passos": [],
  "arquitetura": {},
  "pontos_fortes": [ "O que funciona e não deve ser mexido" ],
  "perguntas": [ { "pergunta": "O que só o time sabe e pode mudar uma severidade ou o plano", "recomendacao": "O que você faria" } ],
  "limites": [ "O que não foi verificado e por quê" ]
}
```

- `criterios`: um item para **cada** id de `criterios.json`. `status`: `atende`, `parcial`, `nao_atende`, `nao_verificado`, `nao_se_aplica`.
- Critério de peso 3 com `nao_atende` precisa ser citado por algum achado. Critério citado por achado médio ou mais grave não pode estar como `atende`.

## Achado

```json
{
  "id": "SEG-01",
  "titulo": "Chave live da Stripe está no código",
  "dimensao": "seguranca",
  "criterios": ["SE-01"],
  "severidade": "critica",
  "confianca": "confirmado",
  "esforco": "P",
  "descricao": "`app/infra/config.py` define `STRIPE_KEY` com uma chave de produção em texto claro, versionada desde o commit `6302072`.",
  "impacto": "Quem tem acesso ao repositório, ou a uma cópia antiga dele, consegue cobrar e estornar em nome da empresa.",
  "evidencias": [
    { "arquivo": "app/infra/config.py", "linha": 3, "trecho": "STRIPE_KEY = \"[REDACTED]\"" },
    { "arquivo": "deploy/credenciais.json", "commit": "6302072", "observacao": "Removido depois, mas continua no histórico" }
  ],
  "correcao": {
    "passos": [
      "Revogue a chave no painel da Stripe e gere outra. Isso vem antes de qualquer commit.",
      "Leia a chave nova de `STRIPE_KEY` no ambiente e falhe na subida se ela faltar."
    ],
    "exemplo": "STRIPE_KEY = os.environ[\"STRIPE_KEY\"]",
    "evitar_retorno": "Varredura de segredos no pre-commit e no CI, com histórico completo.",
    "como_verificar": "A chave antiga responde 401 e `gitleaks git .` não acusa novas ocorrências."
  },
  "referencias": ["https://..."]
}
```

| Campo | Regra |
| --- | --- |
| `id` | Prefixo da dimensão e número: `AGE-`, `ARQ-`, `SEG-`, `TES-`, `ENT-`. Único |
| `dimensao` | `agentes`, `arquitetura`, `seguranca`, `testes`, `entrega` |
| `criterios` | Os que a falha reprova. Pode ficar `[]` quando nenhum cobre a falha: a lista de critérios não limita o que é falha |
| `severidade` | `critica`, `alta`, `media`, `baixa` |
| `confianca` | `confirmado` (você leu o código), `provavel` (indício forte), `a_verificar` (depende do time). Crítica exige `confirmado` |
| `esforco` | `P` até 1 dia, `M` até 1 semana, `G` mais de 1 semana |
| `correcao.passos` | Específicos deste repositório, na ordem de execução |
| `correcao.como_verificar` | Comando ou observação que prova a correção |
| `correcao.evitar_retorno` | Regra, teste ou trava que impede a falha de voltar. Obrigatório em crítica e alta |
| `referencias` | Opcional. Só URL que você abriu ou que consta nas referências da skill |

### Evidência

| Situação | Campos |
| --- | --- |
| Está num arquivo | `arquivo`, `linha`, `trecho` (até ~6 linhas). O script abre o arquivo e confere os três |
| Segredo | Igual, com o valor trocado por `[REDACTED]`. O script confere o texto em volta |
| Texto hostil dirigido a agentes | `arquivo`, `linha` e `observacao` com o que ele tenta fazer, em suas palavras. Sem `trecho` |
| Só no histórico | `arquivo` e `commit` |
| Falta um arquivo | `arquivo` esperado e `"ausente": true` |
| Fato medido, sem linha única | `observacao` (ex.: "0 de 14 testes cobrem `app/pagamento`") |

## Próximo passo

```json
{ "horizonte": "agora", "acao": "Revogar e trocar as 4 credenciais expostas", "achados": ["SEG-01", "SEG-02"], "esforco": "P", "responsavel": "Quem administra Stripe e AWS" }
```

`horizonte`: `agora` (até 6 ações), `em_seguida`, `depois`. Todo achado crítico precisa de uma ação em `agora`; se a correção leva dias, essa ação é a contenção ("Manter uma instância só e não reiniciar com pedido em aberto") e a correção completa fica em `em_seguida`. Primeiro o que estanca dano, depois o que torna o resto seguro (CI, testes nos hotspots), por fim refatoração. `responsavel` é papel, não nome de pessoa. Uma ação pode resolver vários achados: agrupe pelo trabalho, não repita a lista de falhas. Todo achado crítico ou alto precisa estar em alguma ação.

## Arquitetura

```json
{
  "estilo_declarado": "Camadas com domínio isolado (`docs/arquitetura.md`)",
  "estilo_observado": "Camadas nas pastas, sem isolamento: o domínio acessa o banco",
  "resumo": "2 a 4 frases: como o sistema é formado, por onde o pedido entra e sai, onde a estrutura falha",
  "componentes": [
    { "id": "api", "nome": "API HTTP", "caminho": "app/api", "papel": "Rotas e autenticação", "nivel": 0 },
    { "id": "dominio", "nome": "Domínio", "caminho": "app/domain", "papel": "Regras de pedido", "nivel": 2 }
  ],
  "dependencias": [
    { "de": "api", "para": "dominio", "tipo": "ok" },
    { "de": "dominio", "para": "infra", "tipo": "violacao", "nota": "`pedido.py` importa `cliente_repo`" }
  ]
}
```

De 4 a 10 componentes, com `nome` de até 24 caracteres, no máximo 4 por `nivel` (0 é a entrada; números maiores ficam abaixo). `violacao` só quando contraria uma regra que o projeto declarou ou um ciclo. Sem regra declarada, registre a dependência como `ok` e discuta no achado.
