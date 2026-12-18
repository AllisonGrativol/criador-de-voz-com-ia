# Criador de Voz com IA

![Criador de Voz com IA](assets/banner.svg)

<p align="center"><img src="assets/logo.svg" alt="Logotipo Criador de Voz com IA" width="120"></p>

Estúdio de síntese de fala a partir de texto, com consentimento e uso responsável.

> **Status:** MVP funcional testado em 2026-12-17. O núcleo (plano de fala,
> geração de SSML e síntese de WAV com motor gratuito do sistema) funciona
> só com a biblioteca padrão do Python. Não clona a voz de ninguém — veja os
> limites honestos abaixo.

## O que funciona hoje

- **Plano de fala**: divide o texto em frases, calcula pausas (vírgula,
  ponto, interrogação...), detecta ênfases marcadas com `**trecho**` e
  estima a duração da fala.
- **SSML válido**: gera o XML padrão de síntese de fala com `prosody`
  (velocidade e tom), `break` (pausas) e `emphasis` (ênfase).
- **Síntese de verdade**: detecta um motor gratuito instalado no sistema —
  `espeak-ng`, `espeak` ou `ffmpeg` com filtro flite — e gera um WAV real,
  com controle de voz, velocidade (`--velocidade`) e tom (`--tom`).
- **Sem motor, sem fingimento**: se nenhum motor existir, gera o SSML + plano
  de fala e explica como instalar um motor gratuito. Nunca gera um tom
  fingindo ser voz.

## Instalação

Python 3.11+, sem `pip` e sem dependências. Para sintetizar áudio, instale um
motor gratuito (um deles basta):

```bash
git clone https://github.com/AllisonGrativol/criador-de-voz-com-ia.git
cd criador-de-voz-com-ia
sudo apt install espeak-ng   # recomendado: tem voz em português (pt-br)
# alternativa: ffmpeg com filtro flite (vozes em inglês)
python3 src/main.py motores  # mostra o motor detectado
```

## Uso (exemplos reais, executados em 2026-12-17)

Neste computador o motor detectado foi o `ffmpeg-flite`, e o áudio foi
gerado de verdade (WAV de 3,77 s, 120558 bytes):

```bash
$ python3 src/main.py motores
Motor detectado: ffmpeg-flite (/usr/bin/ffmpeg)
Vozes: kal, kal16, awb, rms, slt | padrão: kal

$ python3 src/main.py sintetizar "Hello, this is a test. **Welcome** to my voice project!" --saida voz.wav --voz slt
Frases: 2 | Palavras: 10 | Duração estimada: 5.55s
  1. Hello, this is a test.  (pausa depois: 600ms)
  2. Welcome to my voice project!  (pausa depois: 700ms | ênfase: Welcome)
SSML salvo em: voz.ssml
Plano de fala salvo em: voz.plano.json
Áudio gerado: voz.wav (120558 bytes, motor ffmpeg-flite, voz slt)
```

Só o plano e o SSML, sem áudio:

```bash
python3 src/main.py plano "Olá, mundo! Isso é um **teste** de voz."
python3 src/main.py sintetizar --arquivo texto.txt --saida leitura.wav --voz pt-br --velocidade 1.1 --tom -2
```

## Limites honestos

- **Não clona voz e não treina modelo.** Apesar do nome do projeto, este MVP
  usa motores clássicos e gratuitos de texto-para-fala já instalados no
  sistema. Clonagem de voz a partir de amostras é uma ideia futura e só
  faria sentido com consentimento explícito da pessoa dona da voz.
- **Qualidade depende do motor**: as vozes do flite são em inglês (português
  sai com sotaque forte); para português de verdade, instale o `espeak-ng`
  e use `--voz pt-br`. Nenhum dos dois soa como voz humana natural.
- Sem motor instalado, **não há áudio** — só SSML + plano de fala e as
  instruções de instalação.
- Velocidade de 0.5 a 2.0 e tom de -12 a +12 semitons, aplicados conforme o
  suporte de cada motor.

## Testes

```bash
python3 -m unittest discover -s tests -v
# 11 testes, todos passando (sem depender de motor: detecção e síntese mockadas)
```

## Estrutura

```text
.
├── assets/banner.svg
├── docs/architecture.md
├── src/
│   ├── main.py  # CLI (sintetizar / plano / motores)
│   └── voz.py   # núcleo: plano de fala, SSML, detecção e uso do motor
├── tests/test_voz.py
├── .gitignore
├── LICENSE
├── PROMPT-MUSE.md
└── README.md
```

