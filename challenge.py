"""A parallel score register for the separate validation exercise. Amounts in millions."""
from fractions import Fraction
import sqlite3

class Register:
    def __init__(self):
        self.db=sqlite3.connect(':memory:')
        self.db.executescript("""
        PRAGMA recursive_triggers=ON;
        CREATE TABLE runs(case_id TEXT,kind TEXT CHECK(kind IN ('original','diagnostic')),
        prediction INTEGER, outcome INTEGER, error INTEGER GENERATED ALWAYS AS (outcome-prediction) STORED,
        PRIMARY KEY(case_id,kind)) STRICT, WITHOUT ROWID;
        CREATE TRIGGER u BEFORE UPDATE ON runs BEGIN SELECT RAISE(ABORT,'immutable'); END;
        CREATE TRIGGER d BEFORE DELETE ON runs BEGIN SELECT RAISE(ABORT,'immutable'); END;
        CREATE VIEW performance AS SELECT case_id,error FROM runs WHERE kind='original';
        """)
    def add(self,key,original,actual,rerun):
        with self.db:
            for kind,p in [('original',original),('diagnostic',rerun)]:
                self.db.execute('INSERT INTO runs VALUES(?,?,?,?)',(key,kind,p,actual))
    def replace(self,key):
        self.db.execute("""UPDATE runs SET prediction=(SELECT prediction FROM runs WHERE case_id=? AND kind='diagnostic')
                 WHERE case_id=? AND kind='original'""",(key,key))

def paired(pred,outcome):
    # Keyed reduction using SQL, distinct from the positional reference.
    if not outcome or not pred or any(set(v)!=set(outcome) for v in pred.values()):
        raise ValueError('unbalanced')
    db=sqlite3.connect(':memory:')
    db.execute('CREATE TABLE obs(model TEXT,target TEXT,y INTEGER,p INTEGER,PRIMARY KEY(model,target)) STRICT')
    db.executemany('INSERT INTO obs VALUES(?,?,?,?)',[(m,t,y,series[t]) for m,series in pred.items() for t,y in outcome.items()])
    return {m:Fraction(s,n) for m,s,n in db.execute('SELECT model,sum(abs(y-p)),count(*) FROM obs GROUP BY model')}
