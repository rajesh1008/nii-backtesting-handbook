CREATE TABLE IF NOT EXISTS issue(
 ref TEXT PRIMARY KEY NOT NULL,
 origin TEXT NOT NULL, cut TEXT NOT NULL, target TEXT NOT NULL,
 h INTEGER NOT NULL CHECK(h>0), entity TEXT NOT NULL, basis TEXT NOT NULL,
 currency TEXT NOT NULL, unit TEXT NOT NULL, model TEXT NOT NULL,
 assumption TEXT NOT NULL, purpose TEXT NOT NULL, parent TEXT REFERENCES issue(ref),
 payload TEXT NOT NULL,
 UNIQUE(origin,target,h,entity,basis,currency,unit,model,assumption,purpose)
);
CREATE TABLE IF NOT EXISTS piece(
 ref TEXT NOT NULL REFERENCES issue(ref),
 product TEXT NOT NULL, signed INTEGER NOT NULL,
 PRIMARY KEY(ref, product)
);
CREATE TABLE IF NOT EXISTS receipt(
 ticket TEXT PRIMARY KEY NOT NULL, ref TEXT NOT NULL, arrived TEXT NOT NULL,
 body TEXT NOT NULL, result TEXT NOT NULL
);
