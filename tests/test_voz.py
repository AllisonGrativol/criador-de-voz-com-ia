import os
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import voz  # noqa: E402


class TestPlanoESsml(unittest.TestCase):
    def test_dividir_frases(self):
        frases = voz.dividir_frases("Olá, mundo! Tudo bem? Sim, tudo ótimo.")
        self.assertEqual(len(frases), 3)

    def test_plano_conta_palavras_e_pausas(self):
        plano = voz.plano_de_fala("Olá, mundo! Tudo bem?")
        self.assertEqual(plano["total_palavras"], 4)
        self.assertEqual(plano["frases"][0]["pausa_interna_ms"], 250)
        self.assertEqual(plano["frases"][0]["pausa_apos_ms"], 700)
        self.assertGreater(plano["duracao_estimada_segundos"], 0)

    def test_enfase_detectada(self):
        plano = voz.plano_de_fala("Isso é **muito importante** mesmo.")
        self.assertEqual(plano["frases"][0]["enfases"], ["muito importante"])
        self.assertNotIn("**", plano["frases"][0]["texto"])

    def test_ssml_valido_e_com_escape(self):
        ssml = voz.gerar_ssml("Tom & Jerry <3, **oi**!", velocidade=1.2, tom=2)
        raiz = ET.fromstring(ssml)  # não pode levantar erro de XML
        self.assertTrue(raiz.tag.endswith("speak"))
        self.assertIn("&amp;", ssml)
        self.assertIn('<emphasis level="strong">oi</emphasis>', ssml)
        self.assertIn('rate="120%"', ssml)
        self.assertIn('pitch="+2st"', ssml)

    def test_validacao_de_entradas(self):
        with self.assertRaises(ValueError):
            voz.plano_de_fala("   ")
        with self.assertRaises(ValueError):
            voz.plano_de_fala("oi", velocidade=3.0)
        with self.assertRaises(ValueError):
            voz.plano_de_fala("oi", tom=20)


class TestMotores(unittest.TestCase):
    def test_detecta_espeak_ng_primeiro(self):
        def falso_which(nome):
            return "/usr/bin/espeak-ng" if nome == "espeak-ng" else None
        with mock.patch.object(voz.shutil, "which", side_effect=falso_which):
            motor = voz.detectar_motor()
        self.assertEqual(motor["nome"], "espeak-ng")
        self.assertEqual(motor["voz_padrao"], "pt-br")

    def test_detecta_ffmpeg_flite(self):
        def falso_which(nome):
            return "/usr/bin/ffmpeg" if nome == "ffmpeg" else None
        with mock.patch.object(voz.shutil, "which", side_effect=falso_which), \
                mock.patch.object(voz, "_ffmpeg_tem_flite", return_value=True):
            motor = voz.detectar_motor()
        self.assertEqual(motor["nome"], "ffmpeg-flite")
        self.assertIn("kal", motor["vozes"])

    def test_sem_motor_retorna_none_e_sintetizar_explica(self):
        with mock.patch.object(voz.shutil, "which", return_value=None):
            self.assertIsNone(voz.detectar_motor())
            with self.assertRaises(voz.MotorAusente) as ctx:
                voz.sintetizar("Olá!", "saida.wav")
        self.assertIn("espeak-ng", str(ctx.exception))

    def test_comando_espeak_respeita_voz_velocidade_e_tom(self):
        motor = {"nome": "espeak-ng", "caminho": "/usr/bin/espeak-ng",
                 "vozes": ["pt-br"], "voz_padrao": "pt-br"}
        comando = voz._comando_espeak(motor, "Olá", "a.wav", "pt-br", 1.5, 3)
        self.assertEqual(comando[0], "/usr/bin/espeak-ng")
        self.assertIn("pt-br", comando)
        self.assertIn(str(int(round(175 * 1.5))), comando)  # velocidade
        self.assertIn("56", comando)  # pitch 50 + 3*2

    def test_sintetizar_com_motor_mockado(self):
        motor = {"nome": "espeak-ng", "caminho": "/usr/bin/espeak-ng",
                 "vozes": ["pt-br"], "voz_padrao": "pt-br"}
        with tempfile.TemporaryDirectory() as tmp:
            saida = os.path.join(tmp, "voz.wav")

            def falso_run(comando, **kwargs):
                with open(saida, "wb") as f:
                    f.write(b"RIFF-falso-para-teste")
                return mock.Mock(returncode=0, stderr="")

            with mock.patch.object(voz.subprocess, "run", side_effect=falso_run):
                resultado = voz.sintetizar("Olá, mundo!", saida, motor=motor)
            self.assertEqual(resultado["motor"], "espeak-ng")
            self.assertGreater(resultado["tamanho_bytes"], 0)

    def test_voz_invalida_no_flite(self):
        motor = {"nome": "ffmpeg-flite", "caminho": "/usr/bin/ffmpeg",
                 "vozes": voz.VOZES_FLITE, "voz_padrao": "kal"}
        with self.assertRaises(ValueError):
            voz.sintetizar("Olá", "a.wav", voz="pt-br", motor=motor)


if __name__ == "__main__":
    unittest.main()
