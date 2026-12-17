"""Regressões de primeira instalação. Usa somente pastas temporárias."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ['MAGNUM_CONFIG'] = str(ROOT / 'tests/config_teste.json')
import importar


class Instalacao(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.fotos = self.home / 'Pictures'
        self.fotos.mkdir()

    def test_reabrir(self):
        for dados in (self.fotos / 'Magnum', self.home / 'Dados'):
            with self.subTest(dados=dados):
                previa = dados / 'sistema/previa'
                previa.mkdir(parents=True)
                lab = dados / 'LABORATORIO'
                lab.mkdir()
                estado = previa / '_arquivo.json'
                estado.write_text('{"albuns":{"a1":{"nome":"Viagem"}}}')
                original = self.fotos / 'a.jpg'
                Image.new('RGB', (200, 150), 'blue').save(original)
                antes = (estado.read_bytes(), original.read_bytes())
                shutil.copy(original, lab / 'ampliacao.jpg')
                shutil.copy(original, previa / 'antiga.jpg')
                for novas in (1, 0, 0):
                    self.assertEqual(importar.importa(str(self.fotos), str(previa)), novas)
                    data = json.loads((previa / 'data.js').read_text()[len('window.DATA='):-1])
                    fotos = [p for lote in data['pools'].values() for p in lote['photos']]
                    self.assertEqual([p['orig'] for p in fotos], [str(original)])
                self.assertEqual(antes, (estado.read_bytes(), original.read_bytes()))
                self.assertTrue((previa / 'antiga.jpg').exists())
                with self.assertRaises(SystemExit):
                    importar.importa(str(previa), str(previa))
                shutil.rmtree(dados)

    @unittest.skipUnless(sys.platform == 'darwin', 'instalador do Mac')
    def test_falha_swift(self):
        projeto = self.home / 'Meu projeto'
        binarios = projeto / '.venv/bin'
        binarios.mkdir(parents=True)
        (binarios / 'python').symlink_to(sys.executable)
        shutil.copy(ROOT / 'instalar.sh', projeto)
        shutil.copy(ROOT / 'importar.py', projeto)
        for pasta in ('app', 'nativo'):
            (projeto / pasta).mkdir()
        for nome in ('app/conf.py', 'nativo/monta.sh'):
            shutil.copy(ROOT / nome, projeto / nome)
        anterior = projeto / 'nativo/saida/Magnum.app/Contents/MacOS/magnum'
        anterior.parent.mkdir(parents=True)
        anterior.write_text('anterior')
        for nome, retorno in [('pip', 0), ('xcrun', 0), ('swiftc', 1), ('sw_vers', 0)]:
            exe = binarios / nome
            exe.write_text('#!/bin/sh\necho 14\nexit %d\n' % retorno)
            exe.chmod(0o755)
        env = dict(os.environ, HOME=str(self.home), PATH=str(binarios) + ':' + os.environ['PATH'])
        env.pop('MAGNUM_CONFIG', None)
        r = subprocess.run(['zsh', 'instalar.sh'], cwd=projeto, env=env, input='\nTeste\n\n\n',
                           text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('Falha ao montar', r.stdout)
        self.assertNotIn('Pronto. O app', r.stdout)
        self.assertEqual(anterior.read_text(), 'anterior')
        cfg = json.loads((projeto / 'config.json').read_text())
        self.assertEqual(cfg['dados'], str(self.home / 'Library/Application Support/Magnum'))


if __name__ == '__main__':
    unittest.main()
