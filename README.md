# Життєворот

Додаток-подарунок з усіма випусками YouTube-каналу [«Життєворот»](https://www.youtube.com/@zhyttevorot).

- `app/` — готовий додаток (його показує GitHub Pages)
- `update_channel.py` — шукає нові відео на каналі (RSS) і перезбирає додаток
- `build_app.py` — збирає `app/` з основи, даних і дизайну
- `.github/workflows/onovlennia.yml` — запускає перевірку кожні 6 годин

Записи для перегляду без інтернету: файли `app/media/<код відео>.mp4|m4a|mp3`.
