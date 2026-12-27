connect / as sysdba
alter session set container=XEPDB1;
set serveroutput on
begin
  for i in 1..1500 loop
    for x in (select s.sid, s.serial# n, t.used_urec u from v$session s join v$transaction t on t.ses_addr=s.saddr where t.used_urec > 300) loop
      execute immediate q'[alter system kill session ']' || x.sid || ',' || x.n || q'[' immediate]';
      dbms_output.put_line('COUPE apres ' || x.u); return;
    end loop;
    dbms_session.sleep(0.01);
  end loop;
end;
/
exit
