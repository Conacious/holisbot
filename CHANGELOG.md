# Changelog

## Sin publicar

- Las sentencias de `/juicio` llegan plegadas, también al apelar y al cerrarse la
  votación: se ve el titular, y «Ver detalle» despliega el caso completo, con las
  costas y el desacato. Guardar el desacato pide un cambio en la base de datos
  (esquema v18): el usuario y la multa de cada juicio.

- Los informes de `/stats`, `/semana` y `/resumen` llegan plegados: se ve el
  titular, y «Ver detalle» despliega el resto. «Ocultar» lo pliega otra vez.

- Los colaboradores pueden probar su rama en el bot de pruebas sin mergear: el
  bot avisa en su grupo de qué rama está probando y de quién es.

- Vuelve `/planta`, ahora con especie propia para cada uno y una sorpresa en cada
  etapa: frutos que dan monedas, flores, bichos, visitas y mutaciones raras.
  `/jardin` enseña las del grupo, y la edición de la noche cuenta quién ha crecido.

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
- Manifiestos de Kubernetes y despliegue con Argo CD. Cada merge aprobado es una
  versión: va al bot de pruebas y a producción, con su tag y su página de release.
- El bot cuenta en el grupo qué trae cada versión nueva y quién lo hizo, con lo que
  cada PR pone en «Para el grupo». `/novedades` lo repite; se apaga con
  `/ajustes desactivar novedades`.
- `python -m holisbot.health --live` para reiniciar el bot solo si se cuelga.
- El juez conoce los perfiles de quienes discuten: para la guasa, no para decidir.
- El menú de comandos se configura solo en cada grupo, según lo que tenga encendido.
- Al entrar en un grupo, el bot explica los primeros pasos. En uno sin autorizar,
  `/start` le dice su ID al admin y deja los dos ID en el log.
- Python 3.15.
- `/quien`: «¿quién es más probable que…?», en una encuesta con los votos a la vista.
  Sin IA y sin guardar nada.
- `/vacila`: una pulla a medida con el perfil, lo último que ha dicho y su semana.
  Respeta `/bromas off` y `/veto`.
- `/ajustes personaje`: cómo habla la IA en los juegos.
- `/ajustes regla`: la multa, la entrada, la paga y los minutos de cada partida.
- `/frases`: preguntas, marrones y frases propias de cada grupo.
- `/perfil + detalle` añade sin reescribir, y caben 400 letras.
- `[group]` en la configuración: cómo empieza cada grupo, con ejemplos en `examples/`.
- `/monedas` ya no manda a `/misiones`, que no existe.
- Guía para contribuir y plantillas.
- La imagen también es para ARM.
- `deploy/bootstrap.sh` prepara el clúster y `deploy/data.sh` saca o mete la base de
  datos. El CI los prueba en un k3s desechable.
