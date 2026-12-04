import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "confere_copia.py"


class TesteDaConferencia(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.origem = Path(temporaria.name) / "origem"
        self.copia = Path(temporaria.name) / "copia"
        self.origem.mkdir()
        self.copia.mkdir()

    def executar(self, codigo, *pastas):
        processo = subprocess.run(
            [sys.executable, str(SCRIPT), *(pastas or (self.origem, self.copia)), "--json"],
            capture_output=True,
        )
        self.assertEqual(codigo, processo.returncode, (processo.stdout, processo.stderr))
        resultado = json.loads(processo.stdout)
        self.assertEqual(codigo, resultado["codigo"])
        return resultado

    def test_pastas_vazias(self):
        self.assertEqual(self.executar(0)["arquivos_identicos"], 0)

    def test_relatorio_em_ingles(self):
        (self.origem / "praia.jpg").touch()
        (self.origem / "tipo").mkdir()
        (self.copia / "tipo").touch()
        processo = subprocess.run(
            [sys.executable, str(SCRIPT), self.origem, self.copia, "--lang", "en"],
            capture_output=True,
        )
        self.assertEqual(processo.returncode, 1)
        self.assertIn(b'MISSING  "praia.jpg"  (missing from the copy)', processo.stdout)
        self.assertIn(b'TYPE MISMATCH  "tipo"  (directory in the source, file in the copy)', processo.stdout)
        self.assertIn(b"Differences found. Identical files: 0.", processo.stdout)

    def test_idioma_preserva_json(self):
        (self.copia / "extra").touch()
        comando = [sys.executable, str(SCRIPT), self.origem, self.copia, "--json"]
        pt = subprocess.run(comando, capture_output=True)
        en = subprocess.run([*comando, "--lang=en"], capture_output=True)
        self.assertEqual((pt.returncode, en.returncode), (1, 1))
        self.assertEqual(pt.stdout, en.stdout)

    def test_ajuda_em_ingles(self):
        ajuda = subprocess.run(
            [sys.executable, str(SCRIPT), "--help", "--lang", "en"],
            capture_output=True, check=True,
        )
        self.assertIn(b"directory containing the original files", ajuda.stdout)

    def test_iguais_em_varios_blocos(self):
        for raiz in (self.origem, self.copia):
            (raiz / "férias").mkdir()
            (raiz / "férias" / "áudio.bin").write_bytes(b"x" * 1_048_576 + b"y")
            (raiz / "vazio").touch()
        resultado = self.executar(0)
        self.assertEqual(resultado["arquivos_identicos"], 2)
        self.assertEqual(resultado["ocorrencias"], [])

    def test_diferencas_e_preservacao(self):
        (self.origem / "foto.jpg").write_bytes(b"abc")
        (self.copia / "foto.jpg").write_bytes(b"abd")
        (self.origem / "menor").write_bytes(b"1")
        (self.copia / "menor").write_bytes(b"12")
        (self.origem / "pasta vazia").mkdir()
        (self.copia / "extra").touch()
        (self.origem / "tipo").mkdir()
        (self.copia / "tipo").touch()
        casos = self.executar(1)["ocorrencias"]
        self.assertEqual({i["caminho"]: i["estado"] for i in casos}, {
            "extra": "extra", "foto.jpg": "diferente", "menor": "diferente",
            "pasta vazia": "ausente", "tipo": "tipo",
        })
        self.assertEqual((self.copia / "foto.jpg").read_bytes(), b"abd")
        self.assertTrue((self.copia / "extra").is_file())

    def test_rejeita_raizes_invalidas(self):
        interna = self.copia / "interna"
        interna.mkdir()
        arquivo = self.origem / "arquivo"
        arquivo.touch()
        for a, b in ((self.copia, interna), (interna, self.copia), (self.copia, self.copia),
                     (self.origem, self.copia / "faltando"), (arquivo, self.copia)):
            with self.subTest(a=a, b=b):
                self.assertEqual(self.executar(2, a, b)["ocorrencias"][0]["estado"], "erro")

    def test_link_interrompe_inventario(self):
        link = self.copia / "atalho"
        try:
            link.symlink_to(self.origem, target_is_directory=True)
        except OSError as erro:
            if os.name != "nt" or getattr(erro, "winerror", None) != 1314:
                raise
            # Uma junção permite exercitar o mesmo limite sem privilégios de administrador.
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                 "New-Item -ItemType Junction -Path $env:LINK_TESTE -Target $env:ALVO_TESTE | Out-Null"],
                env={**os.environ, "LINK_TESTE": str(link), "ALVO_TESTE": str(self.origem)},
                check=True,
            )
        ocorrencias = self.executar(2)["ocorrencias"]
        self.assertEqual([(i["caminho"], i["estado"]) for i in ocorrencias], [("atalho", "erro")])
