"""Tape des commandes dans `docker exec -it` a travers un vrai pseudo-terminal Windows (ConPTY)."""
import ctypes as c, re, sys, threading, time
from ctypes import wintypes as w
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend')); import labo

k = c.WinDLL('kernel32', use_last_error=True)


class COORD(c.Structure): _fields_ = [('X', c.c_short), ('Y', c.c_short)]
class SI(c.Structure):
    _fields_ = [('cb', w.DWORD), ('r', w.LPWSTR), ('d', w.LPWSTR), ('t', w.LPWSTR)] + [(n, w.DWORD) for n in 'x y xs ys xc yc fill flags'.split()] + \
               [('show', w.WORD), ('r2', w.WORD), ('p2', c.c_void_p), ('i', w.HANDLE), ('o', w.HANDLE), ('e', w.HANDLE)]
class SIEX(c.Structure): _fields_ = [('s', SI), ('attr', c.c_void_p)]
class PI(c.Structure): _fields_ = [('p', w.HANDLE), ('th', w.HANDLE), ('pid', w.DWORD), ('tid', w.DWORD)]


k.CreatePseudoConsole.argtypes = [COORD, w.HANDLE, w.HANDLE, w.DWORD, c.POINTER(c.c_void_p)]
k.ClosePseudoConsole.argtypes = [c.c_void_p]
k.InitializeProcThreadAttributeList.argtypes = [c.c_void_p, w.DWORD, w.DWORD, c.c_void_p]
k.UpdateProcThreadAttribute.argtypes = [c.c_void_p, w.DWORD, c.c_size_t, c.c_void_p, c.c_size_t, c.c_void_p, c.c_void_p]


class Terminal:
    def __init__(self, commande):
        er, ew, sr, sw = w.HANDLE(), w.HANDLE(), w.HANDLE(), w.HANDLE()
        k.CreatePipe(c.byref(er), c.byref(ew), None, 0); k.CreatePipe(c.byref(sr), c.byref(sw), None, 0)
        self.pc = c.c_void_p()
        assert k.CreatePseudoConsole(COORD(200, 2000), er, sw, 0, c.byref(self.pc)) == 0
        taille = c.c_size_t()
        k.InitializeProcThreadAttributeList(None, 1, 0, c.byref(taille))
        self.liste = c.create_string_buffer(taille.value)
        si = SIEX(); si.s.cb = c.sizeof(SIEX); si.s.flags = 0x100; si.attr = c.cast(self.liste, c.c_void_p)
        assert k.InitializeProcThreadAttributeList(si.attr, 1, 0, c.byref(taille))
        assert k.UpdateProcThreadAttribute(si.attr, 0, 0x20016, self.pc, c.sizeof(c.c_void_p), None, None)
        self.pi = PI()
        assert k.CreateProcessW(None, c.create_unicode_buffer(commande), None, None, False, 0x80000, None, None, c.byref(si), c.byref(self.pi)), c.get_last_error()
        self.ecrit, self.lu, self.brut = ew, sr, b''
        threading.Thread(target=self._lire, daemon=True).start()

    def _lire(self):
        tampon, n = c.create_string_buffer(4096), w.DWORD()
        while k.ReadFile(self.lu, tampon, 4096, c.byref(n), None) and n.value:
            morceau = tampon.raw[:n.value]
            self.brut += morceau
            if b'\x1b[6n' in morceau:
                self.envoyer('\x1b[1;1R')

    def envoyer(self, texte):
        d, n = texte.encode(), w.DWORD()
        k.WriteFile(self.ecrit, d, len(d), c.byref(n), None)

    @property
    def texte(self):
        t = re.sub(r'\x1b\][^\x07]*\x07|\x1b\[[0-9;?]*[A-Za-z]', '\n', self.brut.decode('utf-8', 'replace'))
        return re.sub(r'\n\s*\n+', '\n', t.replace('\r', ''))

    def taper(self, ligne, attendu, delai=120):
        depart = len(self.brut)
        for car in ligne:
            self.envoyer(car); time.sleep(0.01)
        self.envoyer('\r')
        fin = time.time() + delai
        while time.time() < fin:
            if attendu in self.brut[depart:].decode('utf-8', 'replace'):
                time.sleep(0.5); return
            time.sleep(0.2)
        raise AssertionError(f'pas de "{attendu}" apres : {ligne}\n{self.texte[-800:]}')

    def attendre(self, attendu, delai=90):
        fin = time.time() + delai
        while attendu not in self.brut.decode('utf-8', 'replace'):
            assert time.time() < fin, self.texte[-800:]
            time.sleep(0.2)


journal = []
t = Terminal(f'docker exec -it {labo.CONTENEUR} sqlplus / as sysdba')
t.attendre('SQL>')
t.taper('ALTER SESSION SET CONTAINER = XEPDB1;', 'Session altered')
t.taper('SELECT * FROM rman_demo.clients ORDER BY id;', 'rows selected')
t.taper("INSERT INTO rman_demo.clients VALUES (88,'Terminal','essai interactif');", '1 row created')
t.taper('COMMIT;', 'Commit complete')
if '--pause' in sys.argv:
    time.sleep(8)
t.taper('DELETE FROM rman_demo.clients WHERE id = 88;', '1 row deleted')
t.taper('COMMIT;', 'Commit complete')
t.taper('EXIT', 'Disconnected')
journal += ['===== docker exec -it RMAN_GROUPE_4 sqlplus / as sysdba =====', t.texte]
r = Terminal(f'docker exec -it {labo.CONTENEUR} rman target /')
r.attendre('RMAN>')
r.taper('SHOW RETENTION POLICY;', 'CONFIGURE RETENTION')
r.taper('LIST BACKUP SUMMARY;', 'RMAN>')
r.taper("BACKUP ARCHIVELOG ALL TAG 'INTERACTIF';", 'Finished Control File')
r.taper('EXIT', 'Recovery Manager complete')
journal += ['===== docker exec -it RMAN_GROUPE_4 rman target / =====', r.texte]
Path(__file__).with_name('terminal_interactif.txt').write_text('\n'.join(journal), encoding='utf-8')
print('OK SQL*Plus interactif et RMAN interactif')
