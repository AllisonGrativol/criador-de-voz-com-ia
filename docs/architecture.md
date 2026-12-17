# Arquitetura — Criador de Voz com IA

## Visão geral

Estúdio de síntese de fala a partir de amostras curtas, com consentimento e uso responsável.

## Componentes planejados

- Entrada e validação: preparo de amostras consentidas, síntese, controle de prosódia e exportação.
- Núcleo: regras isoladas da interface, para facilitar testes.
- Saída: resultados legíveis para pessoas e, quando fizer sentido, formato estruturado para automação.
- Observabilidade: logs sem segredos e mensagens acionáveis.

## Princípios

- Começar pelo menor fluxo completo.
- Não coletar nem enviar dados sem necessidade explícita.
- Falhar de forma segura e explicar o limite encontrado.
- Manter exemplos reproduzíveis e testes junto do código.
