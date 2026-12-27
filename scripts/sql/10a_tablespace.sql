WHENEVER SQLERROR EXIT FAILURE
ALTER SESSION SET CONTAINER = XEPDB1;
CREATE TABLESPACE tbs_rman DATAFILE '/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf' SIZE 20M;
SELECT file_id, file_name, bytes/1024/1024 AS mo FROM dba_data_files WHERE tablespace_name = 'TBS_RMAN';
