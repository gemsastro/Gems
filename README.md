# Gems Astro website

A bilingual (English and Hindi) shop and consultation website for Jyotish remedy items: rudraksha, japa malas, gemstones and yantras. It is free to host, works on computers and phones, and can be installed like an app.

## What the website does

**For customers**
- **Home:** dark hero with moving line-art slides of Lord Shiva and Radha-Krishna, a Sanskrit shloka with meaning, and a clickable logo that always returns home.
- **Shop:** product catalogue by category, search, filters, prices, and drawings until real photos are added.
- **Product pages:** benefits (as tradition, not promises), types, how to wear, care, how to check it is genuine, and certificate details.
- **Saved items and compare:** a heart to save favourites; compare up to 3 products side by side.
- **Gemstone finder:** suggests a traditional stone from ascendant (lagna) or birth month, with a reminder to consult first.
- **Cart and checkout:** pay by UPI (app link and QR code), Razorpay, PayPal, cash on delivery (if switched on) or "confirm on WhatsApp first". Every order gets a number like 20260012.
- **Book a consultation:** pick a day and time in Indian time. Booked times are greyed out and struck through, and nobody can book the same time twice (when n8n is connected). Or book through your Google Calendar booking page.
- **Chat assistant:** answers common questions, shows products, takes enquiries and bookings (call-back or Google Calendar), and hands over to WhatsApp. It remembers the conversation on that device; a Clear button wipes it.
- **Call and WhatsApp everywhere:** header icons, chat, floating buttons and footer, all to +91 870 077 9537.
- **Enquiry numbers:** every booking, enquiry, bulk request and order gets a number (year + 4 digits) that the customer sees and sends to you on WhatsApp.
- **Bulk orders:** a form for temples, events and shops.
- **Trust:** certification section (lab reports, rudraksha X-ray, hallmark), real reviews only, videos from your YouTube channel, a Learn section with articles, and FAQ.
- **Customer care:** shipping, returns, payment methods, privacy, terms, ring size calculator and order tracking by WhatsApp.
- **Updates:** a sign-up for festival and new-arrival updates, with clear consent.
- **Installable app:** on Android (Install button) and iPhone (Share, then Add to Home Screen). Opens full screen and works offline once visited.

**For you (behind the scenes)**
- Every enquiry, booking and order can be emailed to you (Web3Forms, free) and, with n8n, saved to your Google Sheet and sent to Telegram, with its enquiry number.
- Products, prices and texts live in three small files you can edit yourself (below).
- An automatic test (tests/full_test.py) checks 62 things before each release.

## How the files fit together

There is no software to install. It is a folder of plain files that any web host can serve (GitHub Pages, Netlify, Cloudflare Pages, or your own server).

## Which file do I edit?

| I want to… | Open this file |
|---|---|
| Add, change or remove a **product**, change a **price**, hide a product | `catalog.js` (the PRODUCTS list) |
| Add, rename or remove a **category** | `catalog.js` (the CATEGORIES list at the top) |
| Change phone, WhatsApp, email, address, hours, UPI, Razorpay, PayPal, consultation hours | `config.js` |
| Add real reviews, YouTube videos, FAQ answers, Learn articles, policies | `content.js` |
| Change the design, layout or wording of page sections | `index.html` (only if you are comfortable with HTML) |

You never need to touch `index.html` for everyday updates.

## Common edits (in catalog.js)

- **Change a price:** find the product and change `price: 1100` to the new number. `price: 0` shows "Ask for price". `priceFrom: true` shows "from ₹…".
- **Hide a product for now:** change `show: true` to `show: false`.
- **Remove a product:** delete its whole block, from `{` to `},`.
- **Add a product:** copy an existing block, paste it below, and give it a new `id` (any short word that is not already used). Its `category` must be one of the category keys (`rudraksha`, `mala`, `gem`, `yantra`, or a new one you add).
- **Add a photo:** put the picture in an `images` folder and set `photo: "images/my-photo.jpg"`.
- **Add a category:** copy one category block in CATEGORIES, change its key (e.g. `bracelet`) and its text, then use that key in products. A category with no products still shows, with a placeholder picture.

After an edit, open `index.html` in a browser to check it. If a product doesn't show, press F12, then click Console: the site tells you which product has a problem (for example, a repeated id or an unknown category).

**Important:** keep the commas and quote marks. Every line inside a block ends with a comma, and text goes inside "double quotes".

## Enquiry numbers and booked times

Every booking, enquiry, bulk request and order gets a number like **20260001**: the year, then four digits.

- **With n8n connected** (`apiUrl` filled in `config.js`), numbers come from n8n and run in order across all customers. A consultation time booked by anyone is struck out for everyone, and n8n refuses a second booking of the same time, even if two people press the button together. Numbers can skip (for example 20260002 missing) when a booking is refused. That is normal.
- **Without n8n** (`apiUrl` empty), the site still works. The number is the year plus 4 random digits, and a booked time is struck out only on that customer's own phone or computer. Fine for the first days. Connect n8n before you advertise.

The n8n workflow is in `n8n/gems-astro-website-api.json`. In n8n: click **Workflows**, then **Import from file**. Click **Publish/Activate**. Then put your n8n address followed by `/webhook` into `apiUrl`. Each accepted enquiry is passed, with its number, to your "A. Website leads" workflow (webhook path `gemsastro-crm`), which saves it to Google Sheets and sends the Telegram alert.

## How to open it on another computer or phone

**On a computer (Windows or Mac): just to look at it**
1. Copy the zip to the computer and unzip it (right-click, then Extract All on Windows; double-click on Mac).
2. Open the gems-astro folder and double-click index.html. It opens in your browser and everything works, even with no internet (fonts look plainer offline).
3. Keep all the files together in that folder. index.html alone will not show products.

Two things only work from a web address, not from a file: installing it as an app, and the offline mode.

**On a phone: put it online first (free, about 15 minutes)**
Phones do not open a downloaded web page properly (iPhone shows a plain preview with nothing working), so give the site a free web address and open that:
1. Create a free account at github.com.
2. Click the + at top right, then New repository. Name it gemsastro.github.io (use your GitHub username in place of gemsastro), set it to Public, and click Create.
3. Click "uploading an existing file". Drag in everything inside the unzipped gems-astro folder, not the folder itself, and click Commit changes.
4. In the repository click Settings, then Pages. Under Branch choose main, then Save.
5. After 1 to 2 minutes, open https://gemsastro.github.io on any phone or computer. Share that link with customers.
6. To install it like an app: on Android tap Install (or the browser menu, then Install app); on iPhone, in Safari tap Share, then Add to Home Screen.

**Quick look on a computer with app features (optional)**
If Python is installed: open a terminal in the folder, run python -m http.server, and open http://localhost:8000.

**Updating later**
Change the file (usually catalog.js, config.js or content.js), upload it to the same GitHub repository (Add file, then Upload files), and raise the number in sw.js VERSION (ga-v12 to ga-v13). The live site updates in a minute or two.

## File list

- `index.html`: the page itself (design and behaviour)
- `config.js`: your contact details and settings
- `catalog.js`: categories, products, prices
- `content.js`: reviews, videos, FAQ, articles, policies
- `sw.js`, `manifest.json`, `icons/`: make it installable as an app on Android and iPhone
- `n8n/gems-astro-website-api.json`: the n8n workflow for enquiry numbers and booked times
- `tests/full_test.py`: the automated test (62 checks) used before release
