"""Structural evidence checker. This does not confer release approval."""
from pathlib import Path
import hashlib,json,sys,re

def validate(path):
    root=path.parent.resolve()
    data=json.loads(path.read_text(encoding='utf-8'))
    sha=data['commit']
    if not re.fullmatch('[0-9a-f]{40}',sha):raise ValueError('commit SHA required')
    if data.get('open_high')!=0 or data.get('open_critical')!=0:raise ValueError('open issues')
    for i in range(1,13):
        k=f'T{i:02}'
        t=data['tests'][k]
        if t['status']!='PASS' or t['commit']!=sha:raise ValueError(k+' incomplete')
        p=(root/t['file']).resolve()
        if not p.is_relative_to(root) or not p.is_file() or not p.stat().st_size:raise ValueError(k+' invalid evidence')
        if hashlib.sha256(p.read_bytes()).hexdigest()!=t['sha256']:raise ValueError(k+' changed file')
        if i>=10 and not t.get('witness','').strip():raise ValueError(k+' needs operator confirmation')
    print('Evidence structure valid. Review actual files and field approvals manually.')

if __name__=='__main__':
    try:validate(Path(sys.argv[1]))
    except (ValueError,KeyError,IndexError,TypeError,AttributeError,OSError) as err:
        print('HOLD',err)
        sys.exit(1)
