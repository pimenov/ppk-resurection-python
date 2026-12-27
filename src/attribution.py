"""Music credits shared by the title cards and MP4 metadata."""

COMPOSER = "Эдуард Артемьев"
THEME = (
    "Оригинальная музыкальная тема —",
    f"{COMPOSER}, «Поход»",
    "из кинофильма «Сибириада».",
)
MIX = "Space Club Mix"
VERSION = f"Исследуемая версия — PPK — ResuRection ({MIX})."
PURPOSE = (
    "Образовательный эксперимент",
    "по программному синтезу звука",
    "и анализу музыкальной аранжировки.",
)
CREDITS = "\n\n".join((" ".join(THEME), VERSION, " ".join(PURPOSE)))
