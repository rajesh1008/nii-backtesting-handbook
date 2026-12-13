CREATE TABLE item(
 line TEXT PRIMARY KEY, entity TEXT NOT NULL, account TEXT NOT NULL,
 earned TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('income','cost')),
 amount INTEGER NOT NULL) STRICT;
CREATE TABLE rule(
 ref TEXT PRIMARY KEY, entity TEXT NOT NULL, account TEXT NOT NULL,
 starts TEXT NOT NULL, stops TEXT NOT NULL CHECK(starts<stops),
 received TEXT NOT NULL, product TEXT NOT NULL
 CHECK(product IN ('Home','Flex','Savings'))) STRICT;
CREATE TABLE retirement(
 ref TEXT PRIMARY KEY REFERENCES rule(ref), retired TEXT NOT NULL,
 receipt TEXT UNIQUE NOT NULL) STRICT;
