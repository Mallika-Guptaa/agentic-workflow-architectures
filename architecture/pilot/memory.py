"""Persistent validated candidates, exact dependency identity, integrity checks."""
import hashlib
import json
import sqlite3

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()

class Memory:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS artifacts (identity TEXT, hash TEXT, candidate TEXT, evidence TEXT, PRIMARY KEY(identity, hash))')
    def get(self,identity):
        result=[]
        for h,c,e in self.db.execute('SELECT hash,candidate,evidence FROM artifacts WHERE identity=? ORDER BY rowid DESC LIMIT 3',(identity,)):
            try:
                candidate=json.loads(c)
                if digest(candidate)==h and json.loads(e).get('validated') is True: result.append(candidate)
            except (ValueError,TypeError): pass
        return result
    def put(self,identity,candidate,evidence):
        if evidence.get('validated') is not True: raise ValueError('only validated artifacts')
        self.db.execute('INSERT OR REPLACE INTO artifacts VALUES(?,?,?,?)',(identity,digest(candidate),json.dumps(candidate),json.dumps(evidence)))
        self.db.commit()
    def close(self): self.db.close()
