WHENEVER SQLERROR EXIT FAILURE
ALTER SESSION SET CONTAINER = XEPDB1;
INSERT INTO rman_demo.clients VALUES (1, 'Amine', 'avant niveau 0');
INSERT INTO rman_demo.clients VALUES (2, 'Sara',  'avant niveau 0');
COMMIT;
SELECT * FROM rman_demo.clients ORDER BY id;
