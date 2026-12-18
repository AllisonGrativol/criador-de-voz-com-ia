#!/usr/bin/env python3
"""CLI do Criador de Voz com IA (somente biblioteca padrão do Python 3).

Comandos:
  sintetizar  gera SSML + plano de fala e, se houver motor no sistema
              (espeak-ng, espeak ou ffmpeg com flite), um WAV de verdade
  plano       mostra só o plano de fala e o SSML, sem sintetizar
  motores     mostra qual motor de síntese foi detectado neste computador
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voz  # noqa: E402


def _obter_texto(args: argparse.Namespace) -> str:
    if getattr(args, "arquivo", None):
        with open(args.arquivo, encoding="utf-8") as f:
            return f.read()
    if getattr(args, "texto", None):
        return " ".join(args.texto)
    raise ValueError("Informe o texto ou use --arquivo texto.txt.")


def _mostrar_plano(plano: dict) -> None:
    print(f"Frases: {len(plano['frases'])} | Palavras: {plano['total_palavras']} | "
          f"Duração estimada: {plano['duracao_estimada_segundos']}s")
    for i, frase in enumerate(plano["frases"], start=1):
        enfase = f" | ênfase: {', '.join(frase['enfases'])}" if frase["enfases"] else ""
        print(f"  {i}. {frase['texto']}  (pausa depois: {frase['pausa_apos_ms']}ms{enfase})")


def cmd_motores(args: argparse.Namespace) -> int:
    motor = voz.detectar_motor()
    if motor is None:
        print(voz.INSTRUCOES_INSTALACAO)
        return 1
    print(f"Motor detectado: {motor['nome']} ({motor['caminho']})")
    print(f"Vozes: {', '.join(motor['vozes'])} | padrão: {motor['voz_padrao']}")
    if motor["nome"] == "ffmpeg-flite":
        print("Aviso: as vozes do flite são em inglês; texto em português sai "
              "com sotaque forte. Para português de verdade, instale o espeak-ng.")
    return 0


def cmd_plano(args: argparse.Namespace) -> int:
    texto = _obter_texto(args)
    plano = voz.plano_de_fala(texto, velocidade=args.velocidade, tom=args.tom)
    _mostrar_plano(plano)
    if args.ssml:
        with open(args.ssml, "w", encoding="utf-8") as f:
            f.write(voz.gerar_ssml(texto, velocidade=args.velocidade, tom=args.tom))
        print(f"SSML salvo em: {args.ssml}")
    else:
        print("\n--- SSML ---")
        print(voz.gerar_ssml(texto, velocidade=args.velocidade, tom=args.tom))
    if args.plano_json:
        with open(args.plano_json, "w", encoding="utf-8") as f:
            json.dump(plano, f, ensure_ascii=False, indent=2)
        print(f"Plano salvo em: {args.plano_json}")
    return 0


def cmd_sintetizar(args: argparse.Namespace) -> int:
    texto = _obter_texto(args)
    plano = voz.plano_de_fala(texto, velocidade=args.velocidade, tom=args.tom)
    _mostrar_plano(plano)

    base = os.path.splitext(args.saida)[0]
    caminho_ssml = args.ssml or f"{base}.ssml"
    caminho_plano = args.plano_json or f"{base}.plano.json"
    with open(caminho_ssml, "w", encoding="utf-8") as f:
        f.write(voz.gerar_ssml(texto, velocidade=args.velocidade, tom=args.tom))
    with open(caminho_plano, "w", encoding="utf-8") as f:
        json.dump(plano, f, ensure_ascii=False, indent=2)
    print(f"SSML salvo em: {caminho_ssml}")
    print(f"Plano de fala salvo em: {caminho_plano}")

    if args.apenas_plano:
        print("Modo --apenas-plano: nenhum áudio foi gerado.")
        return 0
    try:
        resultado = voz.sintetizar(texto, args.saida, voz=args.voz,
                                   velocidade=args.velocidade, tom=args.tom)
    except voz.MotorAusente as erro:
        print(f"\n{erro}", file=sys.stderr)
        return 2
    print(f"Áudio gerado: {resultado['arquivo']} "
          f"({resultado['tamanho_bytes']} bytes, motor {resultado['motor']}, "
          f"voz {resultado['voz']})")
    return 0


def _argumentos_texto(p: argparse.ArgumentParser) -> None:
    p.add_argument("texto", nargs="*", help="texto para falar "
                   "(use **trecho** para ênfase)")
    p.add_argument("--arquivo", help="arquivo .txt com o texto")
    p.add_argument("--velocidade", type=float, default=1.0,
                   help="velocidade da fala, de 0.5 a 2.0 (padrão: 1.0)")
    p.add_argument("--tom", type=float, default=0.0,
                   help="tom em semitons, de -12 (grave) a +12 (agudo)")


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="criador-de-voz-com-ia",
        description="Cria fala a partir de texto: gera SSML e plano de fala e "
                    "sintetiza WAV com um motor gratuito do sistema "
                    "(espeak-ng/espeak/ffmpeg-flite), quando houver. Não "
                    "clona voz de ninguém.",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("sintetizar", help="gera SSML, plano e o áudio WAV")
    _argumentos_texto(p)
    p.add_argument("--saida", default="voz.wav", help="arquivo WAV de saída "
                   "(padrão: voz.wav)")
    p.add_argument("--voz", help="voz do motor (ex.: pt-br no espeak-ng; "
                   "kal, slt... no ffmpeg-flite)")
    p.add_argument("--ssml", help="onde salvar o SSML (padrão: junto do WAV)")
    p.add_argument("--plano-json", help="onde salvar o plano (padrão: junto do WAV)")
    p.add_argument("--apenas-plano", action="store_true",
                   help="gera só SSML e plano, sem tentar sintetizar áudio")
    p.set_defaults(func=cmd_sintetizar)

    p = sub.add_parser("plano", help="mostra plano de fala e SSML, sem áudio")
    _argumentos_texto(p)
    p.add_argument("--ssml", help="salvar o SSML neste arquivo")
    p.add_argument("--plano-json", help="salvar o plano neste arquivo JSON")
    p.set_defaults(func=cmd_plano)

    p = sub.add_parser("motores", help="mostra o motor de síntese detectado")
    p.set_defaults(func=cmd_motores)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)
    try:
        return args.func(args)
    except (FileNotFoundError, ValueError, RuntimeError) as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
