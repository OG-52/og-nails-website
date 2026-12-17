#!/usr/bin/env python3
"""Erzeugt ru/index.html (russische Seite) aus index.html.

Nach jeder Änderung an index.html ausführen:

    python3 tools/build-ru.py

Jeder deutsche Textbaustein unten muss genau so (und genau so oft) in index.html stehen.
Wurde auf der deutschen Seite etwas geändert — z. B. ein Preis —, bricht das Skript ab und
nennt den Baustein. So kann die russische Seite nicht unbemerkt veralten.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'index.html'
DST = ROOT / 'ru' / 'index.html'

# Bild-Alternativtexte und Lookbook-Bildunterschriften, nach Fotonummer (assets/web/nails-XX-*.webp)
SHOTS = {
    '01': ('Розовые гелевые ногти с тонкими золотыми звёздочками', 'Розовый с золотыми звёздами'),
    '02': ('Красный френч на нюдовом геле', 'Красный френч на нюде'),
    '03': ('Белый френч на длинных миндалевидных ногтях', 'Классический френч, миндаль'),
    '04': ('Розовые гелевые ногти с серебряным леопардовым акцентом', 'Розовый с серебряным леопардовым акцентом'),
    '05': ('Нюдовые ногти с леопардовым френчем', 'Леопардовый френч на нюде'),
    '07': ('Тёмно-зелёные ногти с блёстками и цветочной деталью', 'Тёмно-зелёный с блёстками'),
    '08': ('Нюдовые ногти с золотой фольгой', 'Нюд с золотой фольгой'),
    '09': ('Сиреневые глянцевые гелевые ногти', 'Сиреневый глянец'),
    '10': ('Нежно-розовые ногти с блёстками и цветочным акцентом', 'Нежно-розовый с блёстками и цветком'),
    '11': ('Светло-розовые ногти с золотыми звёздами и хромовым блеском', 'Светло-розовый с хромом'),
    '12': ('Неоново-жёлтые и хромовые ногти квадратной формы', 'Неоновый жёлтый и хром'),
    '13': ('Ярко-синие ногти с блёстками и мотивом бабочки', 'Кобальт с блёстками и рисунком'),
    '14': ('Тёмно-красные ногти с акцентом из блёсток', 'Тёмно-красный с блёстками'),
    '15': ('Розовые ногти с блёстками и белыми снежинками', 'Розовые блёстки со снежинками'),
    '16': ('Молочное омбре с золотыми блёстками на миндалевидных ногтях', 'Молочное омбре с золотом'),
    '17': ('Миндалевидные ногти цвета мокко с акцентом из блёсток', 'Мокко с блёстками'),
    '18': ('Белый френч на квадратных ногтях со стразами', 'Френч, квадрат, со стразами'),
    '19': ('Нюдовые ногти с леопардовыми точками, золотыми бусинами и чёрным кончиком', 'Нюд с леопардовыми точками и бусинами'),
    '20': ('Красные ногти с белыми полосками и блёстками', 'Красный с полосками'),
    '21': ('Чёрные матовые ногти и серо-синее омбре с блёстками', 'Чёрный мат и омбре с блёстками'),
    '22': ('Ногти цвета антрацит с хромом и блёстками', 'Антрацит, хром и блёстки'),
    '23': ('Длинные миндалевидные ногти с леопардовыми кончиками', 'Леопардовые кончики, длинные'),
    '24': ('Короткие нежно-розовые нюдовые ногти', 'Нежно-розовый, короткие'),
    '25': ('Бордовые хромовые ногти с фольгой', 'Бордовый хром с фольгой'),
    '26': ('Глянцевые миндалевидные ногти персиково-розового цвета', 'Персиково-розовый глянец'),
    '27': ('Нюдовые миндалевидные ногти с леопардовым акцентом среди белых цветов', 'Нюд с леопардовым акцентом'),
    '28': ('Нюдовые ногти с тонким цветочным дизайном', 'Нюд с цветочным дизайном'),
    '29': ('Длинные квадратные ногти с белым френчем и стразами, руки держат хрустальный браслет', 'Френч со стразами'),
    '30': ('Ярко-синие ногти с синими блёстками и белым бантиком с камнем', 'Синий с блёстками и бантиком'),
    '31': ('Классический белый френч на квадратных ногтях', 'Классический френч, квадрат'),
    '32': ('Ногти с карамельными и медными блёстками', 'Карамельные и медные блёстки'),
    '33': ('Ногти с блёстками цвета шампань', 'Блёстки цвета шампань'),
    '34': ('Нежно-розовые квадратные ногти с золотой линией и чёрным френчем', 'Розовый с золотым и чёрным френчем'),
    '35': ('Вишнёвые ногти с серебряными линиями, акцентные ногти с золотыми блёстками', 'Вишнёвый с серебром и золотом'),
    '36': ('Чёрные ногти с блёстками', 'Чёрные блёстки'),
    '37': ('Молочно-белые ногти с тонким цветочным акцентом', 'Молочный с цветочным акцентом'),
    '38': ('Ногти с белым мраморным дизайном и графическим акцентом', 'Белый мрамор с графикой'),
    '39': ('Розовый френч на длинных квадратных ногтях', 'Розовый френч, длинные'),
    '40': ('Нюдовые ногти с чёрным росчерком и серебряной линией', 'Нюд с чёрным росчерком'),
    '41': ('Синие ногти с блёстками и цветочным акцентом', 'Синий с блёстками и цветком'),
    '42': ('Нюдовые ногти с нарисованными осенними цветами', 'Осенние цветы на нюде'),
    '43': ('Бордовые ногти с акцентом из блёсток', 'Бордо с блёстками'),
    '44': ('Сиреневые ногти с перламутровым блеском', 'Сиреневый с перламутром'),
    '45': ('Ярко-красные гелевые ногти', 'Классический красный'),
    '46': ('Ногти пыльно-лилового цвета с чёрным орнаментом, серебряной полоской и блёстками', 'Пыльно-лиловый с орнаментом и блёстками'),
    '47': ('Длинные ногти-балерины с молочно-голубым омбре и перламутром', 'Голубое омбре с перламутром'),
    '48': ('Чёрные ногти в сочетании с леопардовым принтом на нюде', 'Леопардовый принт и чёрный'),
    '49': ('Молочно-белые ногти с блёстками и нарисованным сердцем', 'Молочный с сердцем и блёстками'),
    '50': ('Жемчужно-белые хромовые ногти квадратной формы', 'Жемчужный хром'),
    '51': ('Фиолетовые глянцевые гелевые ногти', 'Фиолетовый глянец'),
    '52': ('Нюдовые ногти с чёрным френчем, полосками и блёстками', 'Чёрный френч с полосками'),
    '53': ('Розовые ногти с блёстками и перламутром', 'Розовый с блёстками и перламутром'),
    '54': ('Нюдовые ногти с чёрным дизайном из точек и линий', 'Нюд с точками и линиями'),
}

# (deutsch, russisch[, erwartete Anzahl]) — in dieser Reihenfolge ersetzt
TEXT = [
    # Kopf
    ('<html lang="de" class="no-js">', '<html lang="ru" class="no-js">'),
    ('<title>OG Nails — Nageldesign in Simbach am Inn · Olga Görzen</title>',
     '<title>OG Nails — маникюр и дизайн ногтей в Simbach am Inn · Ольга</title>'),
    ('content="Website eines kleinen Nagelstudios mit Preisliste, Lookbook echter Kundennägel, Bewertungen, FAQ und Terminanfrage per WhatsApp. Dunkler Video-Hero mit fließendem Nude-Gel und Blattgold, cremefarbene Seidenflächen, große Serifen-Typografie, Bogenfotos und Szenen, die sich beim Scrollen bewegen. Auch: Landingpage, Studio-Homepage, Maniküre und Gelnägel."',
     'content="Русская версия сайта небольшой ногтевой студии: прайс-лист, галерея настоящих работ, отзывы, частые вопросы и запись через WhatsApp. Тёмный видеоэкран с гелем и сусальным золотом, кремовый шёлк, крупная антиква, фото в арках и анимации при прокрутке."'),
    ('content="OG Nails – Nageldesign in Simbach am Inn. Maniküre, Gelverstärkung & individuelle Designs von Olga Görzen. Mo–Fr 9–16 Uhr, Münchner Str. 81. Termin direkt per WhatsApp anfragen."',
     'content="OG Nails — маникюр и дизайн ногтей в Simbach am Inn. Маникюр, укрепление гелем и индивидуальный дизайн. Пн–Пт 9–16, Münchner Str. 81. Запись через WhatsApp — можно писать по-русски."'),
    ('<link rel="canonical" href="https://ognails-simbach.vercel.app/">', '<link rel="canonical" href="https://ognails-simbach.vercel.app/ru/">'),
    ('<meta property="og:locale" content="de_DE">\n<meta property="og:locale:alternate" content="ru_RU">',
     '<meta property="og:locale" content="ru_RU">\n<meta property="og:locale:alternate" content="de_DE">'),
    ('<meta property="og:url" content="https://ognails-simbach.vercel.app/">', '<meta property="og:url" content="https://ognails-simbach.vercel.app/ru/">'),
    ('content="OG Nails — Nageldesign in Simbach am Inn"', 'content="OG Nails — дизайн ногтей в Simbach am Inn"'),
    ('content="Nageldesign, das man sieht — und das hält. Persönliche Termine bei Olga Görzen in Simbach am Inn."',
     'content="Маникюр, который заметен — и держится. Запись к Ольге в Simbach am Inn."'),
    ('content="Weiße French Manicure auf langen Mandelnägeln von OG Nails"', 'content="Белый френч на длинных миндалевидных ногтях — работа OG Nails"'),
    # strukturierte Daten
    ('"description":"Nageldesign in Simbach am Inn — Maniküre, Gelverstärkung, Nagelverlängerung und individuelle Designs von Olga Görzen.",\n      "url":"https://ognails-simbach.vercel.app/",',
     '"description":"Дизайн ногтей в Simbach am Inn — маникюр, укрепление гелем, наращивание и индивидуальный дизайн.",\n      "url":"https://ognails-simbach.vercel.app/ru/",'),
    ('{"@type":"Question","name":"Wie buche ich einen Termin?","acceptedAnswer":{"@type":"Answer","text":"Am einfachsten per WhatsApp an +49 1523 8931238. Wenn du in der Preisliste einen Preis antippst, ist die Nachricht schon vorformuliert."}}',
     '{"@type":"Question","name":"Как записаться?","acceptedAnswer":{"@type":"Answer","text":"Проще всего через WhatsApp: +49 1523 8931238. Если нажать на цену в прайс-листе, сообщение уже будет готово. Писать можно по-русски."}}'),
    ('{"@type":"Question","name":"Was kostet ein Termin?","acceptedAnswer":{"@type":"Answer","text":"Eine komplette Maniküre kostet 30 €, Maniküre mit Gelverstärkung 55 € (kurz bis mittel) bzw. 60 € (lang). Mit Farbe oder Design 60 bis 70 €. Nagelverlängerung kostet 10 € Aufpreis."}}',
     '{"@type":"Question","name":"Сколько стоит визит?","acceptedAnswer":{"@type":"Answer","text":"Полный маникюр — 30 €, маникюр с укреплением гелем — 55 € (короткие и средние ногти) или 60 € (длинные). С цветом или дизайном — от 60 до 70 €. Наращивание — доплата 10 €."}}'),
    ('{"@type":"Question","name":"Kann ich einen Termin absagen?","acceptedAnswer":{"@type":"Answer","text":"Ja, eine Stornierung ist bis 24 Stunden vor dem Termin möglich."}}',
     '{"@type":"Question","name":"Можно ли отменить запись?","acceptedAnswer":{"@type":"Answer","text":"Да, отменить запись можно не позднее чем за 24 часа."}}'),
    ('{"@type":"Question","name":"Was kostet eine Nagelreparatur?","acceptedAnswer":{"@type":"Answer","text":"Außerhalb der Garantiezeit kostet eine Reparatur 5 € pro Nagel."}}',
     '{"@type":"Question","name":"Сколько стоит ремонт ногтя?","acceptedAnswer":{"@type":"Answer","text":"Вне гарантийного срока ремонт стоит 5 € за ноготь."}}'),
    ('{"@type":"Question","name":"Ist die Beratung im Preis enthalten?","acceptedAnswer":{"@type":"Answer","text":"Ja, die persönliche Beratung zu Form, Länge, Farbe und Design ist inklusive."}}',
     '{"@type":"Question","name":"Входит ли консультация в стоимость?","acceptedAnswer":{"@type":"Answer","text":"Да, личная консультация по форме, длине, цвету и дизайну всегда включена."}}'),
    ('{"@type":"Question","name":"Wo ist das Studio und gibt es Parkplätze?","acceptedAnswer":{"@type":"Answer","text":"Das Studio ist in der Münchner Str. 81 in 84359 Simbach am Inn. Kostenlose Parkplätze gibt es direkt vor der Tür."}}',
     '{"@type":"Question","name":"Где находится студия и есть ли парковка?","acceptedAnswer":{"@type":"Answer","text":"Студия находится по адресу Münchner Str. 81, 84359 Simbach am Inn. Бесплатная парковка — прямо у входа."}}'),
    ('{"@type":"Question","name":"Wann ist das Studio geöffnet?","acceptedAnswer":{"@type":"Answer","text":"Montag bis Freitag von 9 bis 16 Uhr. Samstag und Sonntag ist geschlossen."}}',
     '{"@type":"Question","name":"Когда открыта студия?","acceptedAnswer":{"@type":"Answer","text":"С понедельника по пятницу с 9 до 16 часов. В субботу и воскресенье — выходной."}}'),

    # Kopfzeile & Menü
    ('<a class="skip" href="#preise">Zum Inhalt springen</a>', '<a class="skip" href="#preise">Перейти к содержанию</a>'),
    ('aria-label="OG Nails — zum Seitenanfang"', 'aria-label="OG Nails — в начало страницы"'),
    ('aria-label="Hauptnavigation"', 'aria-label="Основная навигация"'),
    ('      <a href="#preise">Preise</a>\n      <a href="#ueber-mich">Über mich</a>\n      <a href="#galerie">Lookbook</a>\n      <a href="#bewertungen">Bewertungen</a>\n      <a href="#faq">FAQ</a>\n      <a href="#kontakt">Kontakt</a>',
     '      <a href="#preise">Цены</a>\n      <a href="#ueber-mich">Обо мне</a>\n      <a href="#galerie">Работы</a>\n      <a href="#bewertungen">Отзывы</a>\n      <a href="#faq">Вопросы</a>\n      <a href="#kontakt">Контакты</a>'),
    ('<svg aria-hidden="true"><use href="#i-wa"/></svg>Termin anfragen</a>', '<svg aria-hidden="true"><use href="#i-wa"/></svg>Записаться</a>', 2),
    ('<a href="./" hreflang="de" lang="de" aria-label="Deutsch" aria-current="page">DE</a>\n      <a href="ru/" hreflang="ru" lang="ru" aria-label="Русский">RU</a>',
     '<a href="../" hreflang="de" lang="de" aria-label="Deutsch">DE</a>\n      <a href="./" hreflang="ru" lang="ru" aria-label="Русский" aria-current="page">RU</a>'),
    ('aria-label="Menü öffnen"', 'aria-label="Открыть меню"'),
    ('aria-label="Mobile Navigation"', 'aria-label="Мобильная навигация"'),
    ('<a href="#preise"><i>01</i>Preise</a>\n  <a href="#ueber-mich"><i>02</i>Über mich</a>\n  <a href="#galerie"><i>03</i>Lookbook</a>\n  <a href="#bewertungen"><i>04</i>Bewertungen</a>\n  <a href="#faq"><i>05</i>FAQ</a>\n  <a href="#kontakt"><i>06</i>Kontakt</a>',
     '<a href="#preise"><i>01</i>Цены</a>\n  <a href="#ueber-mich"><i>02</i>Обо мне</a>\n  <a href="#galerie"><i>03</i>Работы</a>\n  <a href="#bewertungen"><i>04</i>Отзывы</a>\n  <a href="#faq"><i>05</i>Вопросы</a>\n  <a href="#kontakt"><i>06</i>Контакты</a>'),
    ('<svg aria-hidden="true"><use href="#i-wa"/></svg>Termin per WhatsApp</a>', '<svg aria-hidden="true"><use href="#i-wa"/></svg>Записаться через WhatsApp</a>', 2),
    ('<p class="m-note">Mo–Fr 9–16 Uhr · Münchner Str. 81 · Simbach am Inn</p>', '<p class="m-note">Пн–Пт 9–16 · Münchner Str. 81 · Simbach am Inn</p>'),

    # Hero
    ('<p class="eyebrow">Nagelstudio Olga Görzen · Simbach am Inn</p>', '<p class="eyebrow">Ногтевая студия Ольги · Simbach am Inn</p>'),
    ('<span class="ln"><span>Nageldesign,</span></span>\n        <span class="ln"><span>das man sieht&nbsp;—</span></span>\n        <span class="ln"><span><em>und das hält.</em></span></span>',
     '<span class="ln"><span>Маникюр,</span></span>\n        <span class="ln"><span>который заметен&nbsp;—</span></span>\n        <span class="ln"><span><em>и&nbsp;держится.</em></span></span>'),
    ('<p class="lede">Maniküre, Gelverstärkung und individuelle Designs — persönlich, in Ruhe und abgestimmt auf deine Nagelform. Mit hochwertigen Materialien und über fünf Jahren Erfahrung.</p>',
     '<p class="lede">Маникюр, укрепление гелем и индивидуальный дизайн — внимательно, без спешки и с учётом формы ваших ногтей. Качественные материалы и более пяти лет опыта. Можно говорить по-русски.</p>'),
    ('href="#preise">Preise ansehen <svg', 'href="#preise">Смотреть цены <svg'),
    ('aria-label="Arbeiten aus dem Studio"', 'aria-label="Работы студии"'),
    ('<use href="#i-spark"/></svg>Echte Arbeiten aus dem Studio</div>', '<use href="#i-spark"/></svg>Настоящие работы студии</div>'),
    ('<span>Jahre Erfahrung</span>', '<span>лет опыта</span>'),
    ('<span>zufriedene Kundinnen</span>', '<span>довольных клиенток</span>'),
    ('</b><span>Bewertung</span>', '</b><span>рейтинг</span>'),
    ('<span class="status-txt">Mo–Fr 9–16 Uhr geöffnet</span>', '<span class="status-txt">Открыто Пн–Пт 9–16</span>', 2),
    ('<span>Münchner Str. 81 · Parkplätze vor der Tür</span>', '<span>Münchner Str. 81 · парковка у входа</span>'),
    ('<span>Maniküre</span><span>Gelverstärkung</span><span>French</span><span>Chrom &amp; Glitzer</span><span>Individuelles Design</span><span>Nagelverlängerung</span>',
     '<span>Маникюр</span><span>Укрепление гелем</span><span>Френч</span><span>Хром и блёстки</span><span>Индивидуальный дизайн</span><span>Наращивание</span>', 2),

    # Preise
    ('<p class="eyebrow rv">Leistungen &amp; Preise</p>', '<p class="eyebrow rv">Услуги и цены</p>'),
    ('<h2 class="rv d1">Klare Preise. <em>Kein Kleingedrucktes.</em></h2>', '<h2 class="rv d1">Честные цены. <em>Без мелкого шрифта.</em></h2>'),
    ('<p class="lede rv d2">Klassische Pflege, sauber gearbeitete Gelverstärkung und persönliches Design. Tippe einen Preis an — dann ist deine WhatsApp-Nachricht schon fertig.</p>',
     '<p class="lede rv d2">Классический уход, аккуратное укрепление гелем и индивидуальный дизайн. Нажмите на цену — и сообщение в WhatsApp уже готово.</p>'),
    ('<span>Preisliste</span>', '<span>Прайс-лист</span>'),
    ('<caption>Maniküre &amp; Gel</caption>', '<caption>Маникюр и гель</caption>'),
    ('<span class="sr">Leistung</span></th><th scope="col">kurz–mittel</th><th scope="col">lang</th>',
     '<span class="sr">Услуга</span></th><th scope="col">короткие–средние</th><th scope="col">длинные</th>'),
    ('<b>Komplette Maniküre</b><small>pflegend, in Ruhe</small>', '<b>Полный маникюр</b><small>уход, без спешки</small>'),
    ('data-o="Maniküre komplett — 30 €"', 'data-o="Полный маникюр — 30 €"'),
    ('<b>Maniküre + Gelverstärkung</b><small>stabil, natürlich, langanhaltend</small>', '<b>Маникюр + укрепление гелем</b><small>прочно, естественно, надолго</small>'),
    ('data-o="Gelverstärkung · kurz–mittel — 55 €"', 'data-o="Укрепление гелем · короткие–средние — 55 €"'),
    ('data-o="Gelverstärkung · lang — 60 €"', 'data-o="Укрепление гелем · длинные — 60 €"'),
    ('<b>+ Farbe / einfaches Design</b><small>Maniküre + Gelverstärkung inklusive</small>', '<b>+ цвет / простой дизайн</b><small>маникюр и укрепление гелем включены</small>'),
    ('data-o="Gel + Farbe / einfaches Design · kurz–mittel — 60 €"', 'data-o="Гель + цвет / простой дизайн · короткие–средние — 60 €"'),
    ('data-o="Gel + Farbe / einfaches Design · lang — 65 €"', 'data-o="Гель + цвет / простой дизайн · длинные — 65 €"'),
    ('<b>+ aufwändiges Design</b><small>Maniküre + Gelverstärkung inklusive</small>', '<b>+ сложный дизайн</b><small>маникюр и укрепление гелем включены</small>'),
    ('data-o="Gel + aufwändiges Design · kurz–mittel — 65 €"', 'data-o="Гель + сложный дизайн · короткие–средние — 65 €"'),
    ('data-o="Gel + aufwändiges Design · lang — 70 €"', 'data-o="Гель + сложный дизайн · длинные — 70 €"'),
    ('<caption>Extras</caption>', '<caption>Дополнительно</caption>'),
    ('<b>Nagelverlängerung</b><small>Aufpreis zur gewählten Leistung</small>', '<b>Наращивание</b><small>доплата к выбранной услуге</small>'),
    ('<b>Nagelreparatur</b><small>außerhalb der Garantiezeit, pro Nagel</small>', '<b>Ремонт ногтя</b><small>вне гарантийного срока, за ноготь</small>'),
    ('data-o="Nagelreparatur — 5 € pro Nagel"', 'data-o="Ремонт ногтя — 5 € за ноготь"'),
    ('</svg>Persönliche Beratung inklusive</span>', '</svg>Личная консультация включена</span>'),
    ('</svg>Stornierung bis 24 h vorher</span>', '</svg>Отмена — не позднее чем за 24 ч</span>'),
    ('<p class="menu-hint" id="menuHint">Preis antippen — deine Auswahl erscheint unten mit fertiger WhatsApp-Nachricht.</p>',
     '<p class="menu-hint" id="menuHint">Нажмите на цену — ваш выбор появится внизу вместе с готовым сообщением для WhatsApp.</p>'),

    # Story & Über mich
    ('aria-label="Fünf Jahre. Ein Stuhl. Volle Aufmerksamkeit."', 'aria-label="Пять лет. Одно кресло. Всё внимание — вам."'),
    ('<span>Fünf Jahre.</span><span>Ein Stuhl.</span><span>Volle Aufmerksamkeit.</span>', '<span>Пять лет.</span><span>Одно кресло.</span><span>Всё внимание — вам.</span>'),
    ('<p class="eyebrow rv">Über mich</p>', '<p class="eyebrow rv">Обо мне</p>'),
    ('<p class="statement" id="statement">Bei mir bekommst du keinen Fließbandtermin. Wir nehmen uns Zeit, sprechen über deine Nagelform und deinen Alltag — und finden die richtige Lösung, ob dezente Pflege oder ein auffälliges Set.</p>',
     '<p class="statement" id="statement">У меня не бывает записи «на конвейере». Мы не спешим, обсуждаем форму ваших ногтей и ваш образ жизни — и находим подходящее решение: от деликатного ухода до яркого дизайна.</p>'),
    ('<h2 class="rv">Hallo, ich bin <em>Olga.</em></h2>', '<h2 class="rv">Здравствуйте, я <em>Ольга.</em></h2>'),
    ('<p class="lede rv d1">Ich bin die Inhaberin von OG Nails in Simbach am Inn — und seit über fünf Jahren ist Nageldesign meine Leidenschaft.</p>',
     '<p class="lede rv d1">Я владелица студии OG Nails в Simbach am Inn. Дизайн ногтей — моя страсть уже более пяти лет.</p>'),
    ('<p class="lede rv d2">Ich arbeite mit hochwertigen Materialien, die deine Naturnägel schonen und lange halten. Mein Anspruch ist einfach: Du sollst dich beim Reingehen wohlfühlen — und beim Rausgehen noch ein bisschen wohler.</p>',
     '<p class="lede rv d2">Я работаю с качественными материалами, которые бережно относятся к натуральным ногтям и долго держатся. Мой принцип прост: вам должно быть хорошо, когда вы приходите, — и ещё лучше, когда уходите.</p>'),
    ('<h3>5+ Jahre Erfahrung</h3><p>Handwerk, das man sieht — und das wochenlang hält.</p>', '<h3>5+ лет опыта</h3><p>Видимое мастерство и маникюр, который держится неделями.</p>'),
    ('<h3>Individuell</h3><p>Von schlicht-elegant bis kreativ verspielt — abgestimmt auf dich.</p>', '<h3>Индивидуально</h3><p>От лаконичной элегантности до смелых идей — именно под вас.</p>'),
    ('<h3>Hochwertig</h3><p>Geprüfte, sichere Produkte für Nägel, die in Form bleiben.</p>', '<h3>Качественно</h3><p>Проверенные, безопасные материалы — ногти надолго сохраняют форму.</p>'),
    ('</svg>Kostenlose Parkplätze vor der Tür</span>', '</svg>Бесплатная парковка у входа</span>'),
    ('<use href="#i-clock"/></svg>Mo–Fr 9–16 Uhr</span>', '<use href="#i-clock"/></svg>Пн–Пт 9–16</span>'),

    # Lookbook
    ('<p class="eyebrow">Lookbook · echte Arbeiten aus dem Studio</p>', '<p class="eyebrow">Портфолио · настоящие работы из студии</p>'),
    ('<h2 id="gal-title">Lieblingssets <em>zum Inspirieren.</em></h2>', '<h2 id="gal-title">Любимые работы <em>для вдохновения.</em></h2>'),
    ('aria-label="Lookbook filtern"', 'aria-label="Фильтр работ"'),
    ('aria-pressed="true">Highlights</button>', 'aria-pressed="true">Лучшее</button>'),
    ('data-f="all" aria-pressed="false">Alle</button>', 'data-f="all" aria-pressed="false">Все</button>'),
    ('>Nude &amp; French</button>', '>Нюд и френч</button>'),
    ('data-f="farbe" aria-pressed="false">Farbe</button>', 'data-f="farbe" aria-pressed="false">Цвет</button>'),
    ('>Glitzer &amp; Chrom</button>', '>Блёстки и хром</button>'),
    ('data-f="design" aria-pressed="false">Design</button>', 'data-f="design" aria-pressed="false">Дизайн</button>'),
    ('aria-label="Vorherige Bilder"', 'aria-label="Предыдущие фото"'),
    ('aria-label="Nächste Bilder"', 'aria-label="Следующие фото"'),
    ('<p class="gal-more">Neue Sets jede Woche auf Instagram <a', '<p class="gal-more">Новые работы каждую неделю в Instagram <a'),
    ('@ognails.simbach</a> und <a href="https://www.facebook.com/olga.gerzen.1" target="_blank" rel="noopener">Facebook</a></p>',
     '@ognails.simbach</a> и на <a href="https://www.facebook.com/olga.gerzen.1" target="_blank" rel="noopener">Facebook</a></p>'),
    ('<p class="gal-note">Fotos nachbearbeitet (Licht, Hintergrund, Ärmel) – an den Nägeln selbst ist nichts verändert.</p>',
     '<p class="gal-note">Фото обработаны (свет, фон, рукава) — сами ногти не изменены.</p>'),

    # Ablauf
    ('<p class="eyebrow rv">So einfach geht\'s</p>', '<p class="eyebrow rv">Всё просто</p>'),
    ('<h2 class="rv d1">In drei Schritten <em>zu deinem Set.</em></h2>', '<h2 class="rv d1">Три шага <em>до нового маникюра.</em></h2>'),
    ('<h3>Schreib mir per WhatsApp</h3><p>Mit Wunschleistung und Wunschtag. Tipp: Tippe in der <a href="#preise">Preisliste</a> einen Preis an — dann ist die Nachricht schon vorformuliert.</p>',
     '<h3>Напишите мне в WhatsApp</h3><p>Укажите услугу и удобный день. Совет: нажмите на цену в <a href="#preise">прайс-листе</a> — сообщение уже будет готово.</p>'),
    ('</svg>Jetzt schreiben</a>', '</svg>Написать сейчас</a>'),
    ('<h3>Wir besprechen dein Set</h3><p>Form, Länge, Farbe, Design: Ich berate dich persönlich und finde genau das Richtige für dich.</p>',
     '<h3>Обсуждаем дизайн</h3><p>Форма, длина, цвет, дизайн: я лично проконсультирую вас и подберу то, что подходит именно вам.</p>'),
    ('<h3>Zurücklehnen &amp; genießen</h3><p>Montag bis Freitag, 9–16 Uhr in der Münchner Str. 81 — kostenlose Parkplätze direkt vor der Tür.</p>',
     '<h3>Расслабьтесь и наслаждайтесь</h3><p>С понедельника по пятницу, 9–16, Münchner Str. 81 — бесплатная парковка прямо у входа.</p>'),

    # Bewertungen (Zitate bleiben im Original)
    ('<p class="eyebrow rv">Bewertungen</p>', '<p class="eyebrow rv">Отзывы</p>'),
    ('<h2 class="rv d1">Das sagen <em>meine Kundinnen.</em></h2>', '<h2 class="rv d1">Что говорят <em>мои клиентки.</em></h2>'),
    ('<small>Durchschnittliche Bewertung · 150+ Kundinnen</small>', '<small>Средняя оценка · 150+ клиенток · отзывы в оригинале</small>'),
    ('aria-label="5 von 5 Sternen"', 'aria-label="5 из 5 звёзд"', 3),
    ('<blockquote>', '<blockquote lang="de">', 3),
    ('<span>via Instagram</span>', '<span>в Instagram</span>', 2),
    ('<span>Stammkundin</span>', '<span>постоянная клиентка</span>'),
    ('</svg>Mehr auf Instagram</a>', '</svg>Больше в Instagram</a>'),

    # FAQ
    ('<p class="eyebrow rv">Gut zu wissen</p>', '<p class="eyebrow rv">Полезно знать</p>'),
    ('<h2 class="rv d1">Häufige <em>Fragen.</em></h2>', '<h2 class="rv d1">Частые <em>вопросы.</em></h2>'),
    ('<p class="lede rv d2">Deine Frage ist nicht dabei? Schreib mir einfach — ich antworte dir persönlich.</p>',
     '<p class="lede rv d2">Не нашли ответа? Просто напишите мне — я отвечу лично.</p>'),
    ('</svg>Frage per WhatsApp</a>', '</svg>Спросить через WhatsApp</a>'),
    ('<summary>Wie buche ich einen Termin?<i aria-hidden="true"></i></summary><p>Am einfachsten per WhatsApp an ',
     '<summary>Как записаться?<i aria-hidden="true"></i></summary><p>Проще всего через WhatsApp: '),
    ('+49 1523 8931238</a>. Wenn du in der <a href="#preise">Preisliste</a> einen Preis antippst, ist die Nachricht schon vorformuliert — du musst nur noch deinen Wunschtag ergänzen.</p>',
     '+49 1523 8931238</a>. Если нажать на цену в <a href="#preise">прайс-листе</a>, сообщение уже будет готово — останется только указать удобный день. Писать можно по-русски.</p>'),
    ('<summary>Was kostet ein Termin?<i aria-hidden="true"></i></summary><p>Eine komplette Maniküre kostet 30 €, Maniküre mit Gelverstärkung 55 € (kurz bis mittel) bzw. 60 € (lang). Mit Farbe oder Design liegst du bei 60 bis 70 €. Eine Nagelverlängerung kostet 10 € Aufpreis.</p>',
     '<summary>Сколько стоит визит?<i aria-hidden="true"></i></summary><p>Полный маникюр стоит 30 €, маникюр с укреплением гелем — 55 € (короткие и средние ногти) или 60 € (длинные). С цветом или дизайном — от 60 до 70 €. Наращивание — доплата 10 €.</p>'),
    ('<summary>Kann ich einen Termin absagen?<i aria-hidden="true"></i></summary><p>Ja — eine Stornierung ist bis 24 Stunden vor dem Termin möglich. Schreib mir dafür einfach kurz per WhatsApp.</p>',
     '<summary>Можно ли отменить запись?<i aria-hidden="true"></i></summary><p>Да — отменить запись можно не позднее чем за 24 часа. Просто напишите мне в WhatsApp.</p>'),
    ('<summary>Was kostet eine Nagelreparatur?<i aria-hidden="true"></i></summary><p>Außerhalb der Garantiezeit kostet eine Reparatur 5 € pro Nagel.</p>',
     '<summary>Сколько стоит ремонт ногтя?<i aria-hidden="true"></i></summary><p>Вне гарантийного срока ремонт стоит 5 € за ноготь.</p>'),
    ('<summary>Ist die Beratung im Preis enthalten?<i aria-hidden="true"></i></summary><p>Ja. Form, Länge, Farbe und Design besprechen wir persönlich — die Beratung ist immer inklusive.</p>',
     '<summary>Входит ли консультация в стоимость?<i aria-hidden="true"></i></summary><p>Да. Форму, длину, цвет и дизайн мы обсуждаем лично — консультация всегда включена.</p>'),
    ('<summary>Wo ist das Studio — gibt es Parkplätze?<i aria-hidden="true"></i></summary><p>Münchner Str. 81, 84359 Simbach am Inn. Kostenlose Parkplätze gibt es direkt vor der Tür.</p>',
     '<summary>Где студия и есть ли парковка?<i aria-hidden="true"></i></summary><p>Münchner Str. 81, 84359 Simbach am Inn. Бесплатная парковка — прямо у входа.</p>'),
    ('<summary>Wann hast du geöffnet?<i aria-hidden="true"></i></summary><p>Montag bis Freitag von 9 bis 16 Uhr. Samstag und Sonntag ist das Studio geschlossen.</p>',
     '<summary>Когда вы работаете?<i aria-hidden="true"></i></summary><p>С понедельника по пятницу с 9 до 16 часов. В субботу и воскресенье студия закрыта.</p>'),

    # Termin
    ('<p class="eyebrow rv">Termin vereinbaren</p>', '<p class="eyebrow rv">Запись</p>'),
    ('<h2 class="rv d1">Bereit für <em>dein nächstes Set?</em></h2>', '<h2 class="rv d1">Готовы к <em>новому маникюру?</em></h2>'),
    ('<p class="lede rv d2">Am schnellsten geht\'s per WhatsApp — schreib mir kurz, welche Leistung du möchtest und wann es dir passt. Ich freue mich auf dich!</p>',
     '<p class="lede rv d2">Быстрее всего — через WhatsApp: напишите, какая услуга вам нужна и когда вам удобно. Буду рада вас видеть!</p>'),
    ('</svg>Jetzt per WhatsApp anfragen</a>', '</svg>Записаться через WhatsApp</a>'),
    ('<p class="phone rv d3">Lieber anrufen? <a', '<p class="phone rv d3">Удобнее позвонить? <a'),
    ('<img src="assets/qr-whatsapp.svg" alt="QR-Code: WhatsApp-Chat mit OG Nails öffnen"', '<img src="assets/qr-whatsapp-ru.svg" alt="QR-код: открыть чат WhatsApp с OG Nails"'),
    ('<p><b>Am Laptop?</b>Scan den Code mit dem Handy — WhatsApp öffnet sich mit einer vorbereiteten Nachricht.</p>',
     '<p><b>За компьютером?</b>Отсканируйте код телефоном — WhatsApp откроется с готовым сообщением.</p>'),

    # Kontakt
    ('<p class="eyebrow rv">Kontakt</p>', '<p class="eyebrow rv">Контакты</p>'),
    ('<h2 class="rv d1">Studio <em>Simbach.</em></h2>', '<h2 class="rv d1">Студия <em>в Simbach.</em></h2>'),
    ('<div class="lbl">Adresse</div>', '<div class="lbl">Адрес</div>'),
    ('<small>Kostenlose Parkplätze vor der Tür</small>', '<small>Бесплатная парковка у входа</small>'),
    ('target="_blank" rel="noopener">Route planen <svg', 'target="_blank" rel="noopener">Построить маршрут <svg', 2),
    ('<div class="lbl">WhatsApp · Telefon</div>', '<div class="lbl">WhatsApp · телефон</div>'),
    ('<div class="lbl">E-Mail</div>', '<div class="lbl">E-mail</div>'),
    ('<h3>Öffnungszeiten</h3>', '<h3>Часы работы</h3>'),
    ('<span>Montag</span>', '<span>Понедельник</span>'),
    ('<span>Dienstag</span>', '<span>Вторник</span>'),
    ('<span>Mittwoch</span>', '<span>Среда</span>'),
    ('<span>Donnerstag</span>', '<span>Четверг</span>'),
    ('<span>Freitag</span>', '<span>Пятница</span>'),
    ('<span>Samstag</span><span>geschlossen</span>', '<span>Суббота</span><span>выходной</span>'),
    ('<span>Sonntag</span><span>geschlossen</span>', '<span>Воскресенье</span><span>выходной</span>'),
    ('<p><b>Münchner Str. 81<br>Simbach am Inn</b>Die Karte wird erst nach Klick von OpenStreetMap geladen.</p>',
     '<p><b>Münchner Str. 81<br>Simbach am Inn</b>Карта загружается с OpenStreetMap только после нажатия.</p>'),
    ('id="mapLoad">Karte laden</button>', 'id="mapLoad">Показать карту</button>'),

    # Fußzeile
    ('<p class="foot-about">Nageldesign · hochwertige Designs &amp; saubere Arbeit in der Münchner Straße.</p>',
     '<p class="foot-about">Дизайн ногтей · качественные материалы и аккуратная работа на Münchner Straße.</p>'),
    ('<h4>Studio</h4>', '<h4>Студия</h4>'),
    ('<ul><li><a href="#preise">Preise</a></li><li><a href="#ueber-mich">Über mich</a></li><li><a href="#galerie">Lookbook</a></li><li><a href="#faq">FAQ</a></li></ul>',
     '<ul><li><a href="#preise">Цены</a></li><li><a href="#ueber-mich">Обо мне</a></li><li><a href="#galerie">Работы</a></li><li><a href="#faq">Вопросы</a></li></ul>'),
    ('<h4>Kontakt</h4>', '<h4>Контакты</h4>'),
    ('<h4>Öffnungszeiten</h4>', '<h4>Часы работы</h4>'),
    ('<li>Mo–Fr 09:00 – 16:00</li><li>Sa &amp; So geschlossen</li>', '<li>Пн–Пт 09:00 – 16:00</li><li>Сб и Вс — выходной</li>'),
    ('aria-label="Rechtliches"><a href="impressum.html">Impressum</a><a href="datenschutz.html">Datenschutz</a>',
     'aria-label="Правовая информация"><a href="impressum.html" hreflang="de">Impressum (нем.)</a><a href="datenschutz.html" hreflang="de">Защита данных (нем.)</a>'),

    # Auswahlleiste, Lightbox
    ('<p><span>Deine Auswahl</span><b id="pickTxt"></b></p>', '<p><span>Ваш выбор</span><b id="pickTxt"></b></p>'),
    ('</svg>Per WhatsApp anfragen</a>', '</svg>Записаться через WhatsApp</a>'),
    ('aria-label="Auswahl zurücksetzen"', 'aria-label="Сбросить выбор"'),
    ('aria-label="Termin per WhatsApp anfragen"', 'aria-label="Записаться через WhatsApp"'),
    ('aria-label="Bildansicht"', 'aria-label="Просмотр фото"'),
    ('aria-label="Schließen"', 'aria-label="Закрыть"'),
    ('aria-label="Vorheriges Bild"', 'aria-label="Предыдущее фото"'),
    ('aria-label="Nächstes Bild"', 'aria-label="Следующее фото"'),
]

# Nur auf der deutschen Seite: Hinweis auf die russische Version
LANG_HINT = re.compile(r'<div class="lang-hint" id="langHint".*?</div>\n\n', re.S)

RELINK_ATTRS = re.compile(r'\b(src|href|srcset|imagesrcset|data-src|data-src-wide|data-src-narrow)="([^"]*)"')
LOCAL_PREFIXES = ('assets/', 'css/', 'js/', 'impressum.html', 'datenschutz.html')

# Lateinische Wörter, die auf der russischen Seite stehen dürfen (Marken, Adresse, Namen).
# Jedes andere lateinische Wort in sichtbarem Text gilt als unübersetzt.
LATIN_OK = {
    'og', 'nails', 'whatsapp', 'instagram', 'facebook', 'openstreetmap', 'simbach', 'am', 'inn',
    'münchner', 'str', 'straße', 'olga', 'görzen', 'gerzen', 'impressum', 'qr', 'mail', 'de', 'ru',
    'ognails', 'gmail', 'com', 'sprache', 'deutsch',
    'sylviai', 'laura', 'alexee',  # Namen der Rezensentinnen
}
LATIN_WORD = re.compile(r'[A-Za-zÄÖÜäöüß]{2,}')


def relink(html):
    """Lokale Pfade für die Seite im Unterordner ru/ um eine Ebene anheben."""
    def fix(url):
        url = url.strip()
        return '../' + url if url.startswith(LOCAL_PREFIXES) else url

    def repl(m):
        name, value = m.group(1), m.group(2)
        if 'srcset' in name:
            parts = [p.strip().split(' ') for p in value.split(',')]
            value = ', '.join(' '.join([fix(p[0])] + p[1:]) for p in parts)
        else:
            value = fix(value)
        return f'{name}="{value}"'

    return RELINK_ATTRS.sub(repl, html)


def translate_shots(html):
    def alt(m):
        num = m.group(2)
        if num not in SHOTS:
            sys.exit(f'Foto nails-{num}: keine russische Beschreibung in SHOTS')
        return f'{m.group(1)}{SHOTS[num][0]}"'

    html = re.sub(r'(<img\b[^>]*?nails-(\d+)-\d+\.webp[^>]*?\balt=")(?=[^"])[^"]*"', alt, html)

    def cap(m):
        return f'{m.group(1)}{SHOTS[m.group(2)][1]}{m.group(3)}'

    return re.sub(r'(<button type="button" class="shot"[^>]*>.*?nails-(\d+)-640\.webp.*?<span class="cap">).*?(</span></button>)', cap, html)


def leftovers(html):
    """Sichtbare Texte und Attribute, die nach der Übersetzung noch deutsch aussehen."""
    body = re.sub(r'<script\b.*?</script>|<svg\b.*?</svg>', ' ', html, flags=re.S)
    body = re.sub(r'<blockquote lang="de">.*?</blockquote>', ' ', body, flags=re.S)
    body = re.sub(r'&[a-z]+;', ' ', body)
    chunks = re.findall(r'>([^<>]+)<', body)
    chunks += re.findall(r'\b(?:alt|aria-label|title|data-o)="([^"]*)"', body)
    chunks += re.findall(r'<meta (?:name|property)="(?:description|claude:search|og:title|og:description|og:image:alt)" content="([^"]*)"', body)
    ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1)
    chunks += re.findall(r'"(?:name|text|description)":"([^"]*)"', ld)
    return [c.strip() for c in chunks if any(w.lower() not in LATIN_OK for w in LATIN_WORD.findall(c))]


def main():
    html = relink(SRC.read_text(encoding='utf-8'))
    html, hints = LANG_HINT.subn('', html)
    if hints != 1:
        sys.exit('Sprachhinweis (#langHint) in index.html nicht gefunden')
    html = translate_shots(html)
    errors = []
    for entry in TEXT:
        de, ru = relink(entry[0]), relink(entry[1])
        expected = entry[2] if len(entry) > 2 else 1
        found = html.count(de)
        if found != expected:
            errors.append(f'{found}× statt {expected}×: {entry[0][:100]}')
            continue
        html = html.replace(de, ru)
    if errors:
        sys.exit('Deutsche Bausteine passen nicht mehr zu index.html:\n  ' + '\n  '.join(errors))
    rest = leftovers(html)
    if rest:
        sys.exit('Noch nicht übersetzt:\n  ' + '\n  '.join(rest))
    DST.parent.mkdir(exist_ok=True)
    DST.write_text(html, encoding='utf-8')
    print(f'{DST.relative_to(ROOT)} geschrieben, {len(TEXT)} Bausteine + {len(SHOTS)} Fotos übersetzt')


if __name__ == '__main__':
    main()
