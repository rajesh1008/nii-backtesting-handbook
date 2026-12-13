PRAGMA foreign_keys=ON;
CREATE TABLE required(origin TEXT, target TEXT, PRIMARY KEY(origin,target)) STRICT;
CREATE TABLE received(origin TEXT,target TEXT,actual INTEGER,model INTEGER,last INTEGER,year INTEGER,budget INTEGER,
 PRIMARY KEY(origin,target),FOREIGN KEY(origin,target) REFERENCES required) STRICT;
