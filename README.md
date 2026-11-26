# Averrin Homelab

Карта домашней инфраструктуры на 26 ноября 2026 года. Показывает пути доступа через LAN и Cloudflare, ThinkCentre с Coolify, мониторинг на DietPi, экран LilyGO и резервные копии в R2.

![Карта домашней инфраструктуры](docs/homelab.svg)

Список ресурсов сверён с Coolify. Назначение связей и внешние компоненты взяты из заметок Homelab, Home Assistant и t4-infra. Схема показывает логические связи и группирует ресурсы Coolify по назначению.

## Сборка

Для SVG нужны Python 3.11+ и PyYAML. Для PNG дополнительно нужны `rsvg-convert` (librsvg) и шрифт DejaVu Sans.

```sh
uv sync --locked
uv run build.py             # out/homelab.svg и out/homelab.png
uv run build.py --svg-only  # только SVG
```

Для обновления схемы отредактируйте `inventory.yaml`. Чтобы добавить локальные адреса к приватному экспорту, создайте рядом игнорируемый Git файл `inventory.local.yaml` с ключами `thinkcentre` и `dietpi`, затем запустите `uv run build.py --unredacted`. Файлы с адресами появятся в `out/` с суффиксом `-unredacted`.

## Лицензия

Форк [Goblinmine/homelab-diagram](https://github.com/Goblinmine/homelab-diagram). Код и глифы распространяются по лицензии [MIT](LICENSE).
