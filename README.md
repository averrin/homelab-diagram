# Averrin Homelab

Карта домашней инфраструктуры на 27 ноября 2026 года. На ней показаны шлюз UniFi с физическими портами, две точки U7 Lite, VLAN, локальные узлы, семь маршрутов Cloudflare Tunnel Shodan и ресурсы Coolify.

![Карта домашней инфраструктуры](docs/homelab.svg)

Провайдерский роутер T-Mobile стоит перед WAN UniFi. У него отдельная сеть Wi-Fi с телевизором. UniFi раздаёт ещё две сети. По данным UniFi, лампа у второго стола, лампа в гостиной и реле лампы подключены к IoT Wi-Fi. Инвентарь Zigbee пока ожидает подтверждения.

Модели, состояния портов, согласованные скорости и каналы точек доступа сверены с локальным [UniFi Network API](https://developer.ui.com/network/v11.0.97/getadopteddevicedetails). Привязки портов шлюза взяты из скриншота UniFi и уточнения владельца. Digitus подключён к LAN 1. Пунктир отмечает кабель, на котором UniFi показывает состояние DOWN. Номера портов на самом Digitus показаны без привязок к устройствам. Таблица справа показывает маршруты [Cloudflare Tunnel](https://developers.cloudflare.com/api/resources/zero_trust/subresources/tunnels/subresources/cloudflared/subresources/configurations/methods/get/), а также проверенные приложения Access. Порты в этой таблице относятся к HTTP-адресатам туннеля.

## Сборка

Для SVG нужны Python 3.11+ и PyYAML. Для PNG дополнительно нужны `rsvg-convert` (librsvg) и DejaVu Sans.

```sh
uv sync --locked
uv run build.py             # out/homelab.svg и out/homelab.png
uv run build.py --svg-only  # только SVG
```

Публичные данные хранятся в `inventory.yaml`. Для приватного экспорта добавьте локальные IP, подсети, SSID и домены в игнорируемый Git файл `inventory.local.yaml`. Имена ключей указаны в полях `*_key` публичного инвентаря. Команда `uv run build.py --unredacted` сохраняет приватные файлы в `out/` с суффиксом `-unredacted`.

## Лицензия

Форк [Goblinmine/homelab-diagram](https://github.com/Goblinmine/homelab-diagram). Код и глифы распространяются по лицензии [MIT](LICENSE).
