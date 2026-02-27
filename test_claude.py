import subprocess, threading, tempfile, shutil
from pathlib import Path

prompt = 'List exactly 3 files in current dir, nothing else. Be brief.'
tmp = Path(tempfile.gettempdir()) / 'test_claude_node.txt'
tmp.write_text(prompt, encoding='utf-8')

node_exe = shutil.which("node")
cli_js = Path(r"C:\Users\BryanMevo\AppData\Roaming\npm\node_modules\@anthropic-ai\claude-code\cli.js")
cmd = [node_exe, str(cli_js), "-p", "--permission-mode", "bypassPermissions"]
print('CMD:', " ".join(cmd))

out=[]; err=[]
with open(tmp, 'r', encoding='utf-8') as stdin_fh:
    proc = subprocess.Popen(cmd, cwd=r'C:\Codezone\CNQ.Acte.Technologique-Review',
                            stdin=stdin_fh, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding='utf-8', errors='replace')

def ro(s, l):
    for line in iter(s.readline, ''):
        if line.strip():
            print('OUT:', line.rstrip())
            l.append(line)

def re2(s, l):
    for line in iter(s.readline, ''):
        if line.strip():
            print('ERR:', line.rstrip())
            l.append(line)

t1 = threading.Thread(target=ro, args=(proc.stdout, out))
t2 = threading.Thread(target=re2, args=(proc.stderr, err))
t1.start(); t2.start()
rc = proc.wait(timeout=30)
t1.join(5); t2.join(5)
print(f'RC: {rc} | OUT: {len(out)} lines | ERR: {len(err)} lines')
