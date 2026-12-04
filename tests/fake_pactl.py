#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
p = Path(os.environ['FAKE_STATE'])
s = json.loads(p.read_text())
a = sys.argv[1:]
mods = s['mods']
mic = 'alsa_input.test'
speaker = 'alsa_output.test'
sources = {mic: 1, speaker+'.monitor': 2, 'alsa_input.other': 3}
sinks = {speaker: 10, 'alsa_output.other': 11}
for m in mods:
    args = m['args']
    if m['name'] == 'module-null-sink':
        name = args['sink_name']; sinks[name] = m['id']+100; sources[name+'.monitor'] = m['id']+200
    elif m['name'] == 'module-remap-source':
        sources[args['source_name']] = m['id']+300

def save():
    p.write_text(json.dumps(s))

if a == ['info']:
    print('Server Name: '+os.environ.get('FAKE_SERVER', 'pulseaudio'))
elif a[0] == 'get-default-sink': print(s['sink'])
elif a[0] == 'get-default-source': print(s['source'])
elif a[0] == 'set-default-sink': s['sink'] = a[1]; save()
elif a[0] == 'set-default-source': s['source'] = a[1]; save()
elif a[0] == 'set-source-mute': pass
elif a[0] == 'load-module':
    name = a[1]; args = dict(x.split('=', 1) for x in a[2:]); i = s['next']; s['next'] += 1
    if os.environ.get('FAIL_MODULE') == name: sys.exit(1)
    mods.append({'id': i, 'name': name, 'args': args}); save(); print(i)
elif a[0] == 'unload-module':
    i = int(a[1]); s['mods'] = [m for m in mods if m['id'] != i]; save()
elif a[:2] == ['list','short']:
    kind = a[2]
    if kind in ('sinks','sources'):
        for name, i in (sinks if kind == 'sinks' else sources).items(): print(f'{i}\t{name}\ttest\ts16le 2ch 44100Hz\tRUNNING')
    elif kind == 'modules':
        for m in mods: print(f"{m['id']}\t{m['name']}\t"+' '.join(f'{k}={v}' for k,v in m['args'].items())+'\t')
    elif kind not in ('sink-inputs','source-outputs'): sys.exit(2)
elif a[0] == 'list' and a[1] in ('sink-inputs','source-outputs'):
    playback = a[1] == 'sink-inputs'
    for m in mods:
        args=m['args']; i=m['id']; name=m['name']
        if name == 'module-loopback' and args.get('sink') == 'vmm_mix':
            if playback:
                device = 10 if os.environ.get('BAD_ROUTE') else sinks[args['sink']]
            else: device = sources[args['source']]
        elif name == 'module-remap-source' and not playback and args.get('source_name') == 'vmm_mic': device = sources[args['master']]
        else: continue
        print(f"{'Sink Input' if playback else 'Source Output'} #{i}\n\tOwner Module: {i}\n\t{'Sink' if playback else 'Source'}: {device}\n")
else:
    print('Unsupported command: '+str(a), file=sys.stderr); sys.exit(2)
