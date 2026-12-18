"""Handler wiring.

Handlers are plain classes with an explicit :class:`AppContext` dependency, so
a test can build one with fake services and no Telegram runtime.
"""

from __future__ import annotations

from dataclasses import dataclass

from holisbot.context import AppContext
from holisbot.handlers.admin import AdminHandlers
from holisbot.handlers.charts import ChartHandlers
from holisbot.handlers.coins import CoinHandlers
from holisbot.handlers.duels import DuelHandlers
from holisbot.handlers.flavour import FlavourHandlers
from holisbot.handlers.folds import FoldHandlers
from holisbot.handlers.hall import HallHandlers
from holisbot.handlers.ingest import IngestHandlers
from holisbot.handlers.jabs import JabHandlers
from holisbot.handlers.jobs import JobRunner
from holisbot.handlers.misc import MiscHandlers
from holisbot.handlers.moments import MomentHandlers
from holisbot.handlers.plants import PlantHandlers
from holisbot.handlers.porras import PorraHandlers
from holisbot.handlers.privacy import PrivacyHandlers
from holisbot.handlers.profiles import ProfileHandlers
from holisbot.handlers.quedadas import QuedadaHandlers
from holisbot.handlers.questions import QuestionHandlers
from holisbot.handlers.raffle import RaffleHandlers
from holisbot.handlers.releases import ReleaseHandlers
from holisbot.handlers.reminders import ReminderHandlers
from holisbot.handlers.silence import SilenceHandlers
from holisbot.handlers.stats import StatsHandlers
from holisbot.handlers.streaks import StreakHandlers
from holisbot.handlers.summary import SummaryHandlers
from holisbot.handlers.survival import SurvivalHandlers
from holisbot.handlers.titles import TitleHandlers
from holisbot.handlers.trials import TrialHandlers
from holisbot.handlers.wrapped import WrappedHandlers


@dataclass(frozen=True, slots=True)
class Handlers:
    stats: StatsHandlers
    summary: SummaryHandlers
    charts: ChartHandlers
    duels: DuelHandlers
    privacy: PrivacyHandlers
    misc: MiscHandlers
    admin: AdminHandlers
    ingest: IngestHandlers
    jobs: JobRunner
    streaks: StreakHandlers
    moments: MomentHandlers
    titles: TitleHandlers
    wrapped: WrappedHandlers
    raffle: RaffleHandlers
    quedadas: QuedadaHandlers
    reminders: ReminderHandlers
    hall: HallHandlers
    silence: SilenceHandlers
    coins: CoinHandlers
    trials: TrialHandlers
    porras: PorraHandlers
    survival: SurvivalHandlers
    profiles: ProfileHandlers
    flavour: FlavourHandlers
    questions: QuestionHandlers
    jabs: JabHandlers
    releases: ReleaseHandlers
    plants: PlantHandlers
    folds: FoldHandlers


def build_handlers(app: AppContext) -> Handlers:
    return Handlers(
        stats=StatsHandlers(app),
        summary=SummaryHandlers(app),
        charts=ChartHandlers(app),
        duels=DuelHandlers(app),
        privacy=PrivacyHandlers(app),
        misc=MiscHandlers(app),
        admin=AdminHandlers(app),
        ingest=IngestHandlers(app),
        jobs=JobRunner(app),
        streaks=StreakHandlers(app),
        moments=MomentHandlers(app),
        titles=TitleHandlers(app),
        wrapped=WrappedHandlers(app),
        raffle=RaffleHandlers(app),
        quedadas=QuedadaHandlers(app),
        reminders=ReminderHandlers(app),
        hall=HallHandlers(app),
        silence=SilenceHandlers(app),
        coins=CoinHandlers(app),
        trials=TrialHandlers(app),
        porras=PorraHandlers(app),
        survival=SurvivalHandlers(app),
        profiles=ProfileHandlers(app),
        flavour=FlavourHandlers(app),
        questions=QuestionHandlers(app),
        jabs=JabHandlers(app),
        releases=ReleaseHandlers(app),
        plants=PlantHandlers(app),
        folds=FoldHandlers(app),
    )
