"""Генератор guide.pdf — пошаговая инструкция по установке и запуску.

Запуск:
    python generate_guide.py
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, KeepTogether
)


# --- Шрифты с поддержкой кириллицы (есть на macOS «из коробки») ---
FONT_PATHS = {
    "Reg":  "/System/Library/Fonts/Supplemental/Arial.ttf",
    "Bold": "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "It":   "/System/Library/Fonts/Supplemental/Arial Italic.ttf",
    "BI":   "/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf",
}
pdfmetrics.registerFont(TTFont("Body",     FONT_PATHS["Reg"]))
pdfmetrics.registerFont(TTFont("BodyB",    FONT_PATHS["Bold"]))
pdfmetrics.registerFont(TTFont("BodyI",    FONT_PATHS["It"]))
pdfmetrics.registerFont(TTFont("BodyBI",   FONT_PATHS["BI"]))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("Body", normal="Body", bold="BodyB", italic="BodyI", boldItalic="BodyBI")


# --- Стили ---
PRIMARY  = colors.HexColor("#4f46e5")
ACCENT   = colors.HexColor("#0ea5e9")
DARK     = colors.HexColor("#0f172a")
MUTED    = colors.HexColor("#64748b")
CODE_BG  = colors.HexColor("#0f172a")
CODE_FG  = colors.HexColor("#e2e8f0")
NOTE_BG  = colors.HexColor("#fef3c7")
NOTE_BD  = colors.HexColor("#f59e0b")

styles = {
    "Cover":   ParagraphStyle("Cover",   fontName="BodyB", fontSize=34, leading=42, textColor=DARK, alignment=TA_CENTER),
    "CoverSub":ParagraphStyle("CoverSub",fontName="Body",  fontSize=14, leading=20, textColor=MUTED, alignment=TA_CENTER),
    "H1":      ParagraphStyle("H1",      fontName="BodyB", fontSize=22, leading=28, textColor=PRIMARY, spaceBefore=8, spaceAfter=10),
    "H2":      ParagraphStyle("H2",      fontName="BodyB", fontSize=15, leading=20, textColor=DARK,    spaceBefore=14, spaceAfter=6),
    "H3":      ParagraphStyle("H3",      fontName="BodyB", fontSize=12, leading=16, textColor=ACCENT,  spaceBefore=10, spaceAfter=4),
    "Body":    ParagraphStyle("Body",    fontName="Body",  fontSize=10.5, leading=16, textColor=DARK, alignment=TA_JUSTIFY, spaceAfter=6),
    "Bullet":  ParagraphStyle("Bullet",  fontName="Body",  fontSize=10.5, leading=16, textColor=DARK, leftIndent=14,
                              bulletIndent=2, bulletFontName="BodyB", bulletFontSize=10),
    "Note":    ParagraphStyle("Note",    fontName="Body",  fontSize=10, leading=15, textColor=DARK,
                              leftIndent=10, rightIndent=10, spaceBefore=2, spaceAfter=2),
    "Code":    ParagraphStyle("Code",    fontName="Courier", fontSize=9.6, leading=14, textColor=CODE_FG,
                              leftIndent=10, rightIndent=10, backColor=CODE_BG, spaceBefore=4, spaceAfter=10),
    "Footer":  ParagraphStyle("Footer",  fontName="Body",  fontSize=8.5, textColor=MUTED, alignment=TA_CENTER),
    "Small":   ParagraphStyle("Small",   fontName="Body",  fontSize=9.5, leading=14, textColor=MUTED),
}


# --- Хелперы ---
def P(text, style="Body"): return Paragraph(text, styles[style])

def Code(lines):
    if isinstance(lines, str): lines = lines.splitlines()
    body = "<br/>".join(l.replace(" ", "&nbsp;") for l in lines)
    t = Table([[Paragraph(body, styles["Code"])]], colWidths=[16.5 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
        ("BOX",        (0, 0), (-1, -1), 0.5, CODE_BG),
        ("LEFTPADDING",(0, 0), (-1, -1), 10),
        ("RIGHTPADDING",(0,0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING",(0,0),(-1,-1), 8),
    ]))
    return t

def Note(text, kind="info"):
    color, bg = {
        "info":  (colors.HexColor("#0ea5e9"), colors.HexColor("#e0f2fe")),
        "warn":  (NOTE_BD, NOTE_BG),
        "ok":    (colors.HexColor("#16a34a"), colors.HexColor("#dcfce7")),
    }[kind]
    icon = {"info":"i", "warn":"!", "ok":"✓"}[kind]
    cell = [
        [Paragraph(f"<b><font color='{color.hexval()}'>{icon}</font></b>", styles["Note"]),
         Paragraph(text, styles["Note"])]
    ]
    t = Table(cell, colWidths=[0.8 * cm, 15.7 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("VALIGN",     (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING",(0, 0), (-1, -1), 8),
        ("RIGHTPADDING",(0,0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING",(0,0),(-1,-1), 6),
        ("LINEBEFORE", (0, 0), (0, -1), 3, color),
    ]))
    return t

def H1(t): return P(t, "H1")
def H2(t): return P(t, "H2")
def H3(t): return P(t, "H3")
def UL(items):
    return [Paragraph(f"• {x}", styles["Bullet"]) for x in items]
def Sp(h=6): return Spacer(1, h)


# --- Страница футера ---
def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Body", 8.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(2 * cm, 1.2 * cm, "AutoLease — руководство по установке")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"стр. {doc.page}")
    canvas.setStrokeColor(colors.HexColor("#e2e8f0"))
    canvas.setLineWidth(0.5)
    canvas.line(2 * cm, 1.6 * cm, A4[0] - 2 * cm, 1.6 * cm)
    canvas.restoreState()


# --- Контент ---
def build():
    out_path = Path(__file__).resolve().parent / "guide.pdf"
    doc = SimpleDocTemplate(
        str(out_path), pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2.2 * cm, bottomMargin=2 * cm,
        title="AutoLease — Руководство по установке",
        author="AutoLease",
    )

    story = []

    # ======== Обложка ========
    story += [
        Spacer(1, 5 * cm),
        P("AutoLease", "Cover"),
        Sp(8),
        P("Система аренды автомобилей с аналитикой,<br/>построением маршрутов, GPS-трекингом<br/>и расчётом экологического следа", "CoverSub"),
        Sp(40),
        P("<b>Полное руководство по установке и запуску</b>", "CoverSub"),
        Sp(10),
        P("От установки Python до первого запуска приложения", "CoverSub"),
        Spacer(1, 6 * cm),
        P("Стек: Flask 3 · SQLite · Bootstrap 5 · Leaflet · Chart.js · OSRM", "Footer"),
        PageBreak(),
    ]

    # ======== Содержание ========
    story += [
        H1("Содержание"),
        Sp(10),
        *UL([
            "1. О проекте — что вы устанавливаете",
            "2. Системные требования",
            "3. Установка Python (Windows / macOS / Linux)",
            "4. Проверка установки Python",
            "5. Получение исходников проекта",
            "6. Создание виртуального окружения",
            "7. Установка зависимостей",
            "8. Инициализация базы данных и демо-данных",
            "9. Запуск приложения",
            "10. Открытие в браузере и вход",
            "11. Структура проекта",
            "12. Решение типичных проблем",
            "13. Полезные команды для разработки",
        ]),
        PageBreak(),
    ]

    # ======== 1. О проекте ========
    story += [
        H1("1. О проекте"),
        P(
            "<b>AutoLease</b> — это веб-приложение для аренды автомобилей. "
            "В одном кабинете вы получаете каталог авто, бронирование с автоматическим построением маршрута, "
            "GPS-трекинг поездки в реальном времени, личную аналитику расходов и расчёт экологического следа CO₂. "
            "Параллельно есть полноценная админ-панель: управление парком, пользователями, расходами и сводная отчётность."
        ),
        H2("Что входит в систему"),
        *UL([
            "<b>Клиентский кабинет:</b> регистрация, каталог авто с фильтрами, бронирование, личные поездки и графики",
            "<b>Админ-панель:</b> CRUD автопарка, пользователей, броней и расходов, сводная аналитика и live-карта парка",
            "<b>Маршруты:</b> интеграция с OSRM (OpenStreetMap) для расчёта расстояния и времени в пути",
            "<b>GPS-трекинг:</b> симулятор положения авто, запись точек поездки и отображение трека",
            "<b>Эко-расчёт:</b> CO₂ за поездку, эко-класс A+…F, эквивалент в деревьях для компенсации",
            "<b>Платежи и отзывы:</b> учёт оплат, оценки клиентов после поездки",
        ]),
        H2("Что вам нужно сделать"),
        P(
            "По этому руководству вы установите Python, скачаете проект, поднимете виртуальное окружение, "
            "установите зависимости, создадите базу данных с демо-данными и запустите сервер. "
            "Полный путь занимает ≈ 10–15 минут."
        ),
        Note(
            "Не нужно настраивать СУБД, веб-сервер и Docker. Используется встроенный SQLite — "
            "файл базы создаётся автоматически в папке <i>instance/</i>.",
            "info"
        ),
        PageBreak(),
    ]

    # ======== 2. Системные требования ========
    story += [
        H1("2. Системные требования"),
        Table(
            [
                ["Компонент", "Минимум", "Рекомендуется"],
                ["ОС",        "Windows 10 / macOS 11 / Ubuntu 20.04", "Любая актуальная"],
                ["Python",    "3.10",       "3.11 или 3.12"],
                ["RAM",       "1 ГБ",       "2 ГБ"],
                ["Диск",      "300 МБ",     "500 МБ (включая зависимости)"],
                ["Браузер",   "Chrome / Firefox / Safari / Edge", "Любой современный"],
                ["Интернет",  "Нужен при первой установке зависимостей и для OSRM-маршрутов",
                              "Постоянное соединение"],
            ],
            colWidths=[3.5 * cm, 6 * cm, 7 * cm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
                ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
                ("FONTNAME",   (0, 0), (-1, 0), "BodyB"),
                ("FONTNAME",   (0, 1), (-1, -1), "Body"),
                ("FONTSIZE",   (0, 0), (-1, -1), 10),
                ("LEFTPADDING",(0, 0), (-1, -1), 8),
                ("RIGHTPADDING",(0,0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING",(0,0),(-1,-1), 6),
                ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white, colors.HexColor("#f8fafc")]),
                ("GRID",       (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
                ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
            ]),
        ),
        Sp(10),
        Note(
            "Если у вас уже установлен Python 3.10+ — переходите сразу к разделу 4 (проверка установки) "
            "или к разделу 5 (получение проекта).",
            "info"
        ),
        PageBreak(),
    ]

    # ======== 3. Установка Python ========
    story += [
        H1("3. Установка Python"),
        P("Выберите инструкцию для вашей операционной системы."),

        H2("3.1. Windows"),
        *UL([
            "Откройте <b>https://www.python.org/downloads/</b> в браузере",
            "Нажмите большую жёлтую кнопку <b>«Download Python 3.12.x»</b>",
            "Запустите скачанный файл <i>python-3.12.x-amd64.exe</i>",
            "<b>ВАЖНО:</b> внизу окна установки поставьте галочку <b>«Add Python to PATH»</b>",
            "Нажмите <i>«Install Now»</i> и дождитесь окончания установки",
            "Закройте установщик кнопкой <i>«Close»</i>",
        ]),
        Note(
            "Если забыли поставить галочку «Add Python to PATH» — переустановите Python либо добавьте путь "
            "вручную: Параметры → Система → Дополнительные параметры системы → Переменные среды → Path → "
            "добавить C:\\Users\\Имя\\AppData\\Local\\Programs\\Python\\Python312\\ и …\\Scripts\\.",
            "warn"
        ),

        H2("3.2. macOS"),
        H3("Вариант A — официальный установщик (просто)"),
        *UL([
            "Откройте <b>https://www.python.org/downloads/macos/</b>",
            "Скачайте <i>«macOS 64-bit universal2 installer»</i> для последней 3.12",
            "Откройте <i>.pkg</i>-файл и пройдите установку «Далее → Согласен → Установить»",
            "Введите пароль администратора, дождитесь окончания",
        ]),
        H3("Вариант B — через Homebrew (рекомендуется разработчикам)"),
        Code([
            "# Установка Homebrew (если не установлен):",
            '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"',
            "",
            "# Установка Python 3.12:",
            "brew install python@3.12",
        ]),

        H2("3.3. Linux (Ubuntu / Debian)"),
        Code([
            "sudo apt update",
            "sudo apt install -y python3 python3-venv python3-pip",
        ]),
        P("Для Fedora / RHEL:"),
        Code([
            "sudo dnf install -y python3 python3-virtualenv python3-pip",
        ]),
        PageBreak(),
    ]

    # ======== 4. Проверка установки ========
    story += [
        H1("4. Проверка установки Python"),
        P(
            "Откройте терминал (на Windows — <b>PowerShell</b> или <b>Командная строка</b>, "
            "на macOS — <b>Terminal.app</b>, на Linux — <b>gnome-terminal/konsole</b>) и выполните:"
        ),
        Code([
            "python --version",
            "# или, если две версии Python установлены параллельно:",
            "python3 --version",
        ]),
        P("В ответ должна появиться строка вида:"),
        Code(["Python 3.12.7"]),
        Note(
            "Если терминал отвечает «команда не найдена» — Python не установлен или не в PATH. "
            "Вернитесь к разделу 3 и убедитесь, что галочка «Add Python to PATH» была отмечена (Windows), "
            "либо перезапустите терминал.",
            "warn"
        ),
        H2("Проверка pip (менеджера пакетов)"),
        Code([
            "pip --version",
            "# или",
            "python -m pip --version",
        ]),
        P("Должно появиться что-то вроде <i>pip 24.x from …site-packages/pip</i>."),
        PageBreak(),
    ]

    # ======== 5. Получение исходников ========
    story += [
        H1("5. Получение исходников проекта"),
        P("Папка проекта называется <b>darinalihan</b>. Возможны два варианта получения:"),

        H2("5.1. Если у вас есть архив (zip)"),
        *UL([
            "Распакуйте архив в удобное место, например на Рабочий стол",
            "Запомните полный путь к папке (далее в инструкциях обозначен как PROJECT_DIR)",
        ]),

        H2("5.2. Если проект уже на компьютере"),
        P("Откройте терминал и перейдите в папку проекта:"),
        Code([
            "# macOS / Linux:",
            "cd ~/Desktop/darinalihan",
            "",
            "# Windows (PowerShell):",
            "cd $HOME\\Desktop\\darinalihan",
        ]),
        H2("5.3. Проверьте содержимое"),
        Code([
            "# macOS / Linux:",
            "ls",
            "",
            "# Windows:",
            "dir",
        ]),
        P("Вы должны увидеть файлы и папки:"),
        Code([
            "app/             config.py        README.md",
            "instance/        requirements.txt run.py",
            "seed.py          .gitignore",
        ]),
        Note(
            "Все следующие команды выполняются из <b>корня проекта</b> — той папки, где лежат "
            "<i>run.py</i> и <i>requirements.txt</i>.",
            "info"
        ),
        PageBreak(),
    ]

    # ======== 6. Виртуальное окружение ========
    story += [
        H1("6. Создание виртуального окружения"),
        P(
            "Виртуальное окружение (venv) — изолированная папка с Python и зависимостями именно этого проекта. "
            "Так вы не засорите системный Python и сможете удалить проект просто удалением папки."
        ),
        H2("Создание"),
        Code([
            "# macOS / Linux:",
            "python3 -m venv .venv",
            "",
            "# Windows (PowerShell):",
            "python -m venv .venv",
        ]),
        P("После выполнения в проекте появится папка <b>.venv/</b> размером ~50 МБ."),

        H2("Активация"),
        Code([
            "# macOS / Linux:",
            "source .venv/bin/activate",
            "",
            "# Windows (PowerShell):",
            ".venv\\Scripts\\Activate.ps1",
            "",
            "# Windows (cmd.exe):",
            ".venv\\Scripts\\activate.bat",
        ]),
        P("После активации в начале строки терминала появится префикс <b>(.venv)</b>:"),
        Code(["(.venv) user@host ~/Desktop/darinalihan $"]),
        Note(
            "PowerShell может сообщить «выполнение скриптов отключено». Один раз выполните команду:<br/>"
            "<b>Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned</b><br/>"
            "и подтвердите. Затем повторно активируйте окружение.",
            "warn"
        ),
        H2("Деактивация (когда закончите работу)"),
        Code(["deactivate"]),
        PageBreak(),
    ]

    # ======== 7. Установка зависимостей ========
    story += [
        H1("7. Установка зависимостей"),
        P(
            "При активном виртуальном окружении установите все нужные библиотеки одной командой. "
            "Список зависимостей хранится в файле <b>requirements.txt</b>."
        ),
        Code([
            "pip install -r requirements.txt",
        ]),
        P("Что устанавливается:"),
        Table(
            [
                ["Пакет", "Назначение"],
                ["Flask 3.0.3",            "Веб-фреймворк"],
                ["Flask-SQLAlchemy",       "ORM поверх SQLite"],
                ["Flask-Login",            "Аутентификация и сессии"],
                ["Flask-WTF + WTForms",    "Формы с CSRF-защитой"],
                ["email-validator",        "Валидация e-mail"],
                ["Werkzeug",               "WSGI и хеширование паролей"],
                ["python-dotenv",          "Чтение .env-файлов"],
                ["requests",               "HTTP-клиент к OSRM/Nominatim"],
            ],
            colWidths=[5 * cm, 11.5 * cm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
                ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
                ("FONTNAME",   (0, 0), (-1, 0), "BodyB"),
                ("FONTNAME",   (0, 1), (-1, -1), "Body"),
                ("FONTSIZE",   (0, 0), (-1, -1), 10),
                ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white, colors.HexColor("#f8fafc")]),
                ("LEFTPADDING",(0, 0), (-1, -1), 8),
                ("RIGHTPADDING",(0,0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING",(0,0),(-1,-1), 5),
                ("GRID",       (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
            ]),
        ),
        Sp(10),
        Note(
            "Установка может занять 1–3 минуты в зависимости от скорости интернета. "
            "Если pip ругается на устаревшую версию — обновите его: <b>python -m pip install --upgrade pip</b>.",
            "info"
        ),
        PageBreak(),
    ]

    # ======== 8. Инициализация БД ========
    story += [
        H1("8. Инициализация базы данных"),
        P(
            "База SQLite создаётся автоматически в файле <b>instance/app.db</b>. "
            "Чтобы наполнить её демо-данными (12 автомобилей, 9 пользователей, 28 броней, расходы, GPS-треки), "
            "выполните скрипт seed.py:"
        ),
        Code([
            "python seed.py --reset",
        ]),
        P("Флаг <b>--reset</b> удаляет старые таблицы и пересоздаёт их с нуля. В консоли появится:"),
        Code([
            "DB reset.",
            "Готово. Демо-аккаунты:",
            "  Админ:   admin@autolease.kz / admin123",
            "  Клиент:  user@autolease.kz  / user1234",
        ]),
        Note(
            "Команду без --reset (<b>python seed.py</b>) используйте, когда нужно дозаполнить базу, "
            "не трогая уже существующие записи.",
            "info"
        ),
        H2("Что внутри демо-данных"),
        *UL([
            "12 автомобилей: бензин, дизель, гибрид, электро (Tesla, BYD), внедорожники, минивэн",
            "Категории: Эконом, Комфорт, Бизнес, Внедорожник, Электро, Минивэн",
            "9 клиентов и 1 администратор",
            "Расходы по парку за последние 6 месяцев (топливо, ТО, ремонт, страховка, налоги, мойка)",
            "28 броней в разных статусах: завершённые с GPS-треками, активные, отменённые, ожидающие",
            "Случайные отзывы от клиентов",
        ]),
        PageBreak(),
    ]

    # ======== 9. Запуск ========
    story += [
        H1("9. Запуск приложения"),
        P("Из корня проекта при активном venv выполните:"),
        Code([
            "python run.py",
        ]),
        P("В консоли появится сообщение Flask:"),
        Code([
            " * Serving Flask app 'app'",
            " * Debug mode: on",
            " * Running on http://127.0.0.1:5056",
            " * Restarting with stat",
            " * Debugger is active!",
        ]),
        Note(
            "Сервер запущен на порту <b>5056</b>. Если он у вас занят — поменяйте номер в <i>run.py</i>, "
            "строка <i>app.run(host=\"0.0.0.0\", port=5056, debug=True)</i>.",
            "info"
        ),
        H2("Остановка сервера"),
        P("В терминале нажмите <b>Ctrl+C</b> — Flask корректно завершит работу."),
        PageBreak(),
    ]

    # ======== 10. Открытие в браузере ========
    story += [
        H1("10. Открытие в браузере"),
        P("Откройте любой современный браузер и введите адрес:"),
        Code([
            "http://localhost:5056",
            "# или",
            "http://127.0.0.1:5056",
        ]),
        P("Вы увидите главную страницу AutoLease с каталогом авто и метриками парка."),

        H2("Демо-аккаунты"),
        Table(
            [
                ["Роль",          "E-mail",                 "Пароль"],
                ["Администратор", "admin@autolease.kz",     "admin123"],
                ["Клиент",        "user@autolease.kz",      "user1234"],
            ],
            colWidths=[5 * cm, 7 * cm, 4.5 * cm],
            style=TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
                ("TEXTCOLOR",  (0, 0), (-1, 0), colors.white),
                ("FONTNAME",   (0, 0), (-1, 0), "BodyB"),
                ("FONTNAME",   (0, 1), (-1, -1), "Body"),
                ("FONTSIZE",   (0, 0), (-1, -1), 11),
                ("ALIGN",      (0, 0), (-1, -1), "LEFT"),
                ("LEFTPADDING",(0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING",(0,0),(-1,-1), 8),
                ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white, colors.HexColor("#f8fafc")]),
                ("GRID",       (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
            ]),
        ),
        Sp(10),
        H2("Что попробовать в первую очередь"),
        *UL([
            "Войдите под клиентом → откройте «Автопарк» → выберите авто → «Подробнее» → «Забронировать»",
            "На странице бронирования кликните на карте две точки — построится маршрут OSRM, посчитается CO₂",
            "Перейдите в «Аналитика» — увидите расходы и эко-след по месяцам",
            "Откройте «Маршруты» — открытый планировщик с расчётом для любого типа топлива",
            "Войдите под админом → откройте дашборд, аналитику и GPS-карту парка",
            "В разделе «Брони» подтвердите бронь, начните поездку — карта обновляется live каждые 5 секунд",
        ]),
        PageBreak(),
    ]

    # ======== 11. Структура ========
    story += [
        H1("11. Структура проекта"),
        Code([
            "darinalihan/",
            "├── run.py                  # точка входа: запуск Flask на порту 5056",
            "├── seed.py                 # генератор демо-данных",
            "├── config.py               # конфигурация (SECRET_KEY, БД, OSRM)",
            "├── requirements.txt        # список зависимостей",
            "├── README.md               # короткое описание",
            "├── guide.pdf               # это руководство",
            "├── instance/",
            "│   └── app.db              # SQLite-база (создаётся автоматически)",
            "└── app/",
            "    ├── __init__.py         # фабрика приложения",
            "    ├── extensions.py       # db, login_manager, csrf",
            "    ├── models.py           # User, Car, Booking, GPSPoint, Expense…",
            "    ├── forms.py            # WTForms",
            "    ├── auth/               # /auth/login, /register, /profile",
            "    ├── main/               # клиентская часть",
            "    ├── admin/              # админ-панель",
            "    ├── api/                # REST API: маршруты, эко, GPS",
            "    ├── utils/",
            "    │   ├── eco.py          # расчёт CO₂ и эко-классов",
            "    │   ├── pricing.py      # тарификация час/сутки",
            "    │   ├── gps.py          # OSRM + симулятор GPS",
            "    │   └── decorators.py   # @admin_required",
            "    ├── templates/          # Jinja2 (base, auth, main, admin, errors)",
            "    └── static/css|js       # стили и JS (карты, графики, API-вызовы)",
        ]),
        PageBreak(),
    ]

    # ======== 12. Проблемы ========
    story += [
        H1("12. Решение типичных проблем"),

        H3("«python: command not found» / «python не является внутренней командой»"),
        P("Python не в PATH. Переустановите Python с галочкой «Add Python to PATH», "
          "либо используйте команду <b>python3</b> вместо <b>python</b>, либо перезапустите терминал."),

        H3("«No module named flask» при запуске run.py"),
        P("Не активировано виртуальное окружение или зависимости не установлены. Выполните:"),
        Code([
            "source .venv/bin/activate    # macOS/Linux",
            ".venv\\Scripts\\activate     # Windows",
            "pip install -r requirements.txt",
        ]),

        H3("«Address already in use» / «Port 5056 is already in use»"),
        P("Порт 5056 занят другим процессом. Откройте <b>run.py</b> и измените номер порта, например:"),
        Code(['app.run(host="0.0.0.0", port=8080, debug=True)']),

        H3("На macOS открывается страница AirPlay вместо приложения"),
        P("Системный AirPlay Receiver занимает порт 5000. В нашем проекте используется 5056, "
          "поэтому проблемы быть не должно. Если меняли порт на 5000 — выберите другой "
          "или отключите AirPlay Receiver: Системные настройки → Общий доступ → AirPlay Receiver → выкл."),

        H3("«ModuleNotFoundError: No module named 'app'»"),
        P("Запускаете команду не из корня проекта. Перейдите в папку <b>darinalihan</b> через <b>cd</b>."),

        H3("Карта не строит маршрут"),
        P("Используется публичный сервис OSRM. Если он временно недоступен — система автоматически "
          "падает в режим «прямая линия» (haversine). Проверьте интернет-соединение."),

        H3("Хочу удалить демо-данные и начать заново"),
        Code(["python seed.py --reset"]),

        H3("Хочу полностью удалить проект"),
        P("Просто удалите папку <b>darinalihan</b>. Виртуальное окружение и SQLite-база удалятся вместе с ней. "
          "Системный Python и pip останутся нетронутыми."),
        PageBreak(),
    ]

    # ======== 13. Команды ========
    story += [
        H1("13. Полезные команды для разработки"),

        H2("Активировать venv каждый новый сеанс"),
        Code([
            "cd darinalihan",
            "source .venv/bin/activate     # macOS/Linux",
            ".venv\\Scripts\\activate      # Windows",
        ]),

        H2("Запуск только что отредактированного приложения"),
        P("Flask в режиме debug перезагружается автоматически при изменении файлов."),
        Code(["python run.py"]),

        H2("Просмотр содержимого базы (опционально)"),
        Code([
            "# Установите DB Browser for SQLite — https://sqlitebrowser.org/",
            "# или из Python:",
            "python -c \"import sqlite3; c=sqlite3.connect('instance/app.db'); print([r[0] for r in c.execute('SELECT name FROM sqlite_master WHERE type=\\\"table\\\"')])\"",
        ]),

        H2("Сброс БД и повторное наполнение"),
        Code(["python seed.py --reset"]),

        H2("Обновить версию pip"),
        Code(["python -m pip install --upgrade pip"]),

        H2("Установить дополнительный пакет (после доработок)"),
        Code([
            "pip install <название-пакета>",
            "pip freeze > requirements.txt    # обновить список зависимостей",
        ]),

        Spacer(1, 1.5 * cm),
        Note(
            "Если что-то не получилось — пройдите этапы по порядку и перечитайте раздел 12. "
            "В большинстве случаев проблема — забытая активация venv или запуск из неправильной папки.",
            "ok"
        ),
        Spacer(1, 1.5 * cm),
        P("AutoLease — учебно-демонстрационный проект.", "Footer"),
        P("Лицензии: OSRM (BSD-2), OpenStreetMap (ODbL), Bootstrap (MIT), Leaflet (BSD-2), Chart.js (MIT).", "Footer"),
    ]

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"✓ PDF создан: {out_path}")
    return out_path


if __name__ == "__main__":
    build()
