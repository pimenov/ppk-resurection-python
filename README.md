# PPK — ResuRection

**Space Club Mix · Python · 140 BPM · 2:54**

[English](#english) · [Русский](#русский)

## English

Eduard Artemyev wrote the original theme, “Pokhod” («Поход»), for the film *Siberiade* («Сибириада»).

**Arrangement for PPK — Alexander Polyakov**, according to the [credits for the 2002 Perfecto / PIAS release (PERF27CDM)](https://www.musik-sammler.de/release/ppk-resurection-single-cd-789342/).

This project examines PPK — ResuRection (Space Club Mix).

An educational experiment in software sound synthesis and musical arrangement analysis.

**[Code and music rights](RIGHTS.md#english).** No additional license is granted for the code. The project grants no license to the music, arrangement, performances or recordings, including musical material encoded in Python.

How does a sine wave turn into a bass line? Why does the echo reach your right ear 109 milliseconds before your left? And how can a synth sound as if it’s singing syllables?

This project builds **ResuRection** one part at a time. Watch the notes, waveforms and filters as each instrument comes in. At **01:55**, the rhythm section backs the full 24-bar theme.

![PPK — ResuRection. Original theme “Pokhod” by Eduard Artemyev from the film Siberiade. Synthesized intro waveform.](docs/preview.png)

One command renders a chaptered video, a stereo master, ten individual tracks and two MIDI files. **By default, Python generates all the audio locally**, including the intro. You can run it without the original recording, sample packs, plug-ins or API keys. The video’s on-screen explanations and chapter names are in Russian.

### Quick start

Tested on macOS with Python 3.12. To use [uv](https://docs.astral.sh/uv/), run these commands in a terminal.

```sh
git clone https://github.com/pimenov/ppk-resurection-python.git
cd ppk-resurection-python
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python build.py
```

If you already have Python 3.12, you can use the standard library’s `venv` after cloning and entering the project directory.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build.py
```

Open **`render/PPK-ResuRection.mp4`**. The video runs at 1920 × 1080 and 60 fps. It uses Avenir Next, Menlo and Helvetica Neue. If those fonts are unavailable, install DejaVu Sans and DejaVu Sans Mono. Font substitutions can change the layout.

For audio and MIDI only, run `.venv/bin/python build.py --audio-only`. This mode needs no fonts.

### Listening guide

| Time | What to listen for |
|---|---|
| 00:12 | The kick plays alone. The bass slips between the kicks. A short extra note changes the groove. |
| 00:39 | The arpeggio plays at half speed, then at full speed. |
| 00:46 | Listen on headphones. The left echo comes in first. Around 00:50 the right channel joins in. Its delay is 214 ms, compared with 323 ms on the left. |
| 00:53 | The melody enters. Follow it as the arpeggio and the backing synth join in. |
| 01:34 | Watch the spectrogram as the filter brings out different frequencies. |
| 01:55 | The full 24-bar theme plays through, in four phrases of six bars each. |
| 02:36 | A synth changes tone within each note, almost like a voice. Hear it on its own in `PPK-Voice-Solo.wav`. |
| 02:46 | The drums drop out and the filter sweeps down to 144 Hz. |

The notes, timing and timbres were worked out by ear and by studying the spectrum of the Space Club Mix. Repeated sections have been shortened. The synth settings in this project describe the Python instruments. The original studio settings are unknown.

### Inside the code

- [Score](src/score.py) defines the notes, rhythms, tempo and chapter boundaries. At 44,100 Hz and 140 BPM, a quarter note lasts exactly 18,900 samples.
- The [instrument module](src/instruments.py) builds the kick, bass, hi-hats, claps and cymbals, plus stereo delay and reverb. The bass uses up to 27 harmonics.
- The [voices module](src/voices.py) handles the backing synth, chords, resonant filter, transitions and mastering.
- The [voice-like synth](src/signalvoice.py) combines 22 harmonics. A moving resonance emphasizes different harmonics over the course of each note.
- The [arrangement](src/music.py) mixes the parts and writes WAV, FLAC, MIDI and note events. The [build script](build.py) runs the synthesis and video render.
- The [animation](src/film.py) and [drawing tools](src/paint.py) use the audio timeline. [Waveforms and spectrograms](src/tape.py) come from the generated tracks. Python draws the [cover](src/sleeve.py) and the [renderer](src/render.py) encodes the MP4 with chapters.

### Files in `render/`

| File | Contents |
|---|---|
| `PPK-ResuRection.mp4` | The 2:54 video with 16 chapters |
| `Film.wav` | Full stereo master, 24-bit, 44.1 kHz |
| `PPK-Synth.wav` | The last 59.14 seconds, starting on the downbeat of the full theme |
| `PPK-Voice-Solo.wav` | The isolated voice-like synth with its effect tail, turned up for listening |
| `tracks/*.flac` | Ten synchronized stereo tracks before master processing |
| `Film.mid`, `PPK-Synth.mid` | Notes and drum hits for the full video and the finale. Python supplies the sounds and effects |
| `events.json`, `intro.json` | Note events by instrument and the selected intro mode |

In your DAW, set the tempo to **140 BPM** in **4/4** and turn off automatic time stretching. Place all ten FLAC files at the start of **bar 8 (00:12)**. `Film.mid` leaves the intro empty. To line up the tracks with `PPK-Synth.mid`, trim the first 60 bars from each FLAC file. The tracks are exported at half amplitude for headroom.

### Optional comparison with the recording

To hear the recording in the first 12 seconds, supply your own stereo, 44.1 kHz copy of the Space Club Mix, about 8:04 long. The script takes a short spoken line from 07:36 and six bars from 03:12. These timestamps are specific to that edition.

```sh
.venv/bin/python build.py --mp3 "Space Club Mix.mp3" --out render-original
.venv/bin/python verify.py render-original --against render
```

If you have the 12-second comparison intro in stereo at 44.1 kHz, replace `--mp3 "Space Club Mix.mp3"` with `--intro Intro.flac`. Both modes also produce `PPK-AB.wav`. It plays six bars of the recording (10.29 seconds), then the same six bars synthesized in Python. The level match is calibrated for this recording and the default synth settings.

The optional [analysis script](analyze.py) estimates tempo from the kick, compares two passages around 03:54 and 04:35, and lists spectral peaks in a window you select. It runs independently of the build.

```sh
.venv/bin/python analyze.py "Space Club Mix.mp3" --at 274.8 --seconds 0.108
```

### Verify the build

The [verifier](verify.py) reads the audio and MIDI files, decodes the video and checks chapter timing and audio sync. The last two commands build a version with a silent intro and compare the tracks and every master sample after 00:12 against the default build.

```sh
.venv/bin/python verify.py render
.venv/bin/python build.py --audio-only --no-intro --out check-silent
.venv/bin/python verify.py check-silent --audio-only --against render
```

Use the same environment for both builds. Different library versions or fonts can affect the result.

---

## Русский

Оригинальная музыкальная тема — Эдуард Артемьев, «Поход» из кинофильма «Сибириада».

**Аранжировка для ППК — Александр Поляков**, согласно [выходным данным издания Perfecto / PIAS, PERF27CDM (2002)](https://www.musik-sammler.de/release/ppk-resurection-single-cd-789342/).

Исследуемая версия — PPK — ResuRection (Space Club Mix).

Образовательный эксперимент по программному синтезу звука и анализу музыкальной аранжировки.

**[Права на код и музыку](RIGHTS.md#русский).** Дополнительной лицензии на код нет. Проект не предоставляет прав на музыку, аранжировку, исполнение и фонограммы. Это касается и музыкальных партий, записанных в Python.

Как из синусоиды получается бас? Почему эхо справа приходит на 109 миллисекунд раньше, чем слева? И почему кажется, что синтезатор произносит слоги?

В этом видео я собираю **ResuRection** по одной партии. На экране видно, когда вступает каждый инструмент, какие ноты он играет и как фильтр меняет звук. С **01:55** звучат все 24 такта главной темы с ритм-секцией.

Одна команда создаёт видео с главами, стереомастер, десять дорожек и два MIDI-файла. По умолчанию **весь звук, включая заставку, генерируется локально**. Исходная фонограмма, банки сэмплов, плагины и ключи API для сборки не нужны. Пояснения в видео и названия глав даны на русском языке.

### Быстрый запуск

Сборка проверена на macOS с Python 3.12. Для запуска через [uv](https://docs.astral.sh/uv/) выполните эти команды в терминале.

```sh
git clone https://github.com/pimenov/ppk-resurection-python.git
cd ppk-resurection-python
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python build.py
```

Если Python 3.12 уже установлен, после клонирования перейдите в папку проекта. Дальше можно обойтись без uv.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build.py
```

Откройте **`render/PPK-ResuRection.mp4`**. Видео имеет разрешение 1920 × 1080 и частоту 60 кадров/с. Для графики используются системные шрифты Avenir Next, Menlo и Helvetica Neue. На системах без этих гарнитур установите DejaVu Sans и DejaVu Sans Mono. При замене шрифтов вёрстка может измениться.

Для сборки только звука и MIDI выполните `.venv/bin/python build.py --audio-only`. Для этого режима шрифты не нужны.

### Что послушать

| Время | На что обратить внимание |
|---|---|
| 00:12 | Сначала слышна только бочка. Бас вступает между ударами, затем перед последней нотой такта появляется короткая дополнительная атака. |
| 00:39 | Арпеджио звучит вдвое медленнее, затем в темпе записи. |
| 00:46 | В наушниках сначала слышно эхо слева. Около 00:50 подключается правый канал. Справа задержка составляет 214 мс, слева — 323 мс. |
| 00:53 | Вступает мелодия. Дальше можно проследить, как она взаимодействует с арпеджио и фоном. |
| 01:34 | На спектрограмме видно, какие частоты усиливает фильтр. |
| 01:55 | Четыре фразы по шесть тактов звучат подряд со всеми основными партиями. |
| 02:36 | Электронный голос меняет тембр внутри каждой ноты. Эту партию можно открыть отдельно в `PPK-Voice-Solo.wav`. |
| 02:46 | Ударные исчезают, частота фильтра спускается к 144 Гц. |

Ноты, длительности и тембры подобраны на слух и по спектру записи Space Club Mix. Повторяющиеся циклы сокращены. В коде показаны настройки программной версии. Точные параметры студийных синтезаторов по готовому миксу неизвестны.

### Как устроен код

- [Партитура](src/score.py) задаёт темп, ноты, ритмические рисунки и границы глав. При 44 100 Гц на четверть приходится ровно 18 900 отсчётов.
- [Основные инструменты](src/instruments.py) синтезируют бочку, бас, хэты, хлопки и тарелки. В партии баса звучит до 27 гармоник. Стереозадержка и реверберация рассчитываются в этом же файле.
- [Дополнительные голоса](src/voices.py) отвечают за фон, аккорды, резонансный фильтр, переходы и мастеринг.
- [Электронный голос](src/signalvoice.py) складывает 22 гармоники. Пока звучит нота, резонанс смещается и выделяет разные гармоники.
- [Аранжировка](src/music.py) сводит партии и экспортирует WAV, FLAC, MIDI и события нот. [Сценарий сборки](build.py) запускает синтез и рендер.
- [Графика](src/film.py) и [рисование](src/paint.py) используют ту же сетку времени, что и звук. [Формы волн и спектрограммы](src/tape.py) рассчитываются по сгенерированным дорожкам. [Обложка](src/sleeve.py) рисуется программно. [Рендер](src/render.py) кодирует видео и записывает главы в MP4.

### Файлы в `render/`

| Файл | Содержимое |
|---|---|
| `PPK-ResuRection.mp4` | Видео длительностью 2:54 с 16 главами |
| `Film.wav` | Полный стереомастер, 24 бита, 44,1 кГц |
| `PPK-Synth.wav` | Финальные 59,14 секунды от первого удара полной темы |
| `PPK-Voice-Solo.wav` | Электронный голос вместе с затуханием эффекта. Громкость поднята для прослушивания |
| `tracks/*.flac` | Десять синхронных стереодорожек до общего мастеринга |
| `Film.mid`, `PPK-Synth.mid` | Ноты и удары для фильма и финала. Тембры и обработка реализованы в Python |
| `events.json`, `intro.json` | Нотные события по партиям и режим заставки |

В музыкальном редакторе задайте 140 BPM, размер 4/4 и отключите автоматическое растяжение аудио. Поместите все десять FLAC на начало **восьмого такта фильма** (00:12). В `Film.mid` место под заставку оставлено пустым. Чтобы совместить дорожки с `PPK-Synth.mid`, пропустите первые 60 тактов каждого FLAC. При экспорте дорожки ослаблены вдвое для запаса по уровню.

### Как сравнить синтез со студийной записью

Чтобы в первые 12 секунд звучала студийная запись, укажите путь к своему файлу Space Club Mix в стерео, 44,1 кГц, длительностью около 8:04. Скрипт берёт короткую реплику с 07:36 и шесть тактов с 03:12. Таймкоды привязаны к конкретному изданию микса.

```sh
.venv/bin/python build.py --mp3 "Space Club Mix.mp3" --out render-original
.venv/bin/python verify.py render-original --against render
```

Если у вас есть готовая 12-секундная заставка для сравнения в стерео, 44,1 кГц, замените `--mp3 "Space Club Mix.mp3"` на `--intro Intro.flac`. В обоих режимах скрипт также создаёт `PPK-AB.wav`. Первые 10,29 секунды звучит студийная запись, затем те же шесть тактов синтеза. Уровни подобраны для исходного микса и этой версии кода.

[Скрипт анализа](analyze.py) можно запустить отдельно. Он измеряет темп по бочке, сравнивает спектры двух циклов возле 03:54 и 04:35 и показывает частоты в выбранном окне. В рендере эти вычисления не участвуют.

```sh
.venv/bin/python analyze.py "Space Club Mix.mp3" --at 274.8 --seconds 0.108
```

### Проверка результата

[Проверка](verify.py) читает WAV, FLAC и MIDI, декодирует видео, сверяет границы глав и синхронизацию звука. Вторая команда собирает контрольную версию с тишиной в начале. Третья сверяет её с основной сборкой по всем дорожкам и каждому отсчёту мастера после 00:12.

```sh
.venv/bin/python verify.py render
.venv/bin/python build.py --audio-only --no-intro --out check-silent
.venv/bin/python verify.py check-silent --audio-only --against render
```

При проверке двух сборок используйте одну и ту же среду. Разные версии библиотек и шрифтов могут изменить результат.
