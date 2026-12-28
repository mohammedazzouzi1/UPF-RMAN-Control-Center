"""Sans Oracle : chaque nom utilise dans le serveur est defini ou importe (defaut trouve le 28/12/2026 dans le rapport PDF)."""
import ast, builtins, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1] / 'backend'
fautes = nb = 0
for f in sorted(x for x in RACINE.rglob('*.py') if '.venv' not in x.parts):
    arbre = ast.parse(f.read_text(encoding='utf-8')); connus = set(dir(builtins)) | {'__file__', '__name__'}; nb += 1
    for n in ast.walk(arbre):
        if isinstance(n, (ast.Import, ast.ImportFrom)): connus |= {(a.asname or a.name).split('.')[0] for a in n.names}
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)): connus.add(n.name)
        elif isinstance(n, ast.arg): connus.add(n.arg)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)): connus.add(n.id)
        elif isinstance(n, ast.ExceptHandler) and n.name: connus.add(n.name)
    inconnus = sorted({(n.lineno, n.id) for n in ast.walk(arbre) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in connus}); fautes += bool(inconnus)
    print('OK ' if not inconnus else 'ECHEC', f.relative_to(RACINE).as_posix(), inconnus or '')
print(f'{nb - fautes} / {nb}'); sys.exit(bool(fautes))