## Roadmap

- [x] Definir o menor caso de uso funcional
- [x] Implementar o núcleo com testes
- [x] Adicionar exemplo reproduzível de uso
- [x] Revisar segurança, privacidade e limites
- [ ] Suporte a mais motores locais gratuitos
- [ ] Estudar síntese neural local (só com vozes próprias ou consentidas)

## PROMPT PARA COLOCAR NO MUSE

Copie o texto abaixo e cole no Muse para ele instalar, implementar, testar e deixar esta ferramenta funcionando no seu computador:

```text
Muse, instale e deixe funcionando neste computador a ferramenta Criador de Voz com IA.

Repositório: https://github.com/AllisonGrativol/criador-de-voz-com-ia
O que ela é: Estúdio de síntese de fala a partir de amostras curtas, com consentimento e uso responsável.
Topics do projeto: python, tts, voice, ai, audio, educacao

Faça tudo, nesta ordem, sem pular etapa:

1. ANALISE O REPOSITÓRIO INTEIRO antes de programar: README.md, docs/architecture.md, descrição, topics e estrutura de pastas. Entenda qual é a ferramenta, para quem ela serve e qual é o menor funcionamento real e útil dela. Se algo estiver ambíguo, escolha a opção mais simples e segura e me diga o que escolheu.

2. IMPLEMENTE O CÓDIGO COMPLETO E FUNCIONAL dentro de src/, certinho e organizado: ponto de entrada claro (ex.: src/main.py ou CLI equivalente), código limpo e comentado em português onde ajudar, mensagens de erro claras, sem senha/token/dado pessoal no código, e requirements.txt ou pyproject.toml quando houver dependências (prefira biblioteca padrão e ferramentas gratuitas). Nada de código de mentira, função vazia ou "TODO" no caminho principal.

3. CRIE TESTES em tests/ cobrindo o caminho principal e os erros mais comuns, e RODE os testes até todos passarem. Se um teste falhar, corrija o código, não o teste só para passar.

4. INSTALE A FERRAMENTA NESTE COMPUTADOR: baixe/clone o repositório, instale as dependências, configure o que for preciso e deixe um comando ou atalho pronto para eu usar. Peça minha confirmação antes de instalar algo fora da pasta do projeto ou que peça permissão de administrador, e não apague meus arquivos.

5. DOCUMENTE INSTALAÇÃO E USO passo a passo no README, em português brasileiro simples, com exemplos reais de comando (entrada e saída esperada), para qualquer pessoa saber utilizar a ferramenta certinho sem precisar adivinhar nada. Atualize o README somente com o que foi realmente implementado e testado — nunca apresente como pronto algo que não funciona.

6. ORGANIZE AS IMAGENS: mantenha o banner em assets/banner.svg referenciado no topo do README e, quando fizer sentido, adicione diagrama ou imagem de exemplo em assets/ explicando o fluxo da ferramenta. Deixe a estrutura profissional: README, PROMPT-MUSE.md, docs/architecture.md, LICENSE, .gitignore, src/, tests/ e assets/.

RESPONSABILIDADE: respeite direitos autorais, privacidade, consentimento das pessoas e os termos de uso dos serviços envolvidos. Não implemente nada para burlar proteções, coletar dados de terceiros sem consentimento ou usar a ferramenta de forma abusiva.

7. VERIFIQUE EXECUTANDO DE VERDADE: rode a ferramenta com um exemplo real, mostre a saída, rode os testes de novo e só considere pronto quando funcionar. No final, me entregue um resumo curto: o que a ferramenta faz, onde ficou instalada, o comando para usar, o que foi testado e passou, e como desinstalar se eu quiser.

Meta: sair de repositório só organizado para ferramenta nota 10 — funcionando, testada, documentada e bonita.

AUTONOMIA TOTAL (prompt único): este é um super prompt de ponta a ponta — eu mando uma vez só e você faz tudo lá dentro, sem eu precisar mandar vários comandos depois. Não pare no meio, não faça perguntas desnecessárias e decida sozinho todos os detalhes razoáveis (estrutura, nomes de arquivos, biblioteca gratuita, formato de saída). Só pare e me pergunte se houver bloqueio real de permissão/segurança ou uma decisão que só eu posso tomar. Se uma etapa falhar, tente outra forma segura antes de desistir, e continue até a ferramenta estar funcionando e testada.
```

## Licença

MIT. Consulte `LICENSE`.
