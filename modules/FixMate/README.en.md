# FixMate

🇩🇰 [Læs på dansk](README.md)

[![Release](https://img.shields.io/github/v/release/Sipper2901/FixMate)](https://github.com/Sipper2901/FixMate/releases)

**Your home's service log in Home Assistant.** FixMate remembers filter changes, service, warranties and receipts, and tells you when something is due.

<img src="docs/overblik.png" width="260" alt="Overview of tasks"> <img src="docs/ting.png" width="260" alt="A cooker hood with tasks and a receipt"> <img src="docs/kvittering.png" width="260" alt="One receipt for several things">

## Features

- 🧰 **Everything in your home in one place.** Add it yourself, or tick the devices Home Assistant already knows and add them all at once.
- 💡 **Suggested tasks** for 21 kinds of things, such as cooker hoods, smoke alarms, washing machines, heat pumps, cars and 3D printers.
- 🔩 **Spare parts.** Note which parts a thing uses, with part number and a link to the shop. Then one tap puts them on the shopping list.
- 🤝 **Lent out.** Write who borrowed the drill and when it is due back. You are told that day, and again after a week. You can also ask Assist: *Who has borrowed the drill?*
- 👷 **Tradespeople.** Save the plumber and the electrician with number and email, and choose them on a task. Then you call straight from the task or from the message on your phone.
- 📑 **Subscriptions and contracts.** Enter mobile, streaming, insurance and the gym with price, minimum term and notice period. You are told 14 days before the last day to cancel and can tap *Keep it* in the message. See also what it all costs per month.
- 💰 **What does the home cost?** See subscriptions and service together per month and year, what costs the most, and what you have bought. Go back to earlier years.
- 🏷️ **What is it worth now?** FixMate estimates the value from price, age and type. It is shown on each thing and in the list for insurance.
- 🎁 **Gift cards.** Save the amount, code and expiry date. You are told 30 and 7 days before it expires, and you can subtract what you have used.
- 🚗 **The car.** Enter the next inspection, and you are told 30 and 7 days before. Enter kilometres and price when you fill up or charge, and see how much it uses and what a kilometre costs with service and repairs. Enter which tyres are on, and you are told when to change them and can see where the others are.
- 🎨 **Paint and colours.** Save the colour code, gloss, brand and shop for each room, so you can buy the right one again. Add it to the shopping list with one tap.
- ✍️ **Write to the shop.** When something breaks, FixMate drafts a letter in Danish or English with purchase date, model, serial number and the fault. You edit it and send it yourself.
- ↩️ **Returns.** Enter the last day to send a thing back, and you are told before it is too late.
- 🔔 **A message on your phone** when a task is due, and again after a week. Tap *Done* or *In a week* in the message.
- 🏷️ **A label on the thing.** Print a QR code or use an NFC tag. Scan it, and the thing opens with its manual and tasks. On iPhone it arrives as a message you tap.
- 💬 **Ask the manual.** Write *What does E24 mean?*, and your AI answers from the manual you added. Receipts are not sent. The answer can be wrong.
- 🛡️ **Saved by the warranty.** Enter what a free repair would have cost, and it is counted.
- 🎙️ **Talk to Assist:** *I've changed the filter*, *What needs maintenance?* or *Is the washing machine under warranty?*
- 📟 **Sensors can speak up.** Get a task when e.g. the filter is below 10%.
- 🧾 **Receipts.** Take a picture or choose a PDF, and put it on one or more things. Purchase date and shop come along, and you can always download it again.
- ⚖️ **Right to claim and warranty kept apart.** You see clearly when they end, and are told 30 days before.
- 🔎 **An estimate from the shop.** FixMate knows over 250 shops in Denmark and abroad. You can always choose another length for each thing.
- ✨ **Let an AI read the receipt** if you like. It fills in date, shop, price, model and serial number when they are printed there. You check it before it is saved. It can also read receipts that are already on a thing.
- 💾 **Export and import.** Download everything as one file, including receipts and manuals. When you import it, you can add what you're missing or replace everything.
- 🎨 **Your own look.** Tap the palette at the top and choose colour, style and light or dark. It follows you on every screen.
- 🏠 **RoomMate.** Choose a device on the thing, and [RoomMate](https://github.com/Sipper2901/RoomMate) 0.9.0 shows purchase date and warranty when you tap it.
- 📘 **Service record.** Selling the car or a machine? Print everything done to it, with dates, kilometres, pictures and what is due next, or save it as a PDF for the buyer. You choose whether the prices are included.
- 📋 **For insurance.** Get a list of your things room by room with price, purchase date, serial number and receipts. Print it, save it as a PDF or download it for a spreadsheet. It also shows what's missing a price or a receipt.
- 📖 **History and cost**, so you can see what service has cost this year.
- 💰 **The cost of a lifetime.** See on each thing what it has cost in total with service and repairs, and what that is per year. If something breaks, *Repair or replace?* works out which is the better deal.
- 📷 **Before and after.** Take pictures before you start and when the task is done. They are kept in the history and included in the backup.
- 🛒 **Needs.** Put the filter on your shopping list with one tap.
- 📅 The tasks are also a **calendar**, a **to-do list** and a **card** in Home Assistant.

## Right to claim and warranty

**The right to claim** is given by law. **The warranty** is an extra that the shop or maker chooses to give.

| Bought in | Estimated right to claim |
|---|---|
| Denmark and most EU countries | 2 years |
| Sweden, Spain, Portugal | 3 years |
| Norway, Iceland | 5 years for things meant to last, otherwise 2 years |
| Netherlands, Finland | Depends on the thing. 2 years is set as the safe choice |
| United Kingdom, Ireland | Up to 6 years, but harder to prove over time |
| Outside Europe, or from a private seller | Unknown, so enter it yourself |

The warranty is shown as unknown unless the shop has a fixed one, such as 5 years on power tools from Bauhaus in Denmark or 3 years on Parkside from Lidl.

**This is an estimate, not legal advice.** What the receipt and the shop say applies. If a foreign online shop sells to your country, your own country's rules usually apply. Then choose your country under *Bought in*. Read more at [ECC-Net](https://www.eccnet.eu).

Open the home cost overview for a five-year estimate covering recurring subscriptions, service and one potential replacement per item at its typical lifespan. Estimates use current prices and recorded data only.

## ✨ All Mate apps in one

Open **✨ → Customize home** to choose favorites, large text, simple view, today’s schedule and monthly savings. These settings apply across updated Mate apps for your account in this browser. Simple view puts remaining shortcuts under **All tools**. Use **Reset layout** to return to defaults.

Tap ✨ at the top. The menu is the same in all seven apps and only shows what your apps can use.

- ☀️ **Today.** The most important things from every app in one place. In the evening it also shows what is open or on before you go to bed.
- 📷 **Scan anything.** Take a photo of a receipt, a bottle, a filament spool, a parcel message or a rating plate, and the right app opens with the fields filled in. It needs an AI that can read photos. The photo is only sent to the one you have chosen in Home Assistant.
- 🎉 **Guests** and 🧳 **We're going away.** One tap gets every app ready for your guests, or puts the home on pause until you are back.
- 💰 **Saved.** What the apps have saved you this month and this year. Estimates are marked.
- 🔔 **Notifications.** Quiet at night, wait until I'm home, and several messages gathered into one. Smoke, water, timers and other urgent things always get through.
- 🔎 **Search everything.** Type *drill*, for example, and it looks through all your Mate apps at once.
- 📅 **The week ahead.** Bins, appointments, tasks, dinners, birthdays and warranties for the next seven days. Choose a phone to get it as one weekly message too.
- ↩️ **Undo.** When you delete something, a button right afterwards puts it back.
- 🚀 **Get started.** See what the app has found in your Home Assistant and set it up with one tap.
- 🌙 **Good night.** The last things before bed: what is open or switched on, what happens tomorrow, and what needs to come out of the freezer.
- 🩺 **Health check.** One tap shows whether all your apps are well and what you can do if something isn't. If an app can't save or fetch data for a day, you're told on the phone you choose.
- 💾 **Backup of all apps.** One tap gives you one file with everything from all your Mate apps, including photos, receipts and 3D models. When you import it again, you first see what is in it and choose which apps to use it for. Passwords and keys are not included. Keep the file where only you can get to it.
- 🗓️ **Automatic backup.** Switch it on, and a backup is saved every week in the folder `mates_backup` next to your configuration. The four newest are kept. Tap *Try* to see whether one works without changing anything. Download a copy to your computer now and then, because the folder is on the same disk.

### Ask Mate and privacy

Open ✨ → Ask Mate. Try *What is happening tomorrow?* or *What is urgent?* You can also pick one of six buttons. Answers use the summary already loaded. Your question stays in the browser. Overlaps mean identical start times in the weekly summary. The assistant does not change settings.

Check the selected image provider under ✨ → Privacy before scanning. Images may leave your home. Mate keeps up to four temporary scans in memory. Each scan is available only to its user for up to five minutes. Receipts forwarded to an app follow that app’s retention rules.

On a shared screen you can hide details in the card. This is a display preference. Use an account with appropriate permissions on shared devices.

```yaml
type: custom:mates-card
private: true
```

Update all installed Mate apps together, restart Home Assistant and reload the browser. Restoring requires confirmation. Select the file again if another preview has replaced it or an hour has passed. Keep backups private. Use only fictional information in bug reports.

### Plan across apps

Open **✨ → Shared plans**, choose Guests, Before a trip or Maintenance, and pick a date in the next seven days. The checklist adapts to connected apps and shows that day's weekly entries. Arrows open apps with dedicated panels.

Checking a step only updates the list. Checks are local to your account in this browser by default. Without local storage, local checks last only while the window is open.

**For multiple devices**, choose **Sync on this device → Enable sync** in Shared plans on each device using the same Home Assistant account. Local checks are added to existing account checks. Home Assistant stores checked steps by date and list for your account, without appointment text. The window covers today and the next six days.

With sync enabled, open lists on the same account automatically show checks added or removed on other devices. Select **Show remaining steps only** to hide completed items. Turn the filter off to change a check.

You can also select **Refresh checks**. After a connection failure, refresh and verify your change. **Use this browser only** starts a blank local list and keeps account checks. If the option is missing, update all installed Mate apps and restart Home Assistant.

In **✨ → The week**, filter by app or show simultaneous starts. The marker requires the same date and time in at least two apps. It does not compare durations.

### Shared menu access

As a Home Assistant administrator, open ✨ → Privacy → Shared menu access. Select an account and save one of these options.

- **Standard access** is the default for existing and new accounts.
- **Count only** shows the number of important items today. The server omits details and blocks shared menu actions, searches and scans.
- **Count only for 1, 8 or 24 hours** blocks access automatically when time runs out.
- **No access** also hides the count.

These controls apply to ✨ and mates-card across updated apps. Administrators retain access. They do not restrict individual apps, notifications or other Home Assistant features. Close existing views after changing access because previously loaded data may remain visible until the next refresh. Update all installed Mate apps together before use.

Open ✨ → Try examples to find overlapping events in a fictional calendar without changing anything in your home.

In **Health check**, copy a report containing fixed categories and counts. It excludes names, entity IDs and log text. Review it before sharing.

## Together with the other Mate apps

- 🛒 **[MenuMate](https://github.com/Sipper2901/MenuMate):** What a task needs can go on the shopping list by itself when it is due. A receipt in MenuMate can be saved to a thing with one tap.
- 🔁 **[WattMate](https://github.com/Sipper2901/WattMate)** and **[PrintMate](https://github.com/Sipper2901/PrintMate):** Service by use, e.g. descaling after 50 washes or oiling after 200 print hours.
- ⚠️ **[WattMate](https://github.com/Sipper2901/WattMate)** notices when a machine uses far more power than usual. You get a task that also says if you can still claim.
- 📦 **[PostMate](https://github.com/Sipper2901/PostMate):** Was there a new thing in the parcel? FixMate opens with the name filled in.

You don't need the other apps. If one isn't installed, anything that belongs to it isn't shown at all.

## Installation

1. Open Marketplace (formerly HACS) in Home Assistant, tap the three dots and choose **Custom repositories**.
2. Add `https://github.com/Sipper2901/FixMate` as an **Integration**, download FixMate and restart. Requires Home Assistant 2026.2 or later.
3. Go to **Settings → Devices & services → Add integration** and choose **FixMate**.
4. Open **FixMate** in the menu and choose phones under the cog. Tap *Send a test*. If you want receipts read, choose an AI too.

## Actions

| Action | What it does |
|---|---|
| `fixmate.mark_done` | The task is done. `task` is the name, e.g. *Hood: Wash the grease filter*. Optional `cost` and `note` |
| `fixmate.postpone` | Postpones the task by `days` days |
| `fixmate.get_tasks` | Answers with the tasks that are due. `days` is how far ahead to look |

The event `fixmate_task_done` is sent every time a task is done.

## Good to know

- **Diagnostics:** if something is wrong, open *Settings → Devices & services → FixMate → ⋮ → Download diagnostics*. The file shows how the app is set up, but no names, addresses, notes or codes.
- **The suggestions are rules of thumb.** Always follow the manual, especially for smoke alarms, heating and cars.
- **Everything stays in your home.** FixMate uses no cloud and no account. If you choose an AI, the receipt is sent to it, so pick a local one if it mustn't leave the house. Receipts are kept in the folder `fixmate` next to your configuration and are part of Home Assistant's backup.
- Anyone who can sign in to Home Assistant can see and edit the service log, including the receipts.
- If you remove the integration, the service log and files stay, so they are there again if you set it up anew.
- A file can be 10 MB, and there is room for 10 files per thing.
- FixMate tells you what you have written. It doesn't know whether a filter is dirty unless a sensor measures it.

## Get started with ✨

Select **Get started** to try a fictional day and choose beginner or expert view in the shared menu. Use **Personalize** to adjust it later.

**Together** combines today's agenda, urgent updates and your due PostMate tasks. Link your account to a person to see your tasks. See drinks for planned meals or choose a guest menu. Enter runtime, kWh and a deadline for a WattMate price estimate for cooking or printing. Nothing starts automatically. Check spare part and model name matches manually. FixMate tasks appear in RoomMate rooms linked to the relevant area. Update connected apps for all suggestions.

**My data** can copy your layout, portion samples, models, work list, stock and projects between devices. Compare copies, save a selected list to your account and download it on another device in the same installation. Reopen the list. Transfers are manual and replace the entire selected copy.

## Safer changes

Enable automatic sync separately on each device and for each of the five lists. This shares the entire list through your account while open. Checks run on changes, reconnection and every 30 seconds in a visible tab. Conflicts preserve both copies. Choose one in **✨ → My data** and reopen the list. Layout transfers remain manual.

**Undo** restores the last local copy. Repair keeps the damaged copy locally and restores the previous list or an empty list. Repair disables sync.

Before a shared restore, a separate verified copy of current app data is saved in the installation. It is replaced at the next restore and does not rotate weekly copies. Local browser lists are outside the app backup.

## Suggestions for you

Workshop uses due dates or historical intervals and median costs for a 90-day estimate. Enter manufacturer lifespan to estimate a replacement year.

Choose **Show first** or **Hide category** in the planner. Preferences are stored locally per user and can be reset. Suggestions use no external AI and send no notifications.

## Customize the planner

Open **Get started → Try demo** to practice with fictional data. Close the demo to return. **Beginner** collapses most sections and **Expert** opens all of them. Use ☆ next to a section to add a shortcut. Large text, high contrast and shortcuts are remembered for your account in this browser.

### Transfer your view

Under **Get started → Transfer or reset view**, download shortcuts, mode, text size and contrast as JSON. Load the file in the same app on another device. No lists or user IDs are included. Undo a transfer or reset while the planner is open.
