import unittest
from pathlib import Path
SOURCE=(Path(__file__).resolve().parents[1]/"static/face/index.html").read_text(encoding="utf-8")
class WebGLRecoveryTests(unittest.TestCase):
 def test_context_loss_prevents_default_and_pauses_render(self):
  self.assertIn("event.preventDefault();contextLost=true",SOURCE)
  self.assertIn("if(contextLost||document.hidden",SOURCE)
 def test_context_restore_resizes_renderer(self):
  self.assertIn("function onContextRestored(){contextLost=false;",SOURCE)
  self.assertIn("size();last=0;}",SOURCE)
 def test_context_handlers_are_removed(self):
  self.assertIn("runtimeLifecycle.listen(R.domElement,'webglcontextlost',onContextLost,false)",SOURCE)
  self.assertIn("runtimeLifecycle.listen(R.domElement,'webglcontextrestored',onContextRestored,false)",SOURCE)
if __name__=="__main__": unittest.main()
