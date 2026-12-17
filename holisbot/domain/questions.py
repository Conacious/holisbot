"""/quien: "who is most likely to...?", put to a vote. Pure.

The group's own questions go first: they are the funny ones. Nothing here may
touch what the limits in :mod:`holisbot.domain.flavour` rule out, because no
model is there to soften it.
"""

from __future__ import annotations

import random
from collections.abc import Collection, Mapping, Sequence

MIN_CANDIDATES = 2
# Telegram's own limits for a poll.
MAX_CANDIDATES = 10
MAX_QUESTION = 300
MAX_OPTION = 100

QUESTIONS: tuple[str, ...] = (
    "¿Quién llegaría tarde a su propia boda?",
    "¿Quién se perdería con el GPS puesto?",
    "¿Quién duraría menos en una isla desierta?",
    "¿Quién diría «cinco minutos y salgo» desde la ducha?",
    "¿Quién discutiría con un semáforo?",
    "¿Quién lee los mensajes y se hace el muerto?",
    "¿Quién montaría una secta sin darse cuenta?",
    "¿Quién se uniría a una secta por la comida?",
    "¿Quién sería el primero en traicionarnos en un apocalipsis zombi?",
    "¿Quién propondría el plan y luego no vendría?",
    "¿Quién haría un PowerPoint para ganar una discusión?",
    "¿Quién acabaría en las noticias por una tontería?",
    "¿Quién se quedaría a vivir en un bufé libre?",
    "¿Quién pediría la cuenta por separado y al céntimo?",
    "¿Quién se apunta a todo y no termina nada?",
    "¿Quién contaría el final de una película sin querer?",
    "¿Quién mandaría un audio de siete minutos para decir que no?",
    "¿Quién quemaría agua cocinando?",
    "¿Quién ganaría un concurso de excusas?",
    "¿Quién se haría famoso por un vídeo del que se arrepentiría?",
    "¿Quién se reiría en el peor momento posible?",
    "¿Quién se enfadaría jugando al parchís?",
    "¿Quién defendería una tontería dos horas con tal de no recular?",
    "¿Quién mandaría al grupo el mensaje que era para otra persona?",
    "¿Quién le pondría nombre a su aspiradora?",
    "¿Quién sobornaría al árbitro de un partido de niños?",
    "¿Quién se dormiría en un concierto de heavy?",
    "¿Quién confesaría antes de que le preguntaran?",
    "¿Quién sería un villano con muy buenas intenciones?",
    "¿Quién saldría a por pan y volvería tres horas después sin pan?",
)


def next_question(own: Sequence[str], asked: Collection[str], rng: random.Random) -> str:
    """One not asked yet: the group's first, then the bot's, then all over again."""
    for pool in (own, QUESTIONS):
        if fresh := [question for question in pool if question not in asked]:
            return rng.choice(fresh)
    return rng.choice([*own, *QUESTIONS])


def candidates(names: Mapping[int, str], rng: random.Random) -> list[str]:
    """The poll's options: up to ten people, at random, each with a different name."""
    people = sorted(names.items())
    if len(people) > MAX_CANDIDATES:
        people = rng.sample(people, MAX_CANDIDATES)
    options: list[str] = []
    for _, raw in people:
        name = " ".join(raw.replace("@", "").split())[: MAX_OPTION - 5] or "alguien"
        twins = sum(option == name or option.startswith(f"{name} (") for option in options)
        options.append(f"{name} ({twins + 1})" if twins else name)
    return options
