# Changelog

## Sin publicar

Primera versión de Holisbot, a partir de statisbot (ver `NOTICE.md`).

- `/ajustes`: cada grupo elige su tono, sus temas, sus bromas internas y qué
  evitar, y enciende o apaga funciones. Apagar no borra nada.
- `/perfil` admite oficio, gustos y manías.
- `/veto`, en privado: con qué no quiere bromas cada uno. Solo lo ve su dueño.
- La IA ya no da por hecho a qué se dedica el grupo ni de qué habla.
- Apagados de serie: roast, avisos de monólogo, modo silencio, sorteo, tal día
  como hoy y salón de la fama.
- Fuera: plantas, misiones, preguntas sin responder, mapa de calor y palabra de
  la semana. Los datos que hubiera se conservan.
- Abre una base de datos de statisbot v15 sin perder nada.
- Manifiestos de Kubernetes y despliegue con Argo CD: cada merge va al bot de pruebas
  y cada tag `v*`, a producción.
- `python -m holisbot.health --live` para reiniciar el bot solo si se cuelga.
- El juez conoce los perfiles de quienes discuten: para la guasa, no para decidir.
- El menú de comandos se configura solo en cada grupo, según lo que tenga encendido.
- Al entrar en un grupo, el bot explica los primeros pasos. En uno sin autorizar,
  `/start` le dice su ID al admin y deja los dos ID en el log.
- Python 3.15.
