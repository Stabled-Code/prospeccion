<!-- Reglas de una tarea puntual. Se leen solo al hacer esa tarea (ver índice en CLAUDE.md). -->

# Validación y búsqueda de emails (Enrich.so)

`herramientas/enrich.py` es la herramienta que ganó el test de hit rate
(`analisis/hitrate/`): validó 7/7 emails publicados y rechazó 7/7 direcciones
inventadas. FullEnrich quedó descartado (reverse lookup 0/7, cobertura 7/12, un
registro con la geografía corrupta) y BetterContact no expone endpoint de empresa.

```bash
uv run --with keyring python herramientas/enrich.py --verificar <email> [<email>...]
uv run --with keyring python herramientas/enrich.py --catchall <dominio>
uv run --with keyring python herramientas/enrich.py --persona <Nombre> <Apellido> <dominio>
```

- `validar(email)` → `valid` / `invalid` / `risky` (1 crédito; `risky` no se cobra).
- `medir_dominio(dominio)` → `catchall` / `validable` / `desconocido`. Sondea con
  direcciones inventadas, **varias veces, no una**: hay servidores que se caen a
  ratos y devuelven `risky`, y una sonda suelta los clasifica mal (pasó con
  `gruposalqui.com.bo`, que acepta cualquier dirección pero responde la mitad de
  las veces). Si el servidor da por buena una dirección inventada, es catch-all.
- **En un dominio catch-all el servidor acepta cualquier dirección, así que un
  `valid` no prueba nada. En uno `desconocido` tampoco se pudo comprobar.** En
  ninguno de esos dos se cargan emails **adivinados por patrón** — quedarían
  indistinguibles de una dirección inventada. Un email **publicado** en la web de
  la empresa sí se carga (la evidencia es que está publicado).
- `email_de_persona(nombre, apellido, dominio)` → mide el dominio primero; si no
  es `validable` devuelve `None` de entrada. Si lo es, prueba los patrones
  baratos (1 crédito cada uno) y recién después el email-finder (10 créditos,
  cobra 0 si no encuentra). Devuelve el email sólo si dio `valid`; si no, `None`.
- El nombre y el apellido salen de LinkedIn (`search_people`), **nunca
  inventados**: sin nombre real, buscar el email no significa nada.
- Toda llamada cuesta créditos. El email-finder y FullEnrich no cobran los fallos
  (pay-on-hit), así que buscar de más no se paga.
