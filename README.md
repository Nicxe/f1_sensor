![F1 Sensor. Your home. On race time. A lamp glows beside a TV showing a Formula 1 race.](static/img/readme/header.jpg)

# F1 Sensor for Home Assistant

**The TV follows one car. Your dashboard can follow the rest.**

Hi, I’m Niklas. I build F1 Sensor, a free, open-source Formula 1 integration for Home Assistant. Follow a qualifying lap, find your driver on the map or let the flags change the lights in your living room.

⭐ [Star F1 Sensor](https://github.com/Nicxe/f1_sensor) to help other fans find it. The best way to support my work is with a one-time or monthly contribution through [GitHub Sponsors](https://github.com/sponsors/Nicxe). You can also [buy me a coffee](https://buymeacoffee.com/niklasv). Thank you!

[Install F1 Sensor](#install-f1-sensor) · [Documentation](https://nicxe.github.io/f1_sensor/) · [Latest release](https://github.com/Nicxe/f1_sensor/releases/latest)

<!-- The three dashboard screenshots use the F1 Sensor v6.3.2 modular card
     in frontend-tests/modular.html with sample data. The Monza map uses
     frontend-tests/fixtures/map-catalog-2026.json with simulated car positions.
     The generated header is based on the flag light demo below. -->

## Follow a qualifying lap, minisector by minisector

Leclerc hasn’t finished sector three yet. How’s his lap going? Look at the four coloured blocks under **S3** in the first row.

![Qualifying example. Leclerc has four coloured blocks under S3 with five still empty. Norris has finished the sector in 25.605 seconds.](static/img/readme/qualifying.png)

Each block represents a short stretch of track called a **minisector**. Purple means fastest overall, green means a personal best and yellow means the segment was recorded without a personal or overall best. The time above the blocks covers the whole sector.

In the card editor, open **Timing → Content and columns** and choose **S1 with minisectors**, **S2 with minisectors** and **S3 with minisectors**. For live timing, turn on **Enable live F1 API** in the integration settings.

[Add minisectors to your card](https://nicxe.github.io/f1_sensor/cards/minisectors)

## Where’s my driver?

The broadcast cuts to the pits. How close is Norris to Leclerc? Find **NOR** on the map and check the gap in the timing table. In this example, Norris is 5.372 seconds behind Leclerc.

![Monza on lap 12. Twelve car markers appear beside the top five drivers, their gaps and tyres, and two Race Control messages.](static/img/readme/track-map.png)

In the card editor, choose **Add module → Track map**. To see live positions, [connect a Formula 1 account](https://nicxe.github.io/f1_sensor/features/f1tv-auth) with access to the live position feed. You can also follow the cars in Replay Mode when the archive includes their positions.

[Set up Track map](https://nicxe.github.io/f1_sensor/features/track-map)

## Let the flags light up your room

A yellow flag comes out. The lamp beside your TV turns yellow. When the track clears, it turns green.

![A lamp beside the TV changes colour as the track status changes during a race.](static/img/flag-light-demo.gif)

With live data enabled, import the **Track Status** blueprint, choose your **Session Status** and **Track Status** sensors and pick an RGB light.

If your lamp gives away the flag before you see it on TV, [Live Delay](https://nicxe.github.io/f1_sensor/features/live-delay) lets you match your lights and dashboard to your stream.

[Set up a flag light](https://nicxe.github.io/f1_sensor/blueprints/track-status-light)

## What time is qualifying where you live?

For your first dashboard, I’d start with the **Race weekend** preset. It shows a countdown, session times in your time zone and the forecast for lights out when available.

![The Monza weekend in two columns. Qualifying starts at 16:00 in Stockholm. A circuit map sits above the weather and race-start forecast.](static/img/readme/race-weekend.png)

For this view, I added a circuit map and arranged the modules in two columns. You can build it without a Formula 1 account.

[Build your first dashboard](https://nicxe.github.io/f1_sensor/getting-started/first-dashboard) · [Customise the layout](https://nicxe.github.io/f1_sensor/cards/modular)

## Watching the race tonight?

Switch on [No Spoiler Mode](https://nicxe.github.io/f1_sensor/features/no-spoiler-mode) **before the session starts**. When you’re ready, [Replay Mode](https://nicxe.github.io/f1_sensor/features/replay-mode) can run the timing and lights alongside your own video. You’ll need a connected Formula 1 account and a session with archived timing data.

## Install F1 Sensor

1. In Home Assistant 2026.11 or later, open **Settings → Marketplace**, search for **F1 Sensor** and select **Install**. On older supported versions, download it through HACS and restart Home Assistant.
2. Restart Home Assistant if prompted and follow the setup steps. If setup doesn’t open, go to **Settings → Devices & services → Add integration** and search for **F1 Sensor**.
3. On your dashboard, select **Edit dashboard → Add card → F1 Sensor**, choose **Race weekend** and save.

Want to try live timing between races? Choose **Follow the session** in the card editor. Set **Preview data** to **Sample data**, then choose **Qualifying**.

[Installation guide](https://nicxe.github.io/f1_sensor/getting-started/installation) · [Troubleshooting](https://nicxe.github.io/f1_sensor/help/overview)

## What does race day look like at your place?

I’d love to see what you’ve built. [Show me your dashboard](https://github.com/Nicxe/f1_sensor/discussions/categories/show-and-tell) or tell me what you’ve automated in the [Home Assistant Community Forum](https://community.home-assistant.io/t/formula-1-racing-sensor/880842).

[Report a bug](https://github.com/Nicxe/f1_sensor/issues) · [Translate on Weblate](https://hosted.weblate.org/engage/f1-sensor/) · [Contribute code or docs](CONTRIBUTING.md)

Thanks to [everyone who’s contributed](https://github.com/Nicxe/f1_sensor/graphs/contributors), tested a beta or shared an idea. See you at the next race!

— Niklas

---

F1 Sensor is an unofficial project and is not associated with the Formula 1 companies. F1, FORMULA ONE, FORMULA 1, FIA FORMULA ONE WORLD CHAMPIONSHIP, GRAND PRIX and related marks are trade marks of Formula One Licensing B.V.

[MIT License](LICENSE)
