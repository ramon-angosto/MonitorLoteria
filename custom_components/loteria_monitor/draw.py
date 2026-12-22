"""Read the public RTVE draw data without executing remote JavaScript."""
import json
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

from .const import GAME_NAVIDAD, GAME_NINO, TICKET_PRICE_EUR

FILES = {GAME_NAVIDAD: ("primeros", "pedrea"), GAME_NINO: ("extracciones",)}
BASE_URL = "https://navidad.europapress.es/rtve/loteria-"

# Positions in the Christmas draw's list of thirteen major prizes.
CATEGORIES = {
    "primero": ("El Gordo", 0, 1),
    "segundo": ("Segundo premio", 1, 2),
    "tercero": ("Tercer premio", 2, 3),
    "cuartos": ("Cuartos premios", 3, 5),
    "quintos": ("Quintos premios", 5, 13),
}


def category_progress(category, draw, tickets):
    """Only direct matches count. A missing ball is distinct from 00000."""
    _, start, stop = CATEGORIES[category]
    if draw is not None and draw.game != GAME_NAVIDAD:
        raise ValueError("Categoría exclusiva de Navidad")
    balls = draw.main[start:stop] if draw else ()
    winners = [f"{n:05d}" for n in balls if n is not None]
    return {
        "drawn": len(winners),
        "total": stop - start,
        "winning_numbers": winners,
        "direct_match": bool(tickets.intersection(winners)),
        "monitored_count": len(tickets),
    }


def parse_file(name: str, text: str, year: int) -> tuple[int | None, ...]:
    """Require the expected draw date, shape and number ranges."""
    match = re.search(rf"\bvar\s+{name}\s*=\s*(\[[^]]*])\s*;", text)
    stamp = re.search(rf'\b{name}Actualizacion\s*=\s*"([^"]+)"', text)
    if not match or not stamp:
        raise ValueError(f"Formato incorrecto en {name}")
    nino = name == "extracciones"
    expected = date(year, 1, 6) if nino else date(year, 12, 22)
    if datetime.fromisoformat(stamp[1]).date() != expected:
        raise ValueError("Datos de otro sorteo")
    numbers = tuple(json.loads(match[1]))
    limits = [100000] * 13
    if nino:
        limits = [100000] * 3 + [10000] * 2 + [1000] * 14 + [100] * 5 + [10] * 2
    elif name == "pedrea":
        if len(numbers) > 1794:
            raise ValueError("Pedrea demasiado larga")
        limits = [100000] * len(numbers)
    if len(numbers) != len(limits) or any(
        n is not None and (type(n) is not int or not 0 <= n < limit)
        for n, limit in zip(numbers, limits)
    ):
        raise ValueError(f"Datos incorrectos en {name}")
    return numbers


@dataclass(frozen=True)
class Draw:
    game: str
    main: tuple[int | None, ...]
    small: tuple[int | None, ...] = ()

    def __post_init__(self):
        balls = self.main[:3] if self.game == GAME_NINO else self.main + self.small
        drawn = [n for n in balls if n is not None]
        if len(set(drawn)) != len(drawn):
            raise ValueError("Bolas repetidas")

    @property
    def complete(self) -> bool:
        return None not in self.main and (
            self.game == GAME_NINO or (len(self.small) == 1794 and None not in self.small)
        )

    def prize(self, number: int) -> int:
        """Gross euros per décimo. Each independent award can accumulate."""
        if self.game == GAME_NAVIDAD:
            direct = (400000, 125000, 50000, 20000, 20000) + (6000,) * 8
            adjacent = (2000, 1250, 960)
            hundreds = 5
            endings = ((100, 100),) * 3
            total = 100 if number in self.small else 0
        else:
            direct = (200000, 75000, 25000)
            adjacent = (1200, 610)
            hundreds = 3
            endings = ((1000, 100), (1000, 100))
            total = sum(
                prize * self.main[start:end].count(number % modulus)
                for start, end, modulus, prize in (
                    (3, 5, 10000, 350), (5, 19, 1000, 100),
                    (19, 24, 100, 40), (24, 26, 10, 20),
                )
            )
            first = self.main[0]
            if first is not None and number != first and number % 100 == first % 100:
                total += 100

        for i, award in enumerate(direct):
            winner = self.main[i]
            if winner is None:
                continue
            if number == winner:
                total += award
                continue
            if i < len(adjacent) and abs(number - winner) in (1, 99999):
                total += adjacent[i]
            if i < hundreds and number // 100 == winner // 100:
                total += 100
            if i < len(endings):
                modulus, amount = endings[i]
                if number % modulus == winner % modulus:
                    total += amount
            if i == 0 and number % 10 == winner % 10:
                total += 20
        return total


def participation(amount: float, prize: int) -> Decimal:
    return (Decimal(str(amount)) * prize / TICKET_PRICE_EUR).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
