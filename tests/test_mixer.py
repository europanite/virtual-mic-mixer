import json, os, subprocess, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

class MixerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        (root/'pactl').symlink_to(ROOT/'tests/fake_pactl.py')
        self.state = root/'state.json'
        self.legacy = {'id': 5, 'name': 'module-loopback', 'args': {'source':'alsa_input.test','sink':'mix'}}
        self.other = {'id': 6, 'name': 'module-null-sink', 'args': {'sink_name':'vmm_mix_other'}}
        self.state.write_text(json.dumps({'next':20,'mods':[self.legacy,self.other],'sink':'alsa_output.test','source':'alsa_input.test'}))
        self.env = {**os.environ,'PATH':str(root)+os.pathsep+os.environ['PATH'],'FAKE_STATE':str(self.state)}
    def run_cli(self, *args, ok=True, **env):
        r=subprocess.run(['bash',str(ROOT/'virtual-mic-mixer'),*args],env={**self.env,**env},capture_output=True,text=True,timeout=120)
        self.assertEqual(r.returncode==0,ok,r.stdout+r.stderr)
        return r
    def data(self): return json.loads(self.state.read_text())
    def test_setup_and_cleanup(self):
        self.run_cli(); mods=self.data()['mods']; self.assertEqual(len(mods),6)
        loops=[m['args'] for m in mods if m['args'].get('sink')=='vmm_mix']
        self.assertEqual({m['source'] for m in loops},{'alsa_input.test','alsa_output.test.monitor'})
        for m in loops:
            self.assertEqual(m['source_dont_move'],'true'); self.assertEqual(m['sink_dont_move'],'true')
        self.run_cli('--cleanup'); self.run_cli('--cleanup'); self.assertEqual(self.data()['mods'],[self.legacy,self.other])
    def test_repeat_setup(self):
        self.run_cli(); old=self.data()['mods'][2:]; self.run_cli(); new=self.data()['mods'][2:]
        self.assertEqual(len(new),4); self.assertNotEqual(old,new)
    def test_wrong_route_rolls_back(self):
        self.run_cli(ok=False,BAD_ROUTE='1'); self.assertEqual(self.data()['mods'],[self.legacy,self.other])
    def test_load_failure_rolls_back(self):
        self.run_cli(ok=False,FAIL_MODULE='module-remap-source'); self.assertEqual(self.data()['mods'],[self.legacy,self.other])
    def test_explicit_devices_preserve_defaults(self):
        self.run_cli('--mic','alsa_input.other','--speaker','alsa_output.other',ok=False) # no monitor in fixture
        self.run_cli('--mic','alsa_input.other','--speaker','alsa_output.test')
        self.assertEqual(self.data()['source'],'alsa_input.test'); self.assertEqual(self.data()['sink'],'alsa_output.test')
    def test_invalid_device(self):
        self.run_cli('--mic','missing',ok=False); self.assertEqual(self.data()['mods'],[self.legacy,self.other])
    def test_pipewire_rejected(self):
        self.run_cli(ok=False,FAKE_SERVER='PulseAudio (on PipeWire 1.0)'); self.assertEqual(self.data()['mods'],[self.legacy,self.other])
    def test_help_and_list(self):
        self.assertIn('Usage',self.run_cli('--help').stdout); self.assertIn('alsa_input.test',self.run_cli('--list').stdout)
        self.run_cli('--status'); self.assertEqual(self.data()['mods'],[self.legacy,self.other])
