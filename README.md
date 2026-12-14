# Application Tracker
#### Video Demo: https://youtu.be/GWi-C8w4gMs
#### Description:

Application Tracker is a web app that turns the text of an application page (a university programme, a job ad, a scholarship) into a checklist of everything you need to submit before the deadline. You paste the page, Google's Gemini model extracts the opportunity's name, its deadline and the items it requires, and the app tracks your progress with countdowns and progress bars.

## The problem

When I started applying to several programmes, every page listed its requirements differently: some in collapsible sections, some scattered across the page, some only hinted at. The usual answer is a spreadsheet filled in by hand, which is slow, easy to get wrong, and never tells you what's urgent. I wanted the typing done for me and the urgency made visible.

## How it works

1. Register and log in.
2. Open an opportunity's official page, expand all its sections, copy everything and paste it into **Add opportunity**.
3. The app sends the text to Gemini with a structured output schema, so the reply always has the same shape: the opportunity's name, its deadline (date, time and time zone) and a list of to-dos.
4. The opportunity and its to-dos are saved. The homepage lists your opportunities with their deadline, days left and progress ("3 of 9").
5. On an opportunity's page you tick to-dos as done, watch the progress bar fill, add anything the AI missed, delete anything it got wrong, and view the original pasted text.

## Files

- **app.py**: the Flask application. It holds the database connection (one connection per request, closed after each request, with foreign keys switched on), `login_required`, two ownership helpers (`get_owned_opportunity` and `get_owned_todo`) and every route: register, log in, log out, the homepage, adding an opportunity, viewing an opportunity and its original text, ticking, adding and deleting to-dos, and deleting an opportunity.
- **extractor.py**: everything about the AI. The Pydantic models `Todo` and `Opportunity` define the shape of Gemini's answer. The `instructions` hold my ten extraction rules. `extract_opportunity(text)` calls Gemini and validates the reply. The app and my test script use this same function, so what I tested is what users get.
- **helpers.py**: `days_left`, which turns a deadline and its time zone into the number of days remaining, and `deadline_label`, which turns that number into "23 days left", "Due today" or "Deadline passed". Both are available to the templates.
- **spike.py**: a small script that runs the extractor on a saved sample page and prints the result. I used it to test every prompt change.
- **schema.sql**: three tables (`users`, `opportunities` and `todos`), linked by foreign keys with `ON DELETE CASCADE`.
- **templates/**: `layout.html` (the shared layout, a nav bar that changes with login state, and error alerts), `index.html` (the list of applications), `register.html`, `login.html`, `add.html`, `opportunity.html` (the checklist) and `source.html` (the original text).
- **eval/**: two versions of Oxford's MSc in Advanced Computer Science page (one fully expanded, one copied with its sections collapsed) and my hand-written answer key for each.
- **requirements.txt** and **.env.example**: the pinned dependencies, and the environment variables the app needs.

## Design choices

### What counts as a to-do
Only items required for the application to be submitted. Eligibility criteria (such as degree class), optional items, anything after submission (interviews, offer conditions) and the application form itself are left out. Conditional items, such as an English test "if your first language is not English", are included, and users delete them if they don't apply. A missing to-do can cost someone an application, while an extra one costs a click. If a page only hints at a requirement, a careful reader's conclusion counts: a heading about application fee waivers means there is a fee.

### Short names, details stay with the source
To-dos are short names. The details (word limits, minimum scores) stay on the original page, so the app stores the pasted text and shows it one click away. Storing it also means extraction can be re-run after a prompt improvement, and users keep a copy if the page changes or disappears.

### Deadlines and time zones
The main deadline belongs to the opportunity. A to-do gets its own deadline only if the page gives it a different one. Otherwise it stays empty and falls back to the main deadline, so each fact is stored once. Deadlines are stored as `YYYY-MM-DD HH:MM` with a named time zone such as `Europe/London`, because "UK time" means GMT in winter and BST in summer. The AI copies what the page says, and Python does the maths with `zoneinfo`. Countdowns use the institution's time zone. AI output is treated as untrusted input: an unrecognised date or time zone shows no countdown rather than crashing the page.

### Security and data
Every route that reads or changes an opportunity or a to-do first checks that it belongs to the logged-in user, so nobody can reach someone else's data by changing a number in the URL. Every change uses POST, passwords are hashed, and Jinja's autoescaping means pasted pages are shown, never run. Deleting an opportunity deletes its to-dos automatically. The homepage gets every opportunity's progress from one query (`LEFT JOIN` with `GROUP BY`) instead of one query per opportunity.

### Smaller choices
- Python's built-in `sqlite3` instead of the CS50 library.
- Pasted text only. URL input was considered, but the model can fetch a stale cached copy, and I couldn't store exactly what it read.
- No editing: deleting and re-adding a to-do covers it.
- The Extract button is disabled, with a spinner, while extraction runs, so an impatient second click can't create a duplicate.

## Evaluating the AI

I wrote an answer key for each sample by hand and compared Gemini's list against it, measuring recall (how many real to-dos it found) and precision (how many of its items were real).

- **First run on the collapsed page:** recall 6/8 (75%), precision 6/7 (86%), and it listed the application form as a to-do. The cause was that my answer keys used reasonable inference, but my prompt never asked for it. Adding rules 9 and 10 raised the score to 8/8.
- **Expanded page:** Gemini listed a certified translation of transcripts that my key didn't have. My own rule 4 required it, so the key was wrong, not the model. With the key fixed, it scored 9/9.
- **Speed:** one extraction took 68.6 seconds. Setting Gemini's thinking level to low brought most runs to 6–12 seconds, but the model then missed the English test on the collapsed page twice (7/8). Instead of paying for more thinking, I added a general example to rule 9, and it scored 8/8 on both runs. A regression check on the expanded page still gave 9/9.

All of this tuning used two versions of one page. The numbers show the prompt *can* work; they don't prove it generalises.

## Limitations and future work

- Evaluation covers one university's page. Testing on unseen pages, including job ads, is the most important next step.
- Gemini's free tier sometimes rejects requests as overloaded (about one in three on one morning). The app shows a friendly error, and falling back to a second model would help.
- Extraction takes from a few seconds to about 40 seconds, depending on page length and server load.
- The app isn't deployed. That would need protection for the shared API key, a persistent database and longer request timeouts.

## How to run

```bash
pip install -r requirements.txt
cp .env.example .env    # add a Gemini API key from Google AI Studio and a random SECRET_KEY
sqlite3 tracker.db < schema.sql
flask run
```

## Credits and AI use

The layout is based on Bootstrap 5.3's starter template. The database connection and `login_required` follow patterns from Flask's documentation, and the register and login routes are adapted from my CS50 Finance solution. I used Claude (Anthropic) as a tutor throughout: it explained concepts and errors, reviewed my code and discussed design decisions with me, as noted in each file's comments.
