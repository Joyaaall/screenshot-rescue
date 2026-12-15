"""Small portability checks; no model downloads or large benchmarks."""
import os,subprocess,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
class Portability(unittest.TestCase):
    def test_server_defaults_and_ocr_fallback(self):
        env={**os.environ,'RESCUE_CPU_THREADS':'2','RESCUE_SEMANTIC':'0'}
        result=subprocess.run([sys.executable,'-c','from runtime_config import CPU_THREADS,SEMANTIC_ENABLED; assert CPU_THREADS==2; assert SEMANTIC_ENABLED is False'],cwd=ROOT,env=env,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
    def test_rejects_bad_cpu_limit(self):
        env={**os.environ,'RESCUE_CPU_THREADS':'0'}
        result=subprocess.run([sys.executable,'-c','import runtime_config'],cwd=ROOT,env=env,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('RESCUE_CPU_THREADS',result.stderr)
    def test_font_can_render_without_windows_path(self):
        from portable_fonts import load_font
        self.assertGreater(load_font(24).getlength('Python installation error'),0)
if __name__=='__main__':unittest.main()
