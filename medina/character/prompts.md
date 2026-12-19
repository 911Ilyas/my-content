# Персонаж для серии «Моя ошибка в Медине»

**Кто он:** русскоязычный паломник (например, из Дагестана или Татарстана), в белом тобе и белой тюбетейке-такие. Рассказывает о своих ошибках, чтобы зритель их не повторил.
**Главное правило:** лица не видно. Два варианта, сгенерируй оба и выбери:
- **Вариант 1:** стилизованный 3D-персонаж с гладким лицом без черт (без глаз, носа, рта).
- **Вариант 2:** лицо никогда не показываем: спиной, в профиль в тени, или лицо скрыто тенью.

Промпты на английском: генераторы понимают их лучше.
Где генерировать: **Gemini (Nano Banana)** — лучше всех держит одного и того же персонажа; также Midjourney (`--cref` + `--oref`), ChatGPT Images.

---

## Шаг 1. Лист-референс персонажа (делаем один раз)

### Вариант 1: 3D без черт лица
```
Character reference sheet of one stylized 3D male character, soft clay / Pixar-like render.
A Muslim pilgrim, early 30s, slim build, wearing a clean white Saudi-style thobe (long white robe),
a white knitted taqiyah prayer cap, simple brown leather sandals, a small dark travel backpack.
His face is completely smooth and featureless: no eyes, no nose, no mouth, no eyebrows,
only a short neat dark beard outline on the jaw. Skin tone light olive.
Show 5 views on one sheet: front, 3/4 front, side profile, back, and 3/4 back.
Neutral light-grey studio background, soft even lighting, consistent proportions in all views,
no text, no labels, no other people.
```

### Вариант 2: лицо скрыто
```
Character reference sheet of one stylized 3D male character, soft cinematic render.
A Muslim pilgrim, early 30s, slim build, wearing a clean white Saudi-style thobe,
a white knitted taqiyah prayer cap, brown leather sandals, a small dark travel backpack.
His face is never visible: in every view the face is hidden in deep shadow or turned away from the camera.
Show 5 views: back, 3/4 back, side silhouette against a bright window, seen from behind sitting, hands close-up holding a phone.
Neutral light-grey background, consistent proportions, no text, no other people.
```

**Сохрани лучший лист: это «паспорт» персонажа.** Во все следующие генерации загружай его как референс и пиши в начале:
`Use the attached character reference. Keep exactly the same character, outfit and proportions.`

---

## Шаг 2. Сцены (9:16, вертикально)
К каждому промпту добавляй в конце:
`Vertical 9:16, cinematic soft light, realistic environment, stylized 3D character, no text, no women, no other faces visible.`

| # | Сцена | Промпт |
|---|---|---|
| 1 | Сидит, держится за голову (ошибка) | `The same character sitting on the edge of a bed in a small rented apartment, one hand on his head in regret, suitcase open on the floor, warm evening light from the window.` |
| 2 | Смотрит в телефон, сомневается | `The same character standing in a hotel corridor, looking down at his phone with worry, holding the phone with both hands.` |
| 3 | Идёт по улице, далеко и жарко | `The same character walking alone along a long hot street in an Arabian city at noon, heavy backpack, tired posture, seen from behind.` |
| 4 | Отдаёт деньги незнакомцу | `Close-up of the character's hands giving a thick stack of Saudi riyal banknotes to another man's hand, only hands visible, tense mood.` |
| 5 | Читает договор | `The same character sitting at a small table reading a printed rental contract, pen in hand, focused, top-down 3/4 angle.` |
| 6 | Видеозвонок, рад | `The same character holding a phone on a video call, the phone screen shows a bright clean apartment interior, he gives a thumbs up with the other hand.` |
| 7 | Получает ключи | `Close-up of the character's hand receiving apartment keys with a small key tag, warm light, happy mood.` |
| 8 | Идёт к мечети на рассвете | `The same character seen from behind walking calmly towards a large mosque with white minarets at dawn, peaceful mood, other pilgrims far away as small silhouettes.` |
| 9 | Указывает на зрителя (призыв) | `The same character standing facing the camera, pointing at the viewer with one hand, featureless face, friendly confident pose, simple blurred street background.` |

---

## Шаг 3 (по желанию). Оживить картинку в видео
Kling / Veo / Runway, режим image-to-video, 5 секунд:
```
Subtle natural motion: the character breathes, slightly moves his head and hands,
cloth of the thobe moves gently in the wind, camera slowly pushes in. No talking mouth,
no face changes, keep the same character. No text.
```
Если генератора видео нет, Claude сам анимирует картинки (медленный зум, параллакс, лёгкое покачивание).

---

## Вариант 3 (выбран): аниме-стиль, как рисованная Медина
Тёплая рисованная аниме-графика в духе японских полнометражных мультфильмов (мягкие акварельные фоны, облака, солнечный свет). Персонаж в белом тобе. Явно нарисованный, поэтому честно и не «фейк». Лицо можно показывать в простом аниме-стиле или прятать (спиной/в профиль), если решим «без лица».

### Лист-референс
```
Character reference sheet, hand-drawn anime style like a classic Japanese animated feature film,
soft watercolor shading, clean line art. One young Muslim man, early 30s, slim, short neat dark beard,
wearing a clean white thobe (long white robe), white knitted taqiyah cap, brown leather sandals,
small dark backpack. Calm, kind expression. Views: front, 3/4, side, back, walking pose.
Plain warm off-white background, consistent proportions, no text, no other people.
```

### Сцены (добавлять в конце: `Vertical 9:16, same hand-drawn anime style, warm sunlight, soft clouds, no text, no women.`)
| # | Сцена | Промпт |
|---|---|---|
| 1 | Улица Медины | `The same character walking along a sunny street of an Arabian city with white low buildings, palm trees, small shops with arabic-style awnings, a large white mosque with minarets far in the background, big white clouds in a blue sky.` |
| 2 | Ошибка: держится за голову | `The same character sitting on a suitcase on a hot sidewalk, holding his head in regret, phone in hand, afternoon light.` |
| 3 | Квартира | `The same character opening the door of a bright clean apartment with simple furniture, sunlight through the window, view of minarets outside.` |
| 4 | Рынок фиников | `The same character at a date market stall, many baskets of dates, warm evening light, lanterns.` |
| 5 | Ифтар | `The same character sitting on a carpet with a simple iftar: dates, water, bread, golden sunset light, men far away in the background.` |
| 6 | Идёт к мечети на рассвете | `The same character seen from behind walking towards a large white mosque with green dome and minarets at dawn, peaceful pink sky.` |
| 7 | Призыв | `The same character smiling and pointing at the viewer, holding a phone with a messenger app, simple sunny street background.` |

### Оживление (Kling / Veo / Runway, image-to-video, 5 сек)
```
Gentle anime-style animation: the character walks slowly, the thobe moves in the wind,
clouds drift, birds fly across the sky, leaves sway. Keep the same drawing style and character. No text.
```
Важно: не рисуем реальный интерьер Мечети Пророка и не выдаём рисунок за конкретную квартиру. Квартиры — только реальные кадры брата.

---

## Шаблон сценария серии
1. **Крючок (2 сек):** «Я ошибся, когда…»
2. **Ошибка (8–10 сек):** что сделал и чем это кончилось.
3. **Урок (8–10 сек):** как надо было.
4. **Призыв (3 сек):** «Хочешь квартиру рядом с Харамом без таких ошибок? Напиши мне в Telegram».
