"""Session SQL*Plus persistante DANS le conteneur : lecture reelle d'Oracle, sans aucun mot de passe.

(python-oracledb est bloque par Windows Smart App Control sur ce PC ; la protection n'est pas contournee.)
"""
import json, queue, subprocess, threading
import labo

FIN = '__FIN__'


class ErreurOracle(Exception):
    lignes = ()                 # toutes les lignes ORA- recues, dans l'ordre


class Session:
    def __init__(self, conteneur_oracle):
        self.pdb = conteneur_oracle
        self.p = None
        self.verrou = threading.Lock()

    def fermer(self):
        if self.p:
            self.p.kill()
            self.p = None

    def _ouvrir(self):
        self.p = subprocess.Popen(['docker', 'exec', '-i', labo.CONTENEUR, 'sqlplus', '-S', '-L', '/nolog'], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8',
                                  errors='replace', creationflags=labo.SANS_FENETRE)
        self.file = queue.Queue()
        threading.Thread(target=lambda p, f: [f.put(l) for l in p.stdout] + [f.put(None)], args=(self.p, self.file), daemon=True).start()
        entete = ['connect / as sysdba', 'set heading off feedback off pagesize 0 linesize 32767 trimspool on tab off define off']
        if self.pdb:
            entete.append('alter session set container=%s;' % self.pdb)
        self._envoyer(entete)

    def _envoyer(self, lignes, delai=15):
        self.p.stdin.write('\n'.join(lignes + ['prompt ' + FIN]) + '\n')
        self.p.stdin.flush()
        sortie = []
        while True:
            try:
                l = self.file.get(timeout=delai)
            except queue.Empty:
                raise ConnectionError('Oracle ne répond pas')
            if l is None:
                raise ConnectionError('Session SQL*Plus interrompue')
            if l.strip() == FIN:
                return sortie
            if l.strip():
                sortie.append(l.rstrip())

    def lignes(self, sql):
        """sql doit selectionner une seule colonne json_object(...)."""
        with self.verrou:
            try:
                if not self.p or self.p.poll() is not None:
                    self._ouvrir()
                sortie = self._envoyer([sql.strip().rstrip(';') + ';'])
            except (OSError, ConnectionError):
                self.fermer()
                raise ConnectionError('Connexion à Oracle interrompue')
        erreur = next((l for l in sortie if l.startswith(('ORA-', 'SP2-'))), None)
        if erreur:
            e = ErreurOracle(erreur)
            e.lignes = [l for l in sortie if l.startswith(('ORA-', 'SP2-'))]
            raise e
        return [json.loads(l) for l in sortie if l.startswith('{')]

    def une(self, sql):
        r = self.lignes(sql)
        return r[0] if r else {}
