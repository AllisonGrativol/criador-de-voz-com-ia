"""Núcleo do Criador de Voz com IA (MVP honesto).

O que este núcleo faz de verdade, só com a biblioteca padrão:
  * monta um plano de fala (frases, pausas, ênfase, duração estimada);
  * gera SSML válido a partir do texto;
  * detecta um motor de síntese instalado no sistema (espeak-ng, espeak ou
    ffmpeg com filtro flite) e sintetiza um WAV de verdade com ele.

O que ele NÃO faz: clonar a voz de uma pessoa a partir de amostras, treinar
modelo, nem gerar voz "de IA" própria. Sem motor instalado, ele entrega o
SSML + plano de fala e explica como instalar um motor gratuito — nunca gera
um tom fingindo ser voz.
"""
from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
import tempfile
from xml.sax.saxutils import escape as xml_escape

VOZES_FLITE = ["kal", "kal16", "awb", "rms", "slt"]

INSTRUCOES_INSTALACAO = (
    "Nenhum motor de síntese de voz foi encontrado neste computador.\n"
    "Instale um motor gratuito e rode de novo, por exemplo:\n"
    "  Ubuntu/Debian/Zorin:  sudo apt install espeak-ng\n"
    "  (alternativa)         sudo apt install ffmpeg   # usa o filtro flite, se presente\n"
    "Enquanto isso, o SSML e o plano de fala foram gerados normalmente."
)


class MotorAusente(RuntimeError):
    """Nenhum motor de síntese disponível no sistema."""


# --------------------------------------------------------------------------
# Plano de fala e SSML
# --------------------------------------------------------------------------

def dividir_frases(texto: str) -> list[str]:
    texto = re.sub(r"\s+", " ", texto.strip())
    if not texto:
        return []
    partes = re.findall(r"[^.!?…]+[.!?…]*", texto)
    return [p.strip() for p in partes if p.strip()]


def _pausa_apos(frase: str) -> int:
    if frase.endswith(("!", "?")):
        return 700
    if frase.endswith(("…", "...")):
        return 800
    if frase.endswith("."):
        return 600
    return 400


def plano_de_fala(texto: str, velocidade: float = 1.0, tom: float = 0.0) -> dict:
    """Plano de fala: frases, pausas internas, ênfases e duração estimada.

    ``velocidade`` 1.0 = normal (~150 palavras/min); ``tom`` em semitons
    (-12 grave .. +12 agudo). Trechos entre **asteriscos** viram ênfase.
    """
    if not texto.strip():
        raise ValueError("Texto vazio: nada para falar.")
    if not 0.5 <= velocidade <= 2.0:
        raise ValueError("Velocidade deve ficar entre 0.5 e 2.0.")
    if not -12 <= tom <= 12:
        raise ValueError("Tom deve ficar entre -12 e +12 semitons.")

    frases = []
    total_palavras = 0
    total_pausas_ms = 0
    for frase in dividir_frases(texto):
        limpa = frase.replace("**", "")
        palavras = len(re.findall(r"\S+", limpa))
        total_palavras += palavras
        pausas_internas = (
            limpa.count(",") * 250 + limpa.count(";") * 350 + limpa.count(":") * 350
        )
        pausa_final = _pausa_apos(frase)
        total_pausas_ms += pausas_internas + pausa_final
        frases.append({
            "texto": limpa,
            "palavras": palavras,
            "enfases": re.findall(r"\*\*(.+?)\*\*", frase),
            "pausa_interna_ms": pausas_internas,
            "pausa_apos_ms": pausa_final,
        })
    palavras_por_minuto = 150 * velocidade
    duracao_fala = total_palavras / palavras_por_minuto * 60 if total_palavras else 0
    return {
        "velocidade": velocidade,
        "tom_semitons": tom,
        "total_palavras": total_palavras,
        "frases": frases,
        "duracao_estimada_segundos": round(duracao_fala + total_pausas_ms / 1000, 2),
    }


def gerar_ssml(texto: str, velocidade: float = 1.0, tom: float = 0.0,
               idioma: str = "pt-BR") -> str:
    """Gera SSML (Speech Synthesis Markup Language) a partir do texto."""
    plano = plano_de_fala(texto, velocidade=velocidade, tom=tom)
    rate = f"{int(round(velocidade * 100))}%"
    pitch = f"{tom:+.0f}st" if tom else "default"
    linhas = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
        f'xml:lang="{idioma}">',
        f'  <prosody rate="{rate}" pitch="{pitch}">',
    ]
    frases_brutas = dividir_frases(texto)
    for frase_bruta, frase in zip(frases_brutas, plano["frases"]):
        corpo = xml_escape(frase_bruta)
        corpo = re.sub(r"\*\*(.+?)\*\*",
                       r'<emphasis level="strong">\1</emphasis>', corpo)
        corpo = corpo.replace(",", ',<break time="250ms"/>')
        corpo = corpo.replace(";", ';<break time="350ms"/>')
        linhas.append(f"    <s>{corpo}</s>")
        linhas.append(f'    <break time="{frase["pausa_apos_ms"]}ms"/>')
    linhas += ["  </prosody>", "</speak>", ""]
    return "\n".join(linhas)


