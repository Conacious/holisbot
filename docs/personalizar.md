# Haz tuyo el bot

Todo lo que hace que el bot sea de tu grupo se cambia sin tocar el código. Hay
tres sitios, y manda el último:

1. **El código** trae unos valores de serie.
2. **La configuración** (`[group]` en `config.toml`) los cambia para todos los
   grupos que sirva tu bot.
3. **Telegram** (`/ajustes` y `/frases`) los cambia para un grupo. Con `borrar`
   se vuelve a lo que diga la configuración.

## Cómo es el grupo

| En Telegram, los admins | En `[group]` | Qué cambia |
|---|---|---|
| `/ajustes tono picante` | `tone` | `suave`, `picante` o `salvaje` |
| `/ajustes personaje un pirata con hipoteca` | `persona` | cómo habla la IA en los juegos |
| `/ajustes grupo …` | `about` | quiénes sois |
| `/ajustes temas …` | `topics` | de qué habláis |
| `/ajustes bromas …` | `jokes` | las bromas internas |
| `/ajustes evitar …` | `avoid` | de qué no se bromea con nadie |
| `/ajustes activar sorteo` | `on = ["sorteo"]` | enciende una función |
| `/ajustes apagar duelos` | `off = ["duelos"]` | la apaga, sin borrar nada |

Cada texto admite 300 letras. `/ajustes` a secas enseña cómo está todo.

## Las reglas

`/ajustes regla multa 50`, o `multa = 50` en `[group.rules]`.

| Regla | De serie | Entre | Qué es |
|---|---|---|---|
| `multa` | 20 | 0 y 1000 | lo que paga quien pierde un `/juicio` |
| `entrada` | 10 | 0 y 1000 | lo que cuesta entrar en `/sobrevive` |
| `paga` | 10 | 1 y 1000 | la paga diaria de `/monedas` |
| `minutos` | 5 | 1 y 60 | lo que dura abierta una partida de `/sobrevive` |

## Vuestras frases

`/frases pregunta …`, o `pregunta = ["…"]` en `[group.lines]`. Hasta 100 de cada
tipo por grupo y 200 letras cada una. Se suman a las del bot.

| Tipo | Dónde sale |
|---|---|
| `pregunta` | `/quien`: las vuestras van antes que las de serie |
| `marron` | `/sobrevive` sin tema: la mitad de las veces usa uno de los vuestros |
| `silencio` | cuando el grupo se calla (hay que activar `silencio`) |

## Cada persona

| Quién | Cómo | Qué |
|---|---|---|
| Cada uno | `/perfil enfermera, del Betis` | quién es: oficio, gustos y manías |
| Cada uno | `/perfil + odia el cilantro` | añade un detalle sin reescribirlo |
| Un admin | `/perfil`, y debajo una línea `Ana: …` por persona | varios de golpe; `Ana: + …` añade |
| Cada uno, en privado | `/veto mi ex` | con qué no se bromea sobre él o ella |
| Cada uno | `/bromas off` | fuera de juicios, pullas y votaciones |

Los perfiles **no** van en el fichero de configuración, a propósito: son datos
personales, y `/forget` tiene que poder borrarlos.

## Un fichero para empezar

En [`examples/`](../examples) hay grupos inventados: un piso, un equipo y un
trabajo. Copia el que más se parezca dentro de tu `config.toml` y cámbialo.

En Docker no hay `config.toml`. Móntalo en `/app/config.toml`, o usa variables:

```dotenv
HOLISBOT_GROUP__TONE=salvaje
HOLISBOT_GROUP__PERSONA=un pirata con hipoteca
HOLISBOT_GROUP__ON='["sorteo", "hall"]'
HOLISBOT_GROUP__RULES='{"multa": 50}'
HOLISBOT_GROUP__LINES='{"pregunta": ["¿Quién perdería las llaves hoy?"]}'
```

En un secreto de Kubernetes creado con `--from-env-file`, sin las comillas
simples. Un nombre mal escrito impide arrancar y dice cuál es.
