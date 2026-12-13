-- Keep deliveries separately. seq records arrival position, never a business key.
CREATE TABLE packet (
 seq INTEGER PRIMARY KEY, entry TEXT NOT NULL, office TEXT NOT NULL,
 party TEXT NOT NULL, role TEXT NOT NULL, link TEXT NOT NULL, amount INTEGER NOT NULL
) STRICT;
CREATE TABLE expected (
 entry TEXT PRIMARY KEY NOT NULL, office TEXT NOT NULL, party TEXT NOT NULL,
 role TEXT NOT NULL, link TEXT NOT NULL, amount INTEGER NOT NULL
) STRICT;