# --------------------------------------------------------------------------
# Detecção e uso do motor de síntese do sistema
# --------------------------------------------------------------------------

def _ffmpeg_tem_flite(caminho_ffmpeg: str) -> bool:
    try:
        resultado = subprocess.run(
            [caminho_ffmpeg, "-hide_banner", "-filters"],
            capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return bool(re.search(r"\bflite\b", resultado.stdout))


def detectar_motor() -> dict | None:
    """Procura um motor de síntese instalado. Retorna None se não houver."""
    for nome in ("espeak-ng", "espeak"):
        caminho = shutil.which(nome)
        if caminho:
            return {"nome": nome, "caminho": caminho,
                    "vozes": ["pt-br", "pt", "en"], "voz_padrao": "pt-br"}
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg and _ffmpeg_tem_flite(ffmpeg):
        return {"nome": "ffmpeg-flite", "caminho": ffmpeg,
                "vozes": list(VOZES_FLITE), "voz_padrao": "kal"}
    return None


def _comando_espeak(motor: dict, texto: str, saida: str, voz: str,
                    velocidade: float, tom: float) -> list[str]:
    palavras_min = int(round(175 * velocidade))  # padrão do espeak: 175 ppm
    pitch = max(0, min(99, int(round(50 + tom * 2))))  # escala 0..99
    return [motor["caminho"], "-v", voz, "-s", str(palavras_min),
            "-p", str(pitch), "-w", saida, texto]


def _comando_flite(motor: dict, arquivo_texto: str, saida: str, voz: str,
                   velocidade: float, tom: float) -> list[str]:
    # textfile evita problemas de escape do texto dentro do filtro.
    caminho = arquivo_texto.replace("\\", "/").replace(":", "\\:")
    filtros = [f"flite=textfile={caminho}:voice={voz}"]
    if tom:
        # Sobe/desce o tom reamostrando; o atempo compensa a duração.
        fator = 2 ** (tom / 12)
        filtros.append(f"asetrate=8000*{fator:.4f}")
        filtros.append("aresample=8000")
        velocidade = velocidade * fator
    if abs(velocidade - 1.0) > 0.01:
        filtros.append(f"atempo={max(0.5, min(2.0, velocidade)):.3f}")
    return [motor["caminho"], "-hide_banner", "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", ",".join(filtros), saida]


def sintetizar(texto: str, saida: str, voz: str | None = None,
               velocidade: float = 1.0, tom: float = 0.0,
               motor: dict | None = None) -> dict:
    """Sintetiza ``texto`` em WAV usando o motor do sistema.

    Levanta MotorAusente (com instruções de instalação) se não houver motor.
    """
    plano_de_fala(texto, velocidade=velocidade, tom=tom)  # valida entradas
    motor = motor if motor is not None else detectar_motor()
    if motor is None:
        raise MotorAusente(INSTRUCOES_INSTALACAO)
    voz = voz or motor["voz_padrao"]
    texto_limpo = re.sub(r"\s+", " ", texto.replace("**", "")).strip()

    arquivo_temp = None
    try:
        if motor["nome"] in ("espeak-ng", "espeak"):
            comando = _comando_espeak(motor, texto_limpo, saida, voz,
                                      velocidade, tom)
        elif motor["nome"] == "ffmpeg-flite":
            if voz not in VOZES_FLITE:
                raise ValueError(
                    f"Voz '{voz}' não existe no motor ffmpeg-flite. "
                    f"Vozes disponíveis: {', '.join(VOZES_FLITE)} "
                    "(são vozes em inglês; para português, instale o espeak-ng).")
            fd, arquivo_temp = tempfile.mkstemp(prefix="voz-", suffix=".txt")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(texto_limpo)
            comando = _comando_flite(motor, arquivo_temp, saida, voz,
                                     velocidade, tom)
        else:
            raise ValueError(f"Motor desconhecido: {motor['nome']}")
        resultado = subprocess.run(comando, capture_output=True, text=True,
                                   timeout=120)
    except FileNotFoundError as erro:
        raise MotorAusente(
            f"Motor {motor['nome']} não foi encontrado em {motor['caminho']}.\n"
            + INSTRUCOES_INSTALACAO) from erro
    finally:
        if arquivo_temp and os.path.exists(arquivo_temp):
            os.unlink(arquivo_temp)
    if resultado.returncode != 0 or not os.path.isfile(saida):
        detalhe = (resultado.stderr or "").strip()[:500]
        raise RuntimeError(f"Falha ao sintetizar com {motor['nome']}: {detalhe}")
    return {"motor": motor["nome"], "voz": voz, "arquivo": saida,
            "tamanho_bytes": os.path.getsize(saida),
            "velocidade": velocidade, "tom_semitons": tom}
