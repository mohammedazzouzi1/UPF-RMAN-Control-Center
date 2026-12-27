# Docker

La définition du laboratoire est `docker-compose.yml`, à la racine.

- Image : `container-registry.oracle.com/database/express:21.3.0-xe` (Oracle XE officiel). Elle n'est **pas** dans le dépôt.
- Volumes persistants : `upf_rman_v3_oradata` (base) et `upf_rman_v3_fra` (sauvegardes).
- Ne jamais lancer `docker compose down -v` : cela efface la base et les sauvegardes.
