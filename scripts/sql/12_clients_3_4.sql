WHENEVER SQLERROR EXIT FAILURE
ALTER SESSION SET CONTAINER = XEPDB1;
INSERT INTO rman_demo.clients VALUES (3, 'Yassine', 'avant niveau 1');
INSERT INTO rman_demo.clients VALUES (4, 'Imane',   'avant niveau 1');
COMMIT;
SELECT * FROM rman_demo.clients ORDER BY id;
