<p align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/logo-wide-dark.png"><img src="docs/logo-wide.png" alt="BarMate" width="400"></picture></p>

<p align="center"><b>Make real drinks from the bottles you already have.</b><br>A home bar in Home Assistant with a very honest bartender.</p>

<p align="center">
<a href="https://github.com/Sipper2901/BarMate/releases/latest"><img alt="Version" src="https://img.shields.io/github/v/release/Sipper2901/BarMate?label=version&color=c23a86"></a>
<a href="https://github.com/Sipper2901/BarMate/actions/workflows/tests.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/Sipper2901/BarMate/tests.yml?branch=main&label=tests"></a>
<img alt="Home Assistant 2026.2+" src="https://img.shields.io/badge/Home%20Assistant-2026.2%2B-18bcf2">
<a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/MIT-ff7a1a"></a>
</p>

*[Dansk udgave](README.md)*

<img src="docs/img/bar-en.webp" width="100%" alt="The bar with its shelves and the bartender">

> **Status: first version.** Bugs and ideas are welcome under [Issues](https://github.com/Sipper2901/BarMate/issues).

## What it does

🍾 **Shelves your way.** Spirits, liqueurs, wine, beer, sodas and fruit each have a shelf. Tap what you want to use and the bartender shows what you can make. Tap *Rearrange* to move bottles, reorder shelves or make your own. Everything is stacked, so you never scroll sideways.

🍷 **The wine shelf.** Tap a wine to see what it goes with, how cold to serve it and when to drink it. Save country, grape, vintage, stars and your own note.

🍹 **114 drinks, alcohol-free ones too.** See what you can make now and what is only one thing short. If a bottle is missing, it suggests something else from the shelf.

📺 **Party screen.** Show on the TV whose drink is ready, who is waiting and a code guests can order with. It opens in a browser and uses the guest menu's link.

⭐ **Tasting.** Guests give stars from their own phones, blind if you like, and the night gets a winner. The scores are hidden until you finish. The results are kept, so you can find the winner again next time you shop.

🧾 **The night's bill.** See what was drunk while the bar was open, what it cost, and what each person owes if you split it. Add snacks too, and copy the bill into a message. At the bottom are the bottles from the night that are empty or running low, so you can put them on the shopping list with one tap. It is worked out from the prices of the bottles and is found under *Wishes*.

📝 **Your own drinks.** Write a recipe, edit it later, or make your own version of one of the 114. Send it to a friend as text or a QR code.

🫗 **Step by step.** Amounts in cl, a shake timer and scaling for more glasses. Afterwards what you used comes out of stock, and you can undo it.

🧔 **Mix your own.** Hold a bottle to pour, shake, and serve. The bartender tells you what is missing before you use the good bottles.

🧑‍🎤 **Choose your bartender.** Tap the bartender and pick one of twelve, or make your own with hair, beard, skin tone, glasses and apron. Add a name if you like.

🎡 **Wheel of fortune.** Let the wheel pick from what you can make, your favourites, the wishes or alcohol-free drinks.

💬 **Wishes.** Write for example *something fresh with gin, not too sweet*. Several people can wish, and the bartender finds one that suits everyone. It works without AI.

📷 **Scan the label.** Photograph the front and back of one bottle, or take several photos with many bottles. The AI first copies what the label says, and numbers that aren't on the label are left out. If it is unsure, it tells you. You always approve before anything is saved.

🏷️ **Barcodes.** Scan the code on the bottle with the app's camera or a photo, or type the digits. BarMate knows almost 119,000 drinks without going online and asks Open Food Facts and UPCitemdb about the rest. If nobody knows the bottle, take a photo of it and scan the code afterwards. Next time BarMate knows it with everything you entered.

🗂️ **217 kinds in 27 categories.** From peated whisky, mezcal and sake to falernum, bitter lemon and kombucha.

💰 **What the bar is worth.** Enter prices yourself or let the AI estimate them. Estimates are marked *ca.*, and your own prices are never changed.

🔒 **Do not touch.** Lock the good bottles. They stay on the shelf but are never used in a drink.

💾 **Export and import.** Save the whole bar with photos as a file. When you open it again, add only what you're missing or replace everything.

🪫 **When something runs out.** Get a message on your phone, or have the bottle put on the shopping list, when it is nearly empty. A bottle with four or five stars is a favourite: it tells you even when another of the same kind is on the shelf, and the favourites have their own button in the stock.

🛒 **Buy next.** See which bottle unlocks the most new drinks.

📱 **Guest menu.** Guests scan a QR code and order from their own phone without logging in. They are told when the drink is ready.

🔔 **Messages and a bar screen.** Get a message on your phone when a guest orders. The bar screen shows the queue on a tablet, groups identical drinks and keeps the display on. Open it directly at `/barmate#board`.

👅 **What your guests like.** Write what Anna likes and rate what she gets. The bartender then suggests drinks for her. Only guests you add yourself are remembered.

🎄 **Decorations for the season.** The bar and the bartender dress up for the seasons, Christmas, New Year, carnival, Easter, midsummer, Halloween and more. Add your own special days, or turn decorations off.

📊 **The bar's year.** Drinks made the most, best ratings, busiest month and the value of what was used.

🎉 **Plan a party.** Choose the number of guests and drinks. BarMate works out what is missing and puts it on the shopping list.

⏳ **Drink first.** BarMate remembers when a bottle was opened and suggests drinks for the ones that lose their taste first. The one that will soon be too old is also shown in the ✨ menu with drinks to use it in.

🎙️ **Talk to the bar.** Ask Home Assistant's Assist: *What can I make at the bar?*, *Which wine goes with salmon?*, *How do I make a Negroni at the bar?*, *What should we drink first?* or *Spin the drinks wheel*.

<table><tr><td width="50%"><img src="docs/img/drinks-en.webp" width="100%" alt="Drinks you can make now"></td><td width="50%"><img src="docs/img/trin-en.webp" width="100%" alt="Step by step"></td></tr><tr><td><img src="docs/img/bland-en.webp" width="100%" alt="Mix your own"></td><td><img src="docs/img/hjul-en.webp" width="100%" alt="The wheel"></td></tr></table>

<img src="docs/img/pynt.webp" width="100%" alt="The bar decorated for Christmas, New Year, Easter and Halloween">

<img src="docs/img/bartendere.webp" width="100%" alt="Twelve bartenders to choose from">

## With MenuMate and RoomMate

BarMate works on its own. If you have the others, they find each other.

**[MenuMate](https://github.com/Sipper2901/MenuMate)**

- Soft drinks, juice, wine, beer, lime and cream from MenuMate's stock appear on the shelf with a green *MM* and are deducted when you make a drink.
- What you are missing can go on MenuMate's shopping list.
- From MenuMate 0.44.0 every dish has a *What goes with it?* button. It suggests bottles from your bar, and the one you choose is taken out of stock. Locked bottles are never suggested.
- From MenuMate 0.45.0 *See offers* shows this week's nearby leaflet offers on what the bar or the party is missing.
- From MenuMate 0.46.0 and BarMate 0.7.0, MenuMate can plan a whole *evening with guests*. BarMate picks the drinks, and the bottles go on the same shopping list as the food.
- **Optional:** suggest something to drink with today's dish. It is off by default, and it only suggests something you have in stock.

**[RoomMate](https://github.com/Sipper2901/RoomMate)**

- Give the switch *BarMate Bar* an area and place it in the 3D home. Turning it on opens the bar and starts the scene you have chosen.

Your stock page can suggest up to three purchases when they unlock at least two drinks. It checks combinations among 12 candidate products, calculating one drink at a time.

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

- 🎂 **[PostMate](https://github.com/Sipper2901/PostMate):** When there is a birthday within three days, BarMate suggests drinks and says what is missing. Children only get suggestions without alcohol.
- 📦 **[PostMate](https://github.com/Sipper2901/PostMate):** Was there a bottle in the parcel? BarMate opens with the name filled in. Guests' waiting orders are part of today's overview.
- 🛒 **[MenuMate](https://github.com/Sipper2901/MenuMate):** Almost empty bottles can go on the shopping list by themselves. Turn it on in the settings.

You don't need the other apps. If one isn't installed, anything that belongs to it isn't shown at all.

## Installation

1. Open Marketplace (formerly HACS) in Home Assistant, tap the three dots and choose **Custom repositories**.
2. Add `https://github.com/Sipper2901/BarMate` as an **Integration**, download BarMate and restart.
3. Go to **Settings → Devices & services → Add integration** and choose BarMate.
4. Open **BarMate** in the sidebar and tap **Add** or **Paste a list**.

**Scanning and price estimates** need an AI under *AI Task* in Home Assistant that can read images. Choose it in BarMate's settings. The photo is sent to the AI you choose and is then removed from the media folder.

**Paste a list** with one thing per line:

```
3 x Aperol 70 cl
Gordon's Gin 70 cl, 1/2 left
Orange juice 1 l
```

## The guest menu

It is off until an administrator turns it on under **Wishes → Guest menu**. Your Home Assistant then has one page that anyone with the link can open without logging in.

- Guests only see the bar's name and the drinks you can make now. They can order but not change anything.
- You can choose which drinks are on the menu and limit the drinks with alcohol for each guest. The limit counts the name the guest types, so it is a help and not a control.
- 💧 After every second drink with alcohol the page suggests a glass of water, which can be ordered with one tap. You choose how often, or turn it off.
- The bar stays open if Home Assistant restarts.
- Orders are only taken while the bar is open, at most 15 a minute.
- The link has a long random key. **New link** makes the old code useless.
- *On your wifi* uses Home Assistant's local address, *From anywhere* the external one. Set them under **Settings → System → Network**. If your guests are on a guest network without access to Home Assistant, only *From anywhere* works.

## Dashboard and automations

Dashboard card: `type: custom:barmate-card`

| Action | What it does |
| --- | --- |
| `barmate.make_drink` | Makes a drink and updates stock |
| `barmate.spin_wheel` | Picks a random drink you can make now |
| `barmate.add_wish` | Leaves a wish at the bar |
| `barmate.get_drinks` | Returns the drinks you can make now |
| `barmate.pair_food` | Finds a bottle and drinks on the shelf for a dish |
| `barmate.use_bottle` | Uses some of a bottle without making a drink. With no amount, what is left in the open one |
| `barmate.put_back` | Undoes it again |
| `barmate.plan_party` | Picks drinks for the guests and answers what to buy. Used by MenuMate |

There are also sensors for number of drinks, bottles, running low and value, and the events `barmate_drink_made`, `barmate_running_low` and `barmate_wish_added`. The latter carries `who`, `text` and `order`, so you can get a message on your phone when a guest orders.

## Good to know

- **Diagnostics:** if something is wrong, open *Settings → Devices & services → BarMate → ⋮ → Download diagnostics*. The file shows how the app is set up, but no names, addresses, notes or codes.
- Wishes, food suggestions and the bartender's taste are fixed rules, not AI. They won't always hit the mark.
- Everyone in the home can use the bar. Only administrators can change settings or empty it.
- The built-in database is an extract of [Open Food Facts](https://world.openfoodfacts.org) (data under ODbL, see [THIRD_PARTY.md](THIRD_PARTY.md)). Volunteers make it and it has mistakes, so correct what is wrong. If it doesn't know a barcode, Open Food Facts and [UPCitemdb](https://www.upcitemdb.com) are asked online. Only the digits are sent, and only when you scan.
- The wine advice is about the type of wine and is only a guide.
- Everything is stored locally in Home Assistant and is part of your backup.
- Suggestions for guests are only about taste. Never use them for allergies.
- How long an open bottle keeps its taste is an estimate. Smell and taste it before you use it.
- The recipes are in [`catalog.json`](custom_components/barmate/frontend/catalog.json). New ones are welcome.

BarMate is for adults of legal drinking age. Standard drinks are an estimate and must never be used to judge whether you can drive.

## Get started with ✨

Select **Get started** to try a fictional day and choose beginner or expert view in the shared menu. Use **Personalize** to adjust it later.

**Together** combines today's agenda, urgent updates and your due PostMate tasks. Link your account to a person to see your tasks. See drinks for planned meals or choose a guest menu. Enter runtime, kWh and a deadline for a WattMate price estimate for cooking or printing. Nothing starts automatically. Check spare part and model name matches manually. FixMate tasks appear in RoomMate rooms linked to the relevant area. Update connected apps for all suggestions.

**My data** can copy your layout, portion samples, models, work list, stock and projects between devices. Compare copies, save a selected list to your account and download it on another device in the same installation. Reopen the list. Transfers are manual and replace the entire selected copy.

## Safer changes

Enable automatic sync separately on each device and for each of the five lists. This shares the entire list through your account while open. Checks run on changes, reconnection and every 30 seconds in a visible tab. Conflicts preserve both copies. Choose one in **✨ → My data** and reopen the list. Layout transfers remain manual.

**Undo** restores the last local copy. Repair keeps the damaged copy locally and restores the previous list or an empty list. Repair disables sync.

Before a shared restore, a separate verified copy of current app data is saved in the installation. It is replaced at the next restore and does not rotate weekly copies. Local browser lists are outside the app backup.

## Suggestions for you

Party plan remembers your chosen taste in the browser and shows drinks in stock for your guests and potential swaps. Check labels and the full queue.

Choose **Show first** or **Hide category** in the planner. Preferences are stored locally per user and can be reset. Suggestions use no external AI and send no notifications.

## Customize the planner

Open **Get started → Try demo** to practice with fictional data. Close the demo to return. **Beginner** collapses most sections and **Expert** opens all of them. Use ☆ next to a section to add a shortcut. Large text, high contrast and shortcuts are remembered for your account in this browser.

### Transfer your view

Under **Get started → Transfer or reset view**, download shortcuts, mode, text size and contrast as JSON. Load the file in the same app on another device. No lists or user IDs are included. Undo a transfer or reset while the planner is open.
