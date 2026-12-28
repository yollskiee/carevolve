"""Manual test checklist for the Carevolve prototype (Phase 9 Step 6; RO3).

The researcher runs these cases by hand in a web browser, as a second check next to the automated tests
(tests/test_functional.py and tests/test_simulated_profiles.py). No students take part (ERC4 exemption): every
profile is fictional. Each case names the automated case it repeats, so the two can be compared.

The expected results come from the same pre-set expectations as the automated cases, with the exact values (careers,
fits, first skills) that the automated run of 10 Dec 2026 read off the screens. Updated on 11 Dec 2026 for the Phase 10 redesign: the steps
now use the homepage, the skill studio and the top bar, and section H checks the new features (their values were read
off the redesigned app; the careers, fits and skill lists did not change). Updated on 12 Dec 2026 for the resume
import: section I checks it with the fictional sample resumes in tests/fixtures/resumes/ (written by
tests/resume_fixtures.py); its values were read off the app with AppTest and match tests/test_resume.py. Updated on
14 Dec 2026 for the simpler screens of 12-13 Dec and the layout of 14 Dec. The steps and expected results now use the
screens' new names and buttons: 'Get started', the 'Select skills' / 'Upload resume' switch, the career cards and
tabs, 'Target career', 'Why this skill', 'View details', About's 8 sections, and the 'Your profile' menu that replaced
the sidebar. MT-29 also checks the round trip through the top bar and that no screen has a sidebar. MT-43 also checks
the widths at different window sizes. All values were read off the app again with AppTest; the careers, fits and skill
lists did not change. Updated on 15 Dec 2026 for the improvements of that day (docs/carevolve-progress.md): everyday
skill names (Python, Teamwork, Microsoft Office; tools in brackets such as 'Spreadsheets (e.g. Excel)' in the pickers,
'Spreadsheets (Excel)' when a resume named Excel), career cards that give the role and fit together ('Software
Developer role · 78% fit', with 'What does 78% fit mean?') and the 2027 projection apart, no 'Close call' note, the
first three skills to learn shown first (ties marked), one message after a resume import, and observed mentions on
Jobs beyond IT; section J (MT-55 to MT-62) checks the new features: the fictional resume, the career report, 'Copy my
plan', practice tasks, two sessions and keyboard access. All values were read off the app again with AppTest; the
careers, fits and skill lists did not change. Updated on 16 Dec 2026 for the approved homepage (Homepage V3):
MT-01, MT-36 and MT-43 describe the new welcome, its 25-second film with the seek bar and the time, and the stacked
layout on a tablet or phone; the other 59 cases are unchanged. Updated again on 16 Dec 2026 for the top bar that is
now the same on all six pages and for the homepage sections that rise into view each time: MT-29 checks the top bar on
every page, MT-36 the sections rising again after scrolling back up, MT-43 the phone menu's new look; the other 59
cases are unchanged. Updated on 17 Dec 2026 for the final improvements (docs/carevolve-progress.md): MT-10 confirms
'Clear all skills' in its dialog; MT-14, MT-56 and MT-62 read the fit as 'A model estimate: ...'; MT-20 and MT-57 use
'Why this skill and how to learn it', which now starts with 'How to learn it' and 'Try this'; MT-41 reads About's
'Broad IT role' figure; section K (MT-63 to MT-72) checks the new features: the dialog that asks before work is
thrown away (Cancel, Escape, a click outside, confirm), the two clear actions, the session note of the learning plan,
the wording of 'Why 6 skills?', the search hint on a phone, and 'What if I learn this skill?'. Values were read off
the app's own functions (carevolve/services/) and match tests/test_final_improvements.py; the careers, fits and skill
lists did not change. If the app or its models change, run the automated tests again and update the values here.

Writes two copies of the same checklist:
    docs/manual_test_checklist.docx               to print, or to fill in on screen (one box per case)
    reports/tables/09_manual_test_checklist.csv   to fill in as a table (opens in Excel or Numbers)
Run from the project folder:   .venv/bin/python tests/manual_checklist.py
"""
import csv
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
DOCX = ROOT / "docs" / "manual_test_checklist.docx"
CSV = ROOT / "reports" / "tables" / "09_manual_test_checklist.csv"
URL = "http://localhost:8501"
FIX = "tests/fixtures/resumes/"     # the fictional sample resumes (tests/resume_fixtures.py)
NBSP = "\u00a0" * 90     # keeps an empty box at its full width in every viewer

SOFT4 = "Communication, Teamwork, English, Time management"
SOFT6 = "Communication, Teamwork, English, Time management, Critical thinking, Initiative"
CS = "Java, SQL, English, Object-oriented modelling, Web programming, MySQL, Teamwork"

# (section, ID, automated case(s) it repeats, screen, simulated profile or input, steps, expected result)
CASES = [
    ("A. Entering skills (My skills)", "MT-01", "FT-01", "Home, My skills", "No skills",
     f"Open {URL} in a new tab. Look at the homepage without scrolling, then press 'Get started'.",
     "The welcome fills the window from edge to edge, behind a dark, see-through top bar with the light Carevolve logo "
     "and the 6 pages (Home underlined in lime); there is no sidebar. On the left, on deep green: 'Find your' and, on "
     "its own line in lime italics, 'next step.'; 'Discover careers that match your skills and learn what to develop "
     "next.'; the buttons 'Get started' (lime, with an arrow) and 'Try an example' (outlined, with a person icon); and "
     "the note 'Runs on this computer. Nothing you enter is saved.' with a shield icon. Behind the text and to the "
     "right a silent film plays by itself (it starts with a student in a lecture), its left side fading into the "
     "green; along the bottom are a thin seek bar, a round Pause button and the time (for example '00:05 / 00:25'). "
     "There is no 'Scroll' label. 'Get started' opens My skills ('Step 1 of 3') with "
     "'Select skills' chosen in the switch. 'Your profile' shows 0 and 'No skills yet', the bar says '0 of 6 skills "
     "selected. Choose 6 more to continue.', and 'See my careers' is greyed out."),
    ("A. Entering skills (My skills)", "MT-02", "FT-02", "My skills", "Python, Statistics",
     "In the skill studio, type 'Python' in the search box ('Search skills, e.g. Python, Excel or teamwork') and click "
     "Python. Press Clear, type 'statistics' and click Statistics.",
     "Each skill gets a tick, and the type button 'Technical' shows 2. 'Your profile' shows 2 ('2 technical'), the bar "
     "says '2 of 6 skills selected. Choose 4 more to continue.', and both skills are in the 'Your skills' box. 'See my "
     "careers' is still greyed out."),
    ("A. Entering skills (My skills)", "MT-03", "T1-3", "My skills",
     "Everyday names from the proposal's profiles: Python, SQL, Java, networking, HTML, Linux, Excel",
     "Type each name into the skill studio's search box and read the line under the filters and the first skill shown; "
     "press Clear before the next name. Point at the Python button for a moment. Then type each name into the 'Your "
     "skills' box and read the list that opens. Take a screenshot for HTML.",
     "Skill studio (first skill, and the line): Python: Python, '1 skill matches “Python”'; SQL: SQL, '6 skills "
     "match'; Java: Java, 3 match; networking: Networking hardware, 10 match; HTML: Markup languages (e.g. HTML), 1; "
     "Linux: Operating systems (e.g. Linux, Windows, macOS), 1; Excel: Spreadsheets (e.g. Excel), 1. Pointing at "
     "Python shows 'In the job data: Python (computer programming)'. 'Your skills' box: Python offers Python; SQL offers "
     "SQL (among 6 skills); Java offers Java (among 3); networking offers Networking hardware (among 2); HTML offers "
     "Markup languages (e.g. HTML); Linux offers Operating systems (e.g. Linux, Windows, macOS); Excel offers "
     "Spreadsheets (e.g. Excel)."),
    ("A. Entering skills (My skills)", "MT-04", "FT-03", "My skills", "SQL Server",
     "Choose SQL Server (in the studio or the 'Your skills' box).",
     "A blue note under the 'Your skills' box says 'We also count SQL, because you know SQL Server.'"),
    ("A. Entering skills (My skills)", "MT-05", "FT-04", "My skills", "English, then Machine learning and Statistics",
     "In the skill studio, search 'English' and click English, then press Clear. Press the type 'Technical' and choose "
     "'Data & AI' under Area. Click Machine learning and Statistics.",
     "The line under the filters says '27 skills in Technical · Data & AI · most asked-for first', with Statistics "
     "first and Machine learning second. Both get a tick. 'Your profile' shows 3 ('2 technical', '1 language'), and "
     "all 3 skills are in the 'Your skills' box."),
    ("A. Entering skills (My skills)", "MT-06", "FT-05, T1-1", "My skills",
     f"Second-year computer science student (fictional): {CS}",
     "Type the 7 skills one at a time into the 'Your skills' box (choose each from its list). After each, write down "
     "the bar's text and whether 'See my careers' is greyed out. Then press it.",
     "Greyed out with 1 to 5 skills (with 5: '5 of 6 skills selected. Choose 1 more to continue.'); available from the "
     "6th ('6 skills selected. Ready to see your careers.'). Pressing it opens My careers with 3 careers: Software "
     "Engineer (Java / C++), Software & Data Specialist, Database Administrator."),
    ("A. Entering skills (My skills)", "MT-07", "T1-2", "My skills, My careers",
     "The same computer science student, entered with the studio's filters only",
     f"Open a new tab at {URL}/my_skills. In the skill studio, without typing, add the 7 skills only by pressing a type, "
     "choosing an area and clicking the skill: Technical, Programming & software engineering (Java, Object-oriented "
     "modelling); Technical, Databases (SQL, MySQL); Technical, Web & front-end (Web programming); Soft skills, "
     "Communication & teamwork (Teamwork); Languages, English (English). Press 'See my careers'.",
     "Every skill is in the first 24 shown (no 'Show 24 more' needed). The 'Your skills' box lists the same 7 skills "
     "as in MT-06. My careers shows the same careers and fits as typing them: Software Engineer (Java / C++) 96%, "
     "Software & Data Specialist 1%, Database Administrator 1%."),
    ("A. Entering skills (My skills)", "MT-08", "FT-06", "My skills",
     "Example student: Data science student",
     "Press 'Try an example' next to the switch, choose 'Data science student' in the list, press 'Use these skills', "
     "then 'See my careers'.",
     "A message at the bottom says 'Loaded the example data science student.' 7 skills are filled in (Python, "
     "Statistics, Machine learning, Data analytics, SQL, Data mining, English) and ticked in the studio; 'Your profile' "
     "shows 7 ('6 technical', '1 language') and '7 skills selected. Ready to see your careers.'; 'See my careers' opens "
     "My careers."),
    ("A. Entering skills (My skills)", "MT-09", "FT-07", "All screens", "Data science student (as in MT-08)",
     "Continue from MT-08: from My careers, click 'My skills' in the top bar.",
     "The same 7 skills are still ticked in the studio and listed in the 'Your skills' box, and 'Your profile' still "
     "shows 7."),
    ("A. Entering skills (My skills)", "MT-10", "FT-08", "All screens", "Data science student (as in MT-08)",
     "Continue from MT-09: press 'Clear all skills' under the 'Your skills' box, press 'Clear all skills' again in "
     "the dialog that opens, then open My careers.",
     "A dialog 'Clear all skills?' says 'This removes all your skills. It also resets your learning plan and any "
     "completed practice tasks.', lists 'Your 7 skills: Python, Statistics, Machine learning, Data analytics, SQL, Data "
     "mining, English' and 'Your learning plan: empty', with the buttons 'Cancel' and 'Clear all skills'. After "
     "confirming, a message says 'All skills cleared.' 'Your profile' shows 0 and 'No skills yet', the 'Your skills' box is empty "
     "and no skill is ticked. My careers shows no careers: 'Add at least 6 skills to see your careers (no skills "
     "yet).', with the button 'Go to My skills'."),
    ("A. Entering skills (My skills)", "MT-11", "FT-09", "My skills", "Links: ?example=network and ?example=nonsense",
     f"Open {URL}/my_skills?example=network. Then open {URL}/my_skills?example=nonsense in a new tab.",
     "The first link fills in the network student's 7 skills ('Your profile' shows 7). The second opens My skills with "
     "no skills and no error box."),
    ("A. Entering skills (My skills)", "MT-12", "FT-10", "My skills", "Malay, Melayu, Bahasa",
     "Type each word into the skill studio's search box and read what it says. Then open 'Why 6 skills? Which "
     "languages?' under the 'Your skills' box.",
     "For each word the line says '0 skills match ...', and the studio explains, for example: '“Malay” is not in the "
     "data: the job ads come from Luxembourg, so the only languages you can choose are English skills.' The "
     "'Languages' note says that other languages such as Malay do not appear in the data."),

    ("B. Too few skills", "MT-13", "TC04, FT-11, FT-18, FT-26", "My careers, My skill gaps, Jobs beyond IT",
     "Student with incomplete skill information (proposal TC04): (1) no skills; (2) SQL only; (3) Python, SQL, "
     "Spreadsheets (e.g. Excel), Statistics, Data analytics",
     "For each of the three inputs, open My careers, My skill gaps and Jobs beyond IT. On one of them, press 'Go to My "
     "skills'.",
     "No results on any of the three screens. Each says how many skills are still needed, for example 'Add at least 6 "
     "skills to see your careers (no skills yet).', then '(5 more needed)', then '(1 more needed)'. 'Go to My skills' "
     "goes back to My skills. No error box."),

    ("C. Careers (My careers)", "MT-14", "FT-12, T2-1", "My careers", "Data science student",
     f"Open {URL}/my_careers?example=data. Read the three cards and open 'What does 78% fit mean?' on the first. In "
     "'Compare one skill across your top 3', read the bars for Statistics. Then read the first tab under 'Explore a "
     "career', and open 'Compare all your skills across the three careers'.",
     "'The IT careers that fit your 7 skills best, learned from 25,547 job ads in Luxembourg.' and 'You are looking at "
     "the example data science student.' Three cards side by side, each giving the career, then its role and fit "
     "together, then the 2027 projection on its own line: 1 (Best fit) Data Scientist / Machine Learning Engineer, "
     "'Software Developer role · 78% fit', '2027 projection · 5.6% of Luxembourg IT ads', 'Rising, 2015–2025', 'Your "
     "skills that raised this fit most' Statistics, SQL, Data mining; 2 Software & Data Specialist ('IT Support and "
     "Expertise role · 12% fit', 12.6%, Rising; Python, Machine learning, Data analytics); 3 IT Consultant / Business "
     "Analyst ('IT Consultant / Business Analyst role · 7% fit', 8.9%, No clear trend; Data analytics, English). The "
     "explanation reads 'A model estimate: out of 100 job ads with skills like yours, about 78 were for the Software "
     "Developer role. ... It does not predict your chance of being hired.' Each card has a 'Skills to learn' button; "
     "below them, 'Role fit is a model estimate that compares the 7 broad IT roles for your skills: it is not your "
     "chance of being hired.' and 'Download career report', then 'What if I learn this skill?' (closed). Compare panel (Statistics): 1 · Data Scientist / Machine Learning Engineer 68% ('in about 249 of its 367 "
     "recent ads · ★ one of your skills that raised this fit most'), 2 · Software & Data Specialist 17% (117 of 703), "
     "3 · IT Consultant / Business Analyst 7% (40 of 538). The first tab ('1 · Data Scientist / Machine Learning "
     "Engineer') shows 'Malaysian job group: Systems analysts', 'Software Developer role · 78% fit', 'Its ads ask for "
     "your: Statistics (in 68% of its ads), Python (68%) and SQL (49%).', a note that this career took shape in the "
     "job ads from about 2019, and the chart 'Share of all IT job ads in Luxembourg' with the line 'Rising: 1.2% of IT "
     "ads in 2015, 5.7% in 2025. 2027 projection: about 5.6% (likely between 4.2% and 6.9%), no clear change from "
     "2025.' The other two tabs also have a chart. The table lists the 7 skills (first row Statistics: 68% ★, 17%, 7%), "
     "with each career's role fit in its column heading."),
    ("C. Careers (My careers)", "MT-15", "FT-16", "My careers", "Data science student",
     "Continue from MT-14: open 'More details' in the first tab.",
     "MASCO 2020 code 2511 (Systems analysts), from its closest official occupation; closest ESCO occupation: data "
     "analyst (clear match); the Software Developer role as a whole: MASCO 2020 code 2512 (Software developers); the "
     "yearly shares as text (2015 1.2% ... 2025 5.7%); and 'The Malaysian job group is a name to look up only: the "
     "demand on this page comes from job ads in Luxembourg.'"),
    ("C. Careers (My careers)", "MT-16", "FT-13", "My careers", "Network (netcentric) student",
     f"Open {URL}/my_careers?example=network.",
     "The cards: 1 Systems Administrator (general), 'Systems Administrator role · 53% fit'; 2 Telecom Network "
     "Engineer, 'Telecom Network Engineer role · 31% fit'; 3 Infrastructure & Network Support Specialist, 'IT Support "
     "and Expertise role · 10% fit'. No 'Close call' note appears (removed on 15 Dec 2026: it was a display rule that "
     "was never tested; the ranking is unchanged). The tab '2 · Telecom Network Engineer' says 'Few job ads are for "
     "this role, so this suggestion is less reliable.'"),
    ("C. Careers (My careers)", "MT-17", "FT-14", "My careers", "Second-year computer science student",
     f"Open {URL}/my_careers?example=cs.",
     "Fits of 96%, 1% and 1%. In their tabs, the 2nd and 3rd careers say 'A weak fit for now, shown to compare: your "
     "skills point mainly to Software Engineer (Java / C++).'"),
    ("C. Careers (My careers)", "MT-18", "FT-15, T2-2", "My careers", f"Only soft skills: {SOFT6}",
     "Open a new tab at the app, choose the 6 skills, and open My careers.",
     "The 3 cards are whole roles: Software Developer (43%), IT Support and Expertise (30%), Systems Administrator "
     "(14%), each with 'No 2027 projection for a whole role'. A note says 'No role stands out yet. Add more technical "
     "skills to sharpen the suggestions.' Each tab says 'Demand is shown for specific careers. Add more technical "
     "skills to see one.'"),
    ("C. Careers (My careers)", "MT-19", "FT-17, FT-22, T3-1", "My careers, My skill gaps", "Network student",
     f"Open {URL}/my_careers?example=network and press 'Skills to learn' on the 2nd card. Press 'Show 7 more', and open "
     "the 'Soft skills & languages' tab.",
     "My skill gaps opens with 'Target career' set to Telecom Network Engineer ('Your #2 career · Telecom Network "
     "Engineer role · 31% fit', with 'What does 31% fit mean?') and a note that few job ads are for this role (under "
     "200 in 2024 to mid-2026), so the lists are rough. The first three technical skills are Project management, "
     "Telecommunications engineering and Python. After 'Show 7 more', two pairs share a number and each says 'Tied: "
     "same score' (6. Microsoft Office and 6. Logistics; 9. Customer service and 9. Sales activities). Each skill has "
     "a label in words; those marked 'In demand and growing' include Python, Machine learning and Working with "
     "professionals."),

    ("D. Skills to learn (My skill gaps)", "MT-20", "FT-19, FT-25", "My skill gaps", "Data science student",
     f"Open {URL}/my_skill_gaps?example=data. Read the numbers and the first tab, press 'Show 7 more', and open the "
     "'Soft skills & languages' tab. Open 'Why this skill and how to learn it' under the first skill, and under the "
     "2nd and the 4th.",
     "'Target career' shows Data Scientist / Machine Learning Engineer, and the line under it 'Your #1 career · "
     "Software Developer role · 78% fit' with 'What does 78% fit mean?'. The numbers read 7 your skills, 15 skills to "
     "learn, 7 of them growing in demand, 0 saved to your plan; 'From 367 recent job ads in Luxembourg for this career "
     "(2024 to July 2026). Start with the first three: they matter most.' Tabs 'Technical & business skills (10)' (3 "
     "shown, then 'Show 7 more') and 'Soft skills & languages (5)' (3 shown, then 'Show 2 more'). Each skill has a "
     "label in words, a bar ('In N% of its ads') and the buttons 'Save to my plan' and 'I have this skill'. The first "
     "is Data models (In demand and steady, in 39% of its ads, 'Goes with your Statistics and Data mining.'). Its 'Why "
     "this skill and how to learn it' starts with 'How to learn it · picked by hand, not from the model' and 'Try "
     "this: Draw an entity-relationship diagram for a small shop ...', then 'Why this skill · from the job ads and the "
     "model', which shows: asked for in 143 of 367 recent Data Scientist / Machine Learning Engineer ads (39%); 14.2% of "
     "all IT job ads, 2024 to mid-2026; priority score 0.39; appears with your Statistics (616 ads together) and Data "
     "mining (168 ads together); a small chart, and the line 'All IT ads: 6.9% (2015) → 14.2% (2025) → about 15.3% in "
     "2027 (likely 13.4-17.2%).'. Each skill's activity appears once, at the top. The 2nd, Information security policies, also gives 'Name in "
     "the job data (ESCO): Apply information security policies'. The 4th, R, gives a free resource under its activity, "
     "'R for Data Science, 2nd edition (free book)', that opens in a new tab. The other lines give a 2027 projection with a likely "
     "range, or say that the skill is too rare to forecast."),
    ("D. Skills to learn (My skill gaps)", "MT-21", "FT-20", "My skill gaps",
     "SQL Server, C#, ASP.NET, JavaScript, English, Teamwork",
     "Open a new tab at the app, choose the 6 skills, open My skill gaps, and read both tabs (with 'Show 7 more' and "
     "'Show 2 more') for each of the 3 careers at the top of 'Target career'.",
     "SQL (implied by SQL Server) and the 6 chosen skills never appear in any list."),
    ("D. Skills to learn (My skill gaps)", "MT-22", "FT-21, T4-1", "My skill gaps", "Second-year computer science student",
     f"Open {URL}/my_skill_gaps?example=cs. In 'Target career', pick Data Scientist / Machine Learning Engineer, then "
     "Web Developer, then IT Security, Risk & Audit Specialist.",
     "Each says 'Not in your top 3 careers · part of the ... role. The lists show what it would take.' and shows both "
     "tabs. First skill to learn: Python; JavaScript; Cybersecurity."),
    ("D. Skills to learn (My skill gaps)", "MT-23", "FT-23", "My skill gaps", f"Only soft skills: {SOFT6}",
     "Open a new tab at the app, choose the 6 skills, and open My skill gaps.",
     "'Target career' shows Software Developer ('Your #1 career · Software Developer role · 43% fit'), and a note says "
     "'Shown for the whole Software Developer role, because your skills do not point to one of its careers yet.'"),
    ("D. Skills to learn (My skill gaps)", "MT-24", "FT-24", "My skill gaps", "Web and mobile student",
     f"Open {URL}/my_skill_gaps?example=web.",
     "The target career is Web Developer. Its first skill, Markup languages, is labelled 'Still asked for, but losing "
     "ground'."),

    ("E. Jobs beyond IT", "MT-25", "FT-27, T5-1", "Jobs beyond IT", "Data science student",
     f"Open {URL}/other_jobs?example=data.",
     "A line at the top says 'The percentages are observed mentions, not a prediction or a suggestion: the share of "
     "each job's ads in Luxembourg, 2023 to July 2026, that mention your skill.' 3 cards: Socio-economic studies and "
     "forecasting (Malaysian job group Economists); Scientific researcher (natural and physical sciences) (Biologists, "
     "botanists, zoologists and related professionals); Actuary (insurance) (Mathematicians, actuaries and "
     "statisticians). Each card shows at most 3 of the student's skills with the share of its ads (the first: "
     "Statistics 61%, SQL 36%, Python 25%, then '+2 more in View details'), and '% of its 261 job ads in Luxembourg "
     "that mention the skill, 2023 to July 2026'."),
    ("E. Jobs beyond IT", "MT-26", "FT-28, T5-1", "Jobs beyond IT", "Second-year computer science student",
     f"Open {URL}/other_jobs?example=cs.",
     "No occupations. A note says 'None of the 89 other occupations asks for enough of your technical and business "
     "skills, so your skills are mostly wanted in IT jobs.' Under 'What you can do next', buttons offer the skills "
     "that most occupations outside IT ask for, with counts (Microsoft Office · 85 jobs, Customer service · 67 jobs, "
     "Sales activities · 64 jobs, Spreadsheets · 64 jobs, Project management · 52 jobs), with the links 'Add more "
     "skills' and 'See skills to learn'."),
    ("E. Jobs beyond IT", "MT-27", "T5-1", "Jobs beyond IT", "The other 4 example students",
     "Open /other_jobs?example=network, then is, web and security.",
     "network: 3 occupations; is: 3; web: 1 (Multimedia content production); security: none, with the note that says "
     "why. Never an empty page."),

    ("F. About, and the whole app", "MT-28", "FT-29, T6-1", "About, My careers, My skill gaps",
     "No skills; then the data science student",
     f"Open {URL}/about in a new tab. Then open {URL}/my_careers?example=data and the My skill gaps screen, and open "
     "'How to read this page' on each.",
     "About starts with the path Your skills → Career suggestions → Learning priorities and has 8 sections, with links "
     "to them: What is Carevolve?, How it works, Data sources (ADEM, Luxembourg; a box 'Luxembourg is not Malaysia.' "
     "with the DOSM figures), Model performance, Limitations, Privacy, Project information and References. Model "
     "performance says 'In historical tests, 74% of actual values fell within the model's 80% prediction intervals. "
     "The 2027 projections have not been observed yet.' and that the app has not been tested with real students. Both "
     "results screens remind the student that the ads are from Luxembourg."),
    ("F. About, and the whole app", "MT-29", "FT-31, test_redesign: Navigation; test_nav_reveal: TopBar", "All screens",
     "Data science student",
     f"Open {URL}/?example=data and click through the 6 pages in the top bar, then Home again, watching the top bar as "
     "each page opens. On My careers, My skill gaps and Jobs beyond IT, open 'Your profile' at the right of the header. "
     "Then use the browser's Back and Forward buttons. Last, on My skills, click an empty part of the page and press "
     "Shift + Tab until a page name in the top bar is selected.",
     "No page has a sidebar or an empty strip on the left. The top bar looks the same on every page and does not move "
     "or change size when the page changes: the full light Carevolve logo on the left, the 6 page names as white words "
     "without icons, and the current page underlined in lime (no rounded highlight behind it); on Home it is "
     "see-through over the film, on the other pages solid deep green. A page name selected with the keyboard has a lime "
     "outline. Every "
     "page but Home ends with the note 'Data: 25,547 IT job ads from Luxembourg (ADEM), 2015 to July 2026. A student "
     "prototype, not professional career advice.' 'Your profile' shows 'Your skills (7)' with the 7 skills, 'Edit my "
     "skills', 'Clear all skills' and 'Learning plan (0)'; 'Edit my skills' opens My skills. Back on Home, the welcome "
     "looks the same as on the first visit. Back and Forward move between the pages, and the 7 skills stay."),
    ("F. About, and the whole app", "MT-30", "FT-30", "All screens", "No skills, and each of the 6 example students",
     "For no skills and for each example (cs, data, network, is, web, security), open Home and the 5 screens (42 pages "
     "in all; the automated case opens the 5 screens, 35 pages).",
     "Every page opens with its title, and no red error box or yellow warning box appears."),
    ("F. About, and the whole app", "MT-31", "FT-32", "Settings", "Data science student",
     "Look at the terminal where the app was started. Then turn off Wi-Fi, open a new tab at "
     f"{URL}/my_careers?example=data, and use the 6 pages (also download a career report). Turn Wi-Fi back on.",
     "The terminal shows one address, 'URL: http://localhost:8501' (no Network URL, so other computers cannot open "
     "it). With Wi-Fi off, every page, picture, chart and the report download work. The app never asks for a name, "
     "e-mail, student ID or login."),

    ("G. The proposal's simulated profiles (Table 3.14)", "MT-32", "TC01", "All results screens",
     f"Computer Science student with Python and SQL; interest Data Scientist. Then add {SOFT4}",
     "Open a new tab at the app and choose Python and SQL; open My careers. Back on My skills, add the 4 soft skills, "
     "open My careers, then My skill gaps for Data Scientist / Machine Learning Engineer, and press 'Show 7 more'.",
     "With 2 skills: no careers, '(4 more needed)'. With 6: first career Data Scientist / Machine Learning Engineer "
     "(Software Developer role · 62% fit). First 5 skills to learn: Statistics, Machine learning, Data models (the "
     "first three, shown at once), Information security policies, Algorithms."),
    ("G. The proposal's simulated profiles (Table 3.14)", "MT-33", "TC02", "All results screens",
     f"IT student with networking and Linux; interest Cybersecurity Analyst. Then add {SOFT4}",
     "Choose Networking hardware and Operating systems (e.g. Linux, Windows, macOS); open My careers. Add the 4 soft "
     "skills, open My careers, then My skill gaps, pick IT Security, Risk & Audit Specialist in 'Target career' and "
     "press 'Show 7 more'.",
     "With 2 skills: '(4 more needed)'. With 6: first career Systems Administrator (general) (Systems Administrator "
     "role · 62% fit). For IT Security, Risk & Audit Specialist ('Not in your top 3 careers'), the first 5 skills to "
     "learn: Cybersecurity, Risk management, Data protection, Security threats, Microsoft Office."),
    ("G. The proposal's simulated profiles (Table 3.14)", "MT-34", "TC03", "All results screens",
     f"Computer Science student with Java and HTML; interest Software Developer. Then add {SOFT4}",
     "Choose Java and Markup languages (e.g. HTML); open My careers. Add the 4 soft skills, open My careers, then My "
     "skill gaps, and press 'Show 7 more'.",
     "With 2 skills: '(4 more needed)'. With 6: first career Web Developer (Software Developer role · 82% fit). First 5 "
     "skills to learn: JavaScript, CSS, Angular, SQL, IT project management methods."),
    ("G. The proposal's simulated profiles (Table 3.14)", "MT-35", "TC05", "All results screens",
     "Computer Science student with Python, SQL and Excel; interest Data Analyst. Then add Communication, Teamwork, "
     "English",
     "Choose Python, SQL and Spreadsheets (e.g. Excel); open My careers. Add the 3 soft skills, open My careers, then "
     "My skill gaps, and press 'Show 7 more'.",
     "With 3 skills: '(3 more needed)'. With 6: first career Business Data Analyst (Software Developer role · 74% "
     "fit). First 5 skills to learn: Microsoft Office, Statistics, Information security policies, Business "
     "intelligence, Data models."),

    # Section H checks the features added in the Phase 10 redesign. Their automated checks are in tests/test_redesign.py.
    ("H. New features of the redesign (Phase 10)", "MT-36", "test_redesign: HomePage; test_home_film; test_nav_reveal: Reveal",
     "Home, My careers",
     "No skills",
     f"Open {URL} in a new tab. Watch the film for about 25 seconds (one full loop). Press 'Pause'. Click about halfway "
     "along the seek bar, then drag its round handle a little to the right. Press Tab until the seek bar shows a focus "
     "ring, then press the Right arrow, Page Up and Home (on a Mac laptop: Fn + Up arrow and Fn + Left arrow). Press 'Play'. Press 'Pause' again, open My skills from the top "
     "bar and come back to Home; press 'Play'. Scroll slowly down the homepage to the end, back up to the top and down "
     "again; while 'Built on real job ads' is in view, scroll a little up and down. Then press 'Try an example'.",
     "The film shows the student in a lecture, then at a laptop in a library. For the laptop close-up (about 00:05 to "
     "00:09) the film moves to the right of the headline, so the screen is not under the text: it shows 'Best fit', "
     "'Business Data Analyst' and 'Skills to learn', then My skill gaps with 'Statistics' and 'Save to my plan', which "
     "changes to 'Saved to my plan'. Then the student studies with two friends, graduates in a cap and gown, and "
     "presents a rising chart in an office with the Kuala Lumpur skyline behind; then it goes back to the lecture with "
     "no black frame or flash. The time counts up to 00:24 and starts again at 00:00, the lime part of the seek bar "
     "grows with it, and the faint light waves under the buttons drift slowly. The headline, buttons and note do not "
     "move. 'Pause' stops the film (and the waves), and the button then shows a Play triangle. A click or drag on the "
     "seek bar moves the film to that point and it stays paused; with the keyboard the Right arrow moves it 1 second, "
     "Page Up 5 seconds and Home back to 00:00, and the time follows each move. 'Play' starts it again from there. "
     "After My skills, Home shows the film still paused; 'Play' starts it again. Once the page has scrolled, the top "
     "bar turns darker (less see-through), and back at the top it is see-through again; if the welcome is scrolled "
     "completely out of view (in a short window), the film pauses, and it plays again when scrolled back. Below the "
     "welcome, "
     "the sections rise into view: 'How it works' with four tiles (Add your skills, See careers that fit, Know what to "
     "learn, Look beyond IT), each with a link, and 'Built on real job ads' with 25,547 IT job ads (2015 to July "
     "2026), 436 skills to choose from, 17 IT careers in 7 roles and 89 jobs beyond IT. After scrolling back to the top, "
     "they rise into view again on the way down; small scrolls while a section is in view do not make it fade or "
     "flicker, and the film keeps playing. 'Try an example' opens My "
     "careers for the example data science student, with the message 'Showing the example data science student.' at "
     "the bottom of the window and 'You are looking at the example data science student.' at the top. 'Your profile' "
     "says 'Your skills (7)', and the first career is Data Scientist / Machine Learning Engineer (Software Developer "
     "role · 78% fit)."),
    ("H. New features of the redesign (Phase 10)", "MT-37", "test_redesign: Careers", "My careers", "Data science student",
     f"Open {URL}/my_careers?example=data. In the first tab under 'Explore a career', move the mouse along the demand "
     "chart to 2015. Then click the 'Explore a year' slider under the chart and press the left and right arrow keys; "
     "end on the last point.",
     "The chart's legend reads 'Observed share of IT job ads' and '2027 projection with 80% range'. Above the slider, "
     "the chart first reads Observed · 2025 · '5.7% of IT job ads in Luxembourg'. At 2015 it reads Observed · 2015 · "
     "'1.2% of IT job ads in Luxembourg'. The arrow keys move one year at a time, and the chart's marker moves with "
     "them. The last point reads Projected · 2027 · 'about 5.6% of IT job ads · likely range 4.2% to 6.9% (80% range, "
     "Theta)', drawn as a violet open dot."),
    ("H. New features of the redesign (Phase 10)", "MT-38", "test_redesign: LearningPlan", "My skill gaps, all screens",
     "Data science student",
     f"Open {URL}/my_skill_gaps?example=data. Press 'Save to my plan' on Data models, and open 'Your profile'. Open "
     "Jobs beyond IT and its 'Your profile', then come back. Press 'Remove' in 'My learning plan'. Save Data models "
     "again, this time with the keyboard (Tab to the button, then Enter). Finally press 'I have this skill' on Data "
     "models.",
     "After saving: the button reads 'Saved to my plan' (green); a message at the bottom says 'Saved Data models to "
     "your learning plan.'; the numbers read '1 saved to your plan'; 'My learning plan' lists Data models under Data "
     "Scientist / Machine Learning Engineer with the count 1, its 'Practice task' and a 'Practice task done' box; 'Your "
     "profile' shows 'Learning plan (1)' and Data models, also on Jobs beyond IT and after coming back. 'Remove' empties "
     "the plan ('Removed Data models from your learning plan.'). With the keyboard, the button changes and keeps the "
     "focus outline. 'I have this skill' says 'Added Data models to your skills. Your results are updated.'; 'Your "
     "profile' shows 'Your skills (8)' and 'Learning plan (0)'; Data models leaves the list, which now starts with "
     "Information security policies, and the line under 'Target career' reads 'Your #1 career · Software Developer role "
     "· 80% fit'."),
    ("H. New features of the redesign (Phase 10)", "MT-39", "test_redesign: JobsBeyondIT", "Jobs beyond IT",
     "Data science student",
     f"Open {URL}/other_jobs?example=data. Open 'View details' in the first card. Under 'Compare one of your skills', "
     "read the bars for Statistics, then choose Python in 'Your skill'.",
     "The details show each of the student's skills as a bar with 'mentioned in about N of its 261 ads' (Statistics "
     "61%, in about 158), the MASCO 2020 code 2631 (Economists, 'mostly this group'), the job's name in the ADEM data "
     "with its ROME code (M1403), its closeness to the student's skills (0.55), and 'The Malaysian job group is a name "
     "to look up only: the percentages come from job ads in Luxembourg.' Statistics: Socio-economic studies and "
     "forecasting 61% (158 of its 261 recent ads), Scientific researcher 49% (305 of 621), Actuary 42% (54 of 129), "
     "and 'Outside IT, 40 of the 89 occupations mention Statistics in 5% or more of their ads.' Python: 25% (66 of "
     "261), 27% (169 of 621), 43% (55 of 129), and 6 of the 89 occupations."),
    ("H. New features of the redesign (Phase 10)", "MT-40", "test_redesign: JobsBeyondIT", "Jobs beyond IT",
     "Second-year computer science student",
     f"Open {URL}/other_jobs?example=cs. Read 'What you can do next', then press the button 'Microsoft Office · 85 "
     "jobs'.",
     "Before: no occupations, the note that says why, and 5 buttons to add a skill (as in MT-26), plus the links 'Add "
     "more skills' and 'See skills to learn'. After pressing: a message says 'Added Microsoft Office to your skills. "
     "Your results are updated.'; 'Your profile' shows 'Your skills (8)', and 3 occupations appear: Socio-economic "
     "studies and forecasting; Industrial operations and logistics engineering; Financial analysis and engineering."),
    ("H. New features of the redesign (Phase 10)", "MT-41", "test_redesign: AboutStory", "About", "No skills",
     f"Open {URL}/about with the window at full width. Read the path at the top, then click 'Privacy' in the list of "
     "sections beside them. Scroll down and up, then click 'Model performance'.",
     "At the top: Your skills ('Choose from 436 skills, or upload your resume') → Career suggestions ('Your top 3 of 17 "
     "IT careers, with their demand') → Learning priorities ('The skills to learn next, saved to your plan'). The list "
     "of the 8 sections stays in view beside them while scrolling. 'Privacy' moves the page to the Privacy section; "
     "'Model performance' moves it to its 4 figures: 92% (broad IT role (1 of 7): the right one in the top 3, held-out "
     "job ads), 74% "
     "(historical forecast tests: actual values inside the 80% prediction intervals), 31% (skill gaps: missing skills "
     "in the top 10) and 33-48% (jobs beyond IT: right job in the top 3)."),
    ("H. New features of the redesign (Phase 10)", "MT-42", "test_redesign: SkillStudio, StablePages", "My skills",
     "SQL, Python (keyboard only)",
     f"Open {URL}/my_skills in a new tab. Without the mouse: press Tab until the studio's search box is focused, type "
     "'sql', press Tab until the first skill in the list is focused (past Clear, the type buttons and Area), move with "
     "the arrow keys and press Enter on SQL. Then go back to the search box (Shift+Tab), replace its text with 'python' "
     "and add Python the same way.",
     "Each skill is added with the keyboard and gets a tick. After each add, the search text, the list and the place on "
     "the page stay as they were (the studio does not reload or jump to the top). 'Your profile' shows 2, and the "
     "'Your skills' box shows both skills."),
    ("H. New features of the redesign (Phase 10)", "MT-43",
     "test_redesign: PageFiles (layout, reduced motion); test_home_film; test_nav_reveal",
     "All screens (optional)", "Data science student",
     "Optional. In Chrome, open the developer tools and turn on the device toolbar (a phone such as Pixel 7). Open "
     f"{URL}/my_careers?example=data, open the page menu (») and go to My skill gaps, and save one skill. Then close "
     "the device toolbar and make the window narrow and wide (for example 1366 pixels and the full width of a large "
     "screen). Last, turn on Reduce motion (System Settings > Accessibility > Display), open the homepage and click the "
     "middle of the film's seek bar. Turn it off afterwards.",
     "On the phone size: the cards and columns stack in one column, nothing is cut off, the page menu opens as a panel "
     "over the page (deep green, the light logo, the 6 page names as words without icons, the current one underlined "
     "in lime) and closes after a page is chosen, and messages appear at the bottom without covering it. At every "
     "window width, nothing needs scrolling sideways: My skills, My careers, My skill gaps and Jobs beyond IT use most "
     "of the width (about 92%, at most 1760 pixels) and About a little less (about 84%); on Home the welcome fills the "
     "window with its buttons in view (on the phone size: the text and buttons first, then the whole film across the "
     "screen, then the seek bar, a round Pause/Play button and the time; the page menu button (») is light on the "
     "dark top bar). With Reduce motion on, the homepage shows the film's first frame with a 'Play' button, and "
     "nothing moves (neither the film nor the light waves) until 'Play' is pressed; a click on the seek bar shows that "
     "moment of the film without playing it; the text stays still while scrolling, the sections below the welcome are "
     "shown at once without rising, and every page still shows all its content."),

    # Section I checks the optional resume import on My skills (added 12 Dec 2026), with the fictional sample resumes in
    # tests/fixtures/resumes/. Its automated checks are in tests/test_resume.py; the upload box itself is checked only
    # here (AppTest cannot use it).
    ("I. Resume import (Phase 10 addition)", "MT-44", "test_resume: ImportCard (review before anything is added)",
     "My skills", f"Fictional data science student's resume: {FIX}data_student.pdf (a text PDF)",
     f"Open {URL}/my_skills in a new tab and choose 'Upload resume' in the switch. In Finder, drag data_student.pdf "
     f"from the folder {FIX} onto the upload box ('Drag and drop file here'). Read the review, and point at a few "
     "skills to see where they were found.",
     "The pane says 'Upload your resume' ('We find your skills, and you check them before anything is added.'); the "
     "box says 'Limit 10MB per file • PDF, DOCX, DOC', and the line under it 'Read on this computer only: not saved or "
     "sent anywhere.' After the drop: 'Review the skills we found', 'We found 17 skills in data_student.pdf. Untick any "
     "that are wrong.' 'Clear matches 14', ticked: Statistics, Machine learning, Databases, Data mining, Python, R, "
     "SQL, Business intelligence (Power BI), Spreadsheets (Excel), Version control (Git), Teamwork, Communication, Time "
     "management, English (a tool appears in brackets because the resume names it). Pointing at a skill shows where it "
     "was found, with the resume's words and the matching ones in bold, and the job data's name when it differs "
     "(Spreadsheets (Excel): 'Found in Skills, Experience: “Power BI, Excel, Git”' with Excel in bold, then 'In the job "
     "data: Use spreadsheets software.'). Not ticked: 'You want to learn these 2' (Virtualisation (Docker) and Cloud "
     "technologies, from 'Interested in learning Docker and cloud computing.') and 'Listed as interests 1' (Deep "
     "learning). A line says 'Also in your resume, but not in the data: Malay (the job ads come from Luxembourg).' The "
     "green button reads 'Add 14 new skills'. Nothing is added yet: 'Your profile' still shows 0."),
    ("I. Resume import (Phase 10 addition)", "MT-45", "test_resume: ImportCard (untick and add a missed skill; confirm "
     "merges with the skills chosen by hand); test_improvements: ResumeFlow", "My skills",
     "data_student.pdf (as in MT-44)",
     "Continue from MT-44. Untick R. In 'Add a skill we missed', type 'data models' and choose Data models. Press the "
     "green button. Then press 'See my careers'.",
     "After unticking R the button reads 'Add 13 new skills'; after choosing Data models, 'Add 14 new skills'. "
     "Pressing it closes the review and the upload box folds away. One message only, in the pane (no message pops up "
     "at the bottom): 'Added 14 skills from your resume. You now have 14 skills, enough to see your careers.', and "
     "'Change resume'; exactly one 'See my careers' button is on the screen (on a computer, the one in the profile "
     "panel beside the message). 'Your profile' shows 14 ('10 technical', '3 soft skills', '1 "
     "language') and '14 skills selected. Ready to see your careers.'; the 'Your skills' box lists the 14, with Data "
     "models and without R. 'See my careers' opens My careers."),
    ("I. Resume import (Phase 10 addition)", "MT-46", "test_resume: SameResultsEitherWay", "My careers, My skill gaps, "
     "Jobs beyond IT", "The 14 skills of MT-45, imported and then chosen by hand",
     "Continue from MT-45: write down My careers, the two lists on My skill gaps (with 'Show 7 more' and 'Show 2 more') "
     f"and the occupations on Jobs beyond IT. Then open a new tab at {URL}/my_skills and choose the same 14 skills by "
     "hand in the 'Your skills' box, in this order: Python, SQL, Statistics, Machine learning, Data mining, Data "
     "models, Databases, Business intelligence (e.g. Power BI, Tableau), Spreadsheets (e.g. Excel), Version control "
     "(e.g. Git), Communication, Teamwork, Time management, English. Open the same three screens.",
     "Both tabs show the same careers, fits, lists and occupations (only the tool names in brackets in your own skill "
     "list differ, because the second tab had no resume). My careers: 1. Business Data Analyst (Software Developer "
     "role · 96% fit), 2. Software & Data Specialist (IT Support and Expertise role · 3% fit), 3. IT Consultant / "
     "Business Analyst (under 1% fit). My skill gaps for Business Data Analyst: technical & business skills start with "
     "Microsoft Office, Information security policies, Quantitative data management, R, Business analysis (R, unticked "
     "in MT-45, is now a skill to learn); soft skills & languages: Working with professionals, Creative thinking, "
     "Innovative thinking, Respect confidentiality obligations, Show professional responsibility. Jobs beyond IT: "
     "Socio-economic studies and forecasting; Actuary (insurance); Financial analysis and engineering."),
    ("I. Resume import (Phase 10 addition)", "MT-47", "test_resume: ImportCard (confirm merges with the skills chosen "
     "by hand); Matching (Word table, duplicates)", "My skills",
     f"English and Project management chosen by hand, then {FIX}network_student_table.docx (a Word file with the "
     "skills in a table)",
     f"Open {URL}/my_skills in a new tab. Choose English and Project management in the 'Your skills' box. Then choose "
     "'Upload resume', press 'Browse files' and choose network_student_table.docx. Read the review and press the green "
     "button.",
     "'We found 18 skills in network_student_table.docx.' 'Clear matches 15', ticked: Networking hardware, Cisco "
     "(from 'CCNA'), Network protocols (from 'TCP/IP'), Operating systems (Linux, Windows Server), Cybersecurity, "
     "Penetration testing, Microsoft Office, Spreadsheets (Excel), Presentation software (PowerPoint), Troubleshoot, "
     "Install software, Willingness to learn, Problem solving, Teamwork, Professional networking (from 'networking "
     "event'). A note says 'Linux and Windows Server both count as Operating systems: the job ads name the skill, not "
     "the tool.' Teamwork appears once, although the table writes 'teamwork' and 'team work'. Not ticked: 'You want to "
     "learn these 1' (Python, from 'Keen to learn Python for network automation.') and 'Could mean something else 1' "
     "(Swift, from 'Swift response to helpdesk tickets.'). 'Already in your profile 1': English, not added again. The "
     "button reads 'Add 15 new skills'. After pressing it: 'Added 15 skills from your resume. You now have 17 skills, "
     "enough to see your careers.', English and Project management are still the first two in the 'Your skills' box, "
     "and 'Your profile' shows 17."),
    ("I. Resume import (Phase 10 addition)", "MT-48", "test_resume: ImportCard (same file twice; a removed skill is "
     "not added again)", "My skills", "network_student_table.docx again (17 skills, as after MT-47)",
     "Continue from MT-47. Press 'Change resume', upload network_student_table.docx again and press Cancel. Then remove "
     "Cisco (its × in the 'Your skills' box), upload the same file once more, and press Cancel.",
     "Second upload: the note 'You imported this resume before: skills already in your profile, or left out before, "
     "are not ticked.'; Python and Swift not ticked; 'Already in your profile 16'; the button reads 'No skills "
     "selected' and cannot be pressed. Cancel shows 'Import cancelled. Your skills have not changed.' and 'Your "
     "profile' still shows 17. Third upload (16 skills, without Cisco): 'You left these out before 1' (Cisco, not "
     "ticked), Python and Swift not ticked, 'Already in your profile 15'. After Cancel there are still 16 skills, "
     "without Cisco."),
    ("I. Resume import (Phase 10 addition)", "MT-49", "test_resume: ImportCard (moving between screens keeps the "
     "review)", "My skills, About", "data_student.pdf on an empty profile",
     f"Open {URL}/my_skills in a new tab, choose 'Upload resume' and upload data_student.pdf. Untick SQL. Open About in "
     "the top bar, then come back to My skills.",
     "My skills opens on 'Upload resume' with the review still open: SQL is still unticked, and the button reads 'Add "
     "13 new skills'. Nothing was added on the way: 'Your profile' shows 0."),
    ("I. Resume import (Phase 10 addition)", "MT-50", "test_resume: ReadFiles (files that cannot be read); ImportCard "
     "(they keep the profile)", "My skills",
     f"{FIX}: scanned_resume.pdf, password_resume.pdf, damaged_resume.pdf, old_format_resume.doc, plain_text_resume.txt",
     f"Open {URL}/my_skills in a new tab and choose 'Upload resume'. Upload the first four files one at a time, and "
     "read the message each gives. Then drag plain_text_resume.txt onto the upload box.",
     "Each of the four files gives a yellow message that ends 'Your skills have not changed.', the box 'Paste text "
     "instead' opens, and 'Your profile' stays at 0. Scanned: 'This PDF has no text to read: it may be a scanned "
     "picture. ...'. Password: 'This PDF has a password, so it cannot be read. ...'. Damaged: 'This file could not be "
     "read: it may be damaged. ...'. Old Word file: 'This looks like an older Word file (.doc) or one with a password. "
     "...'. The text file is refused by the upload box itself: 'plain_text_resume.txt text/plain files are not "
     "allowed.' No error box appears."),
    ("I. Resume import (Phase 10 addition)", "MT-51", "test_resume: ImportCard (no skills found; below six skills says "
     "how many more)", "My skills", f"{FIX}no_skills_resume.docx; then the pasted line 'Built a dashboard using SQL "
     "and Power BI'",
     f"Open {URL}/my_skills in a new tab, choose 'Upload resume' and upload no_skills_resume.docx. Press Cancel. Open "
     "'Paste text instead', paste the line and press 'Find skills'. Press the green button.",
     "The file: 'We found no skills in no_skills_resume.docx.' and 'We did not find any of the 436 skills Carevolve "
     "knows. ...'; the button reads 'No skills selected' and cannot be pressed. The pasted line: 'We found 2 skills in "
     "the text you pasted.', SQL and Business intelligence (Power BI) ticked (Power BI counts as business "
     "intelligence), button 'Add 2 new skills'. After pressing it, one message: 'Added 2 skills from your resume. You "
     "have 2 skills: choose 4 more to see your careers.' (no 'See my careers' button in the pane). The bar says '2 of 6 "
     "skills selected. Choose 4 more to continue.' and 'See my careers' beside it is greyed out."),
    ("I. Resume import (Phase 10 addition)", "MT-52", "test_resume: Matching (Excel the verb; wanting to learn; not "
     "used; degree titles; company names; ambiguous words)", "My skills",
     "Six pasted lines: I excel at teamwork / Interested in learning Python / I have not used Docker / Bachelor of "
     "Information Technology (Hons) Cyber Security / Intern at Oracle Sdn Bhd (fictional) / Swift response to customer "
     "emails",
     f"Open {URL}/my_skills in a new tab and choose 'Upload resume'. Open 'Paste text instead', paste the six lines "
     "(one per line) and press 'Find skills'. Read the review, then press Cancel.",
     "'We found 6 skills in the text you pasted.' Only Teamwork is ticked ('Clear matches 1'): 'I excel at' does not "
     "give Excel. Not ticked, each under its reason: 'You want to learn these': Python; 'You have not used these': "
     "Virtualisation (Docker) (pointing at it shows 'I have not used Docker' with Docker in bold); 'Only in a degree "
     "title': Cybersecurity; 'Part of a company name': Oracle; 'Could mean something else': Swift. The button reads "
     "'Add 1 new skill'. Cancel leaves 'Your profile' at 0."),
    ("I. Resume import (Phase 10 addition)", "MT-53", "test_resume: Privacy", "About, Settings",
     "After the imports of MT-44 to MT-52",
     f"Open {URL}/about, go to Privacy and open 'If you upload a resume'. Then look at the terminal where the app "
     f"runs, and at the folder {FIX} and the project folder in Finder (sorted by Date Modified).",
     "The paragraph says that the file is read in the app's memory on this computer by the app's own rules (no AI "
     "service), taken out of the upload box as soon as it arrives and read once, and that neither the file nor its "
     "text is saved to disk, kept for other users, written to the app's logs or sent anywhere; that only the skills you "
     "confirm are added; and that for the session the app remembers which skills came from a resume, which you left "
     "out, the names of tools your resume gave (such as Excel, shown as Spreadsheets (Excel)), and a fingerprint of "
     "each file (a SHA-256 code, from which the file cannot be rebuilt). The terminal shows no resume text, names or "
     "e-mail addresses, and no file in the project folder was added or changed by the imports (only your own "
     "screenshots)."),
    ("I. Resume import (Phase 10 addition)", "MT-54", "test_redesign: PageFiles (layout); browser check on a phone size",
     "My skills (optional)", "data_student.pdf on a phone size",
     "Optional. In Chrome, open the developer tools and turn on the device toolbar (a phone such as Pixel 7). Open "
     f"{URL}/my_skills, choose 'Upload resume', press 'Browse files' and choose data_student.pdf. Untick R by tapping "
     "it, and press the green button.",
     "The pane fits the width of the phone, with nothing cut off. The skills found are tick boxes that wrap onto "
     "several lines, in the same order as on a computer (the clear matches run from Statistics to English). Tapping R "
     "unticks it ('Add 13 new skills'), and the green button adds the skills: the pane says 'You now have 13 skills', "
     "with one 'See my careers' button right under the message."),

    # Section J checks the improvements of 15 Dec 2026 (docs/carevolve-progress.md). Their automated checks are in
    # tests/test_improvements.py, tests/test_report.py, tests/test_learning.py and tests/test_skill_names.py.
    ("J. Improvements of 15 Dec 2026", "MT-55", "test_improvements: ResumeFlow, FictionalFiles", "My skills",
     f"The fictional resume: {FIX}fictional_resume.docx, then fictional_resume.pdf, then its four lines pasted",
     f"Open {URL}/my_skills in a new tab, choose 'Upload resume' and upload fictional_resume.docx. Read the review, "
     "press the green button, then 'Change resume'. Repeat in new tabs with fictional_resume.pdf, and with the four "
     "lines of the resume pasted into 'Paste text instead' (open the .docx in Word or Pages to copy them).",
     "Each time: 'We found 9 skills in ...', 'Clear matches 7', ticked: Python, SQL, Spreadsheets (Excel), Business "
     "intelligence (Power BI, Tableau), MySQL, Version control (Git), JavaScript; 'You have not used these 2', not "
     "ticked: Cloud technologies (AWS) and Virtualisation (Kubernetes) (from 'I have no experience with AWS or "
     "Kubernetes.'). The button reads 'Add 7 new skills'. After pressing it: one message, 'Added 7 skills from your "
     "resume. You now have 7 skills, enough to see your careers.', exactly one 'See my careers' on the screen, no "
     "message popping up at the bottom, and the upload box folded away behind 'Change resume'. 'Change resume' shows "
     "the upload box again, and the 7 skills stay."),
    ("J. Improvements of 15 Dec 2026", "MT-56", "test_improvements: CareerResults", "My careers",
     "The fictional resume's 7 skills (as after MT-55)",
     "Continue from MT-55: press 'See my careers'. Read the first card. Press Tab until 'What does 90% fit mean?' is "
     "focused and press Enter. In 'Compare one skill across your top 3', choose Spreadsheets in 'Your skill'.",
     "Card 1: 'Business Data Analyst', then 'Software Developer role · 90% fit' with a bar, then '2027 projection · "
     "1.5% of Luxembourg IT ads' and 'No clear trend, 2015–2025' on their own lines, and 'Your skills that raised this "
     "fit most': Business intelligence, JavaScript, Spreadsheets. Cards 2 and 3: Software & Data Specialist (IT "
     "Support and Expertise role · 4% fit) and IT Consultant / Business Analyst (IT Consultant / Business Analyst role "
     "· 2% fit). No 'Close call' note. The explanation opens with Enter, with a visible focus ring: 'A model estimate: "
     "out of 100 job ads with skills like yours, about 90 were for the Software Developer role. ... It does not predict your chance of "
     "being hired.' Compare (Spreadsheets): 1 · Business Data Analyst 66% (in about 97 of its 147 recent ads · ★ one of "
     "your skills that raised this fit most), 2 · Software & Data Specialist 2% (15 of 703, no ★), 3 · IT Consultant / "
     "Business Analyst 3% (18 of 538, ★ with the same words)."),
    ("J. Improvements of 15 Dec 2026", "MT-57", "test_improvements: Ties, LearningPlan; test_learning",
     "My skill gaps", "The fictional resume's 7 skills",
     "Continue from MT-56: press 'Skills to learn' on the first card. Read the first three skills. Open 'Why this "
     "skill and how to learn it' under Statistics and press its free resource link. Press 'Save to my plan' on Statistics, then tick "
     "'Practice task done' in 'My learning plan'. Write down the fit and the first three skills again.",
     "Target career Business Data Analyst: 'Your #1 career · Software Developer role · 90% fit'. 'From 147 recent job "
     "ads ... Start with the first three: they matter most.' The first three technical skills are Microsoft Office, "
     "Statistics and Information security policies, then 'Show 7 more'. Statistics' 'Why this skill and how to learn "
     "it' starts with 'How to learn it · picked by hand, not from the model', 'Try this: Compare the mean and median of monthly "
     "sales. Explain which one better represents a typical month.' and 'Free resource: OpenIntro Statistics (free "
     "textbook)', which opens https://www.openintro.org/book/os/ in a new tab; the evidence follows under 'Why this "
     "skill · from the job ads and the model'. The plan lists Statistics under Business "
     "Data Analyst with its practice task. Ticking 'Practice task done' changes nothing else: the fit stays 90%, the "
     "list stays the same, and Statistics is still a skill to learn ('I have this skill' is the separate button that "
     "adds it to your skills)."),
    ("J. Improvements of 15 Dec 2026", "MT-58", "test_report: FictionalReport", "My skill gaps, My careers",
     "The fictional resume's 7 skills, Statistics saved and done (as after MT-57)",
     "Continue from MT-57: press 'Download career report' under 'My learning plan', and open the file from your "
     "Downloads folder (Preview). Read both pages. Then go to My careers, press 'Download career report' there and "
     "compare.",
     "An A4 PDF of 2 pages, named carevolve-career-report.pdf, with 'Page 1 of 2' and 'Page 2 of 2' at the foot. Page "
     "1: 'Your Carevolve career report', made today from your skills and 25,547 IT job ads in Luxembourg; 'Career to "
     "explore first' with Business Data Analyst (Software Developer role · 90% fit), 'What the score means', 'What to "
     "learn "
     "first' (Microsoft Office, Statistics, Information security policies), 'Your skills (7)' with the tools in "
     "brackets, the three careers (fit, 2027 projection with its likely range, trend, skills that raised the fit), and "
     "the target career with its Malaysian job group 'to look up'. Page 2: the first three skills to learn in each "
     "list (Statistics marked 'saved in your plan'), 'My learning plan' ('Saved by you') with Statistics, 'Practice task "
     "done', its task and the OpenIntro link, and 'How to read this report' (role fit; the 74% of historical tests; "
     "Luxembourg, not Malaysia; privacy). No heading sits alone at the foot of a page. The report holds no resume "
     "text, file name, name or e-mail address. The report from My careers holds the same results."),
    ("J. Improvements of 15 Dec 2026", "MT-59", "test_improvements: StaleDownloads; test_report: Freshness",
     "My skill gaps", "The fictional resume's 7 skills, Statistics saved",
     "Continue from MT-58: untick 'Practice task done' and, at once (within a second), press 'Download career report'. "
     "Wait until the screen is still, press it again and open both files. Then choose Web Developer in 'Target career' "
     "and download the report once more.",
     "While the screen is updating, the report button looks faded and a press does nothing (no file, or a file that "
     "already shows the change); once the screen is still, the button works again. No downloaded file ever shows "
     "'Practice task done' after it was unticked. The last report says 'Target career: Web Developer' and still lists "
     "Statistics in the plan."),
    ("J. Improvements of 15 Dec 2026", "MT-60", "test_report: PlanText, FictionalReport (Copy my plan)", "My skill gaps",
     "The fictional resume's 7 skills, Statistics saved",
     "Continue from MT-59: press 'Copy my plan' under 'My learning plan', then paste into Notes (Cmd+V). Open 'My plan "
     "as text' and compare.",
     "The button says 'Copied. Paste it into your notes.' (if the browser blocks copying, it says to use 'My plan as "
     "text'). The pasted text starts 'My Carevolve learning plan' with today's date, then 'Business Data Analyst' and "
     "'- Statistics: Compare the mean and median of monthly sales. ... Free resource: OpenIntro Statistics (free "
     "textbook), https://www.openintro.org/book/os/', and ends with the note that practice tasks and links were picked "
     "by hand. 'My plan as text' shows the same text. Nothing is copied before the button is pressed."),
    ("J. Improvements of 15 Dec 2026", "MT-61", "test_report: Sessions",
     "My skill gaps, My careers", "Session A: the fictional resume (Statistics saved); session B: the data science "
     "student",
     f"Keep the tab of MT-60 (session A). Open a private window (Cmd+Shift+N) at {URL}/my_skill_gaps?example=data "
     "(session B). In B, look at 'My learning plan', then save Data models and download a career report. In A, "
     "download a career report again.",
     "B's plan is empty at first (A's Statistics does not appear), and B's report shows only the data science student "
     "(Data Scientist / Machine Learning Engineer, Data models in the plan). A's report shows only the fictional "
     "student (Business Data Analyst, Statistics). Neither shows the other's skills."),
    ("J. Improvements of 15 Dec 2026", "MT-62", "test_improvements: CareerResults (explanations reachable by keyboard)",
     "My skill gaps, My careers, Jobs beyond IT", "Data science student",
     f"Open {URL}/my_skill_gaps?example=data. Without the mouse, press Tab until 'What does 78% fit mean?' is focused "
     "and press Enter. Then open My careers and Jobs beyond IT, and open 'More details' (first tab) and 'View details' "
     "(first card) the same way.",
     "Each opens with Enter and shows a visible focus ring. The fit explanation reads 'A model estimate: out of 100 job "
     "ads with skills like yours, about 78 were for the Software Developer role. ...'. More details and View details each end with "
     "'The Malaysian job group is a name to look up only: ...' (job ads in Luxembourg). Known limit, not a Fail: "
     "Streamlit's own small '?' icons beside 'Target career', 'Your skill', 'Your skills' and the 'Malaysian job group' "
     "lines open only with the mouse or a tap; what they say is also on the screen in a form the keyboard reaches."),
    ("K. Final improvements of 17 Dec 2026", "MT-63", "test_final_improvements: ProtectWork", "My skill gaps, Home",
     "Second-year computer science student, Python saved and its task done",
     f"Open {URL}/my_skill_gaps?example=cs. Press 'Save to my plan' on the first skill (Python) and tick 'Practice "
     "task done' in 'My learning plan'. Click Home in the top bar and press 'Try an example'. Read the dialog and press "
     "'Cancel'. Open My skill gaps again. Repeat with Escape instead of Cancel, then with a click outside the dialog.",
     "A dialog 'Replace your current profile?' opens before anything changes: 'The example data science student will "
     "replace your profile. This removes:' 'Your 7 skills: Java, SQL, English, Object-oriented modelling, "
     "Web programming, MySQL, Teamwork', 'Your learning plan: 1 saved skill (Python)', 'Your progress: 1 practice task marked done', and 'To "
     "keep a copy of your plan, cancel and download your career report first.', with 'Cancel' and 'Use example'. The "
     "keyboard focus is inside the dialog and Tab stays there. After Cancel, Escape or a click outside, the dialog "
     "closes and does not come back; My skill gaps still shows the same target career, Python in the plan and 'Practice "
     "task done' ticked."),
    ("K. Final improvements of 17 Dec 2026", "MT-64", "test_final_improvements: ProtectWork", "Home, My careers",
     "As after MT-63",
     "Continue from MT-63: on Home press 'Try an example' and then 'Use example'. Open 'Your profile'.",
     "My careers opens with 'You are looking at the example data science student.' and a message 'Showing the example "
     "data science student.' (once). 'Your profile' shows 'Your skills (7)' and 'Learning plan (0)'. Wait a few "
     "seconds: the screen stays on My careers and no dialog opens."),
    ("K. Final improvements of 17 Dec 2026", "MT-65", "test_final_improvements: ProtectWork (Clear my plan)", "My skill gaps",
     "Second-year computer science student, Python saved and its task done",
     f"Open {URL}/my_skill_gaps?example=cs, save Python and tick 'Practice task done' as in MT-63. Read the note "
     "under 'My learning plan'. Press 'Clear my plan', then 'Cancel'; press 'Clear my plan' again, then 'Clear my "
     "plan' in the dialog.",
     "Under 'My learning plan': 'Your plan lasts for this session. Download your career report to keep a copy.' (only "
     "while the plan has a skill; the report button is below). The dialog 'Clear your learning plan?' says 'Your 7 "
     "skills stay as they are. Only your saved plan and its progress will be removed:' with 'Your learning plan: 1 "
     "saved skill (Python)' and 'Your progress: 1 practice task marked done'. Cancel keeps everything. After 'Clear my "
     "plan' the plan is empty, the 7 skills and the target career stay."),
    ("K. Final improvements of 17 Dec 2026", "MT-66", "test_final_improvements: ProtectWork (Clear all skills)", "My careers",
     "Data science student, Data models saved",
     f"Open {URL}/my_skill_gaps?example=data and save Data models. Open My careers, open 'Your profile' and press "
     "'Clear all skills'. Read the dialog, then press 'Clear all skills' in it.",
     "The dialog 'Clear all skills?' says 'This removes all your skills. It also resets your learning plan and any "
     "completed practice tasks.' with 'Your 7 skills: Python, Statistics, Machine learning, Data analytics, SQL, Data "
     "mining, English' and 'Your learning plan: 1 saved skill (Data models)'. After confirming: 'All skills cleared.', "
     "and My careers asks for at least 6 skills."),
    ("K. Final improvements of 17 Dec 2026", "MT-67", "test_final_improvements: ProtectWork (example on My skills)", "My skills",
     "Data science student (from the link)",
     f"Open {URL}/my_skills?example=data. Press 'Try an example' next to the switch and choose 'Second-year computer "
     "science student' in the list. Then press 'Use these skills' and 'Use example'.",
     "Choosing in the list changes nothing (still '7 skills selected', the data science skills). 'Use these skills' "
     "opens 'Replace your current profile?' with 'The example second-year computer science student will replace your "
     "profile.' and 'Your 7 skills: Python, Statistics, Machine learning, Data analytics, SQL, Data mining, English'. After 'Use "
     "example' the screen stays on My skills with the computer science student's 7 skills and 'Loaded the example "
     "second-year computer science student.'. In a new tab (no skills yet) 'Use these skills' fills in an example at "
     "once, with no dialog."),
    ("K. Final improvements of 17 Dec 2026", "MT-68", "test_final_improvements: SixSkillsWording", "My skills, About", "Data science student",
     f"Open {URL}/my_skills?example=data and open 'Why 6 skills? Which languages?'. Then open About, 'Model "
     "performance' and 'Test details'.",
     "'Why 6? In tests with simulated profiles containing at least six skills, the correct broad IT role appeared in "
     "the top three suggestions about 9 times in 10. Finding the specific career within that role is harder: About "
     "shows both results.' About: '92%' with 'Broad IT role (1 of 7): the right one in the top 3 (held-out job ads)'; "
     "in Test details the row 'Broad IT role (1 of 7)' adds 'with 6-8 skills it was in the top 3 for 90%, and with 9 "
     "or more for 93%', and a separate row 'Specific career (1 of 17)' gives 57-79% (against 29%) and 53-74% for the "
     "exact career in the top 3."),
    ("K. Final improvements of 17 Dec 2026", "MT-69", "test_final_improvements: LearnIt", "My skill gaps", "Data science student",
     f"Open {URL}/my_skill_gaps?example=data. Without the mouse, press Tab until 'Why this skill and how to learn "
     "it' under Data models is focused and press Enter. Read the panel from the top. Do the same for R (press 'Show 7 "
     "more' first).",
     "The panel starts, right under its title, with 'How to learn it · picked by hand, not from the model' and 'Try "
     "this: Draw an entity-relationship diagram for a small shop (customers, orders, products), then turn it into "
     "tables with keys.'; then 'Why this skill · from the job ads and the model' with the counts, the score, the chart "
     "and its line. R's panel shows 'Free resource: R for Data Science, 2nd edition (free book)' right under its "
     "activity, opening in a new tab. Each panel has one activity. 'Save to my plan', 'Practice task done' and 'I "
     "have this skill' stay separate; ticking 'Practice task done' changes no result."),
    ("K. Final improvements of 17 Dec 2026", "MT-70", "test_final_improvements: SearchHint", "My skills", "Data science student",
     f"Open {URL}/my_skills?example=data at full width and read the search box. Make the window narrow (about "
     "390 px, or Safari's Responsive Design Mode on an iPhone size) and read it again. Type 'excel', then press "
     "'Clear'.",
     "At full width: 'Search skills, e.g. Python, Excel or teamwork'. On a phone width: 'Search skills…', never cut "
     "off, and the 'Area' box stays inside the skill box (no sideways scrolling, also at 360 px). 'excel' finds "
     "Spreadsheets; 'Clear' empties the box and the cursor stays in it."),
    ("K. Final improvements of 17 Dec 2026", "MT-71", "test_final_improvements: WhatIfEngine, WhatIfScreen", "My careers", "Data science student",
     f"Open {URL}/my_careers?example=data. Under the cards, open 'What if I learn this skill?'. Choose 'Data models' "
     "and press 'Simulate impact'. Read the cards above again, then press 'Reset simulation'.",
     "Closed at first; 'See how adding one skill could change your estimated role fit. Your profile stays the same.'; "
     "'Simulate impact' is greyed out until a skill is chosen. Result: 'With Data models, your top 3 roles would stay "
     "the same.' and a table: Software Developer 77.7% #1 → 80.1% #1, +2.4; IT Support and Expertise 11.9% #2 → 11.8% "
     "#2, −0.1; IT Consultant / Business Analyst 7.1% #3 → 5.9% #3, −1.2; then the note that this compares two model "
     "estimates, does not guarantee a job, and leaves the 2027 projections as they are. The cards, 'Your profile' and "
     "the report do not change. 'Reset simulation' removes the table and the choice."),
    ("K. Final improvements of 17 Dec 2026", "MT-72", "test_final_improvements: WhatIfEngine", "My careers",
     "Second-year computer science student; Data science student",
     f"Open {URL}/my_careers?example=cs, simulate 'Angular'. Then open {URL}/my_careers?example=data in a new tab "
     "and simulate 'Cisco'.",
     "Angular: 'With Angular, IT Consultant / Business Analyst would enter your top 3 and Systems Administrator would "
     "leave it.' Rows: Software Developer 96.5% #1 → 99.0% #1, +2.5; IT Support and Expertise 1.3% #2 → 0.6% #2, "
     "−0.7; Systems Administrator 'Leaves your top 3' 1.2% #3 → 0.1% #4, −1.1; IT Consultant / Business Analyst 'Enters "
     "your top 3' 0.7% #4 → 0.2% #3, −0.5. Cisco: Software Developer 77.7% #1 → 35.0% #2, −42.7 (a fall is shown as a "
     "fall); IT Support and Expertise 11.9% → 43.7%, +31.8; Systems Administrator enters (2.3% → 10.3%, +8.0); IT "
     "Consultant / Business Analyst leaves (7.1% → 6.9%, −0.2)."),
    ("K. Final improvements of 17 Dec 2026", "MT-73", "test_final_improvements: ProtectWork (imported skills inside the example)",
     "My skills, Home", "A new session; pasted resume text 'SQL, Python, Java'",
     f"Open {{URL}}/my_skills in a new tab, choose 'Upload resume', open 'Paste text instead', paste 'SQL, Python, "
     "Java' and press 'Find skills'. Untick Java and press 'Add 2 new skills'. Click Home and press 'Try an example'. "
     "Read the dialog and press 'Cancel'. On My skills press 'Change resume' and paste the same text again.",
     "Although the example data science student also has SQL and Python, the dialog 'Replace your current profile?' "
     "opens: 'Your 2 skills: SQL, Python' and 'Your resume choices: Java left out'. After Cancel the profile still has "
     "SQL and Python. The same text again offers only Java, unticked (SQL and Python are shown as already in your "
     "profile)."),
]

BEFORE = [
    "Start the app from the VS Code terminal, in the project folder: .venv/bin/python -m streamlit run app/Home.py "
    f"(it opens at {URL}).",
    "Use one browser for the whole run, with the window at full width. Write its name and version at the top.",
    "Start each case in a new tab, unless it says to continue from the case before. A new tab starts with no skills "
    "and opens on the homepage; go to My skills with 'Get started' or the top bar. The links with ?example= fill in "
    "an example student.",
    "On My skills, skills can be added in three ways: the skill studio under 'Select skills' (search box, type "
    "buttons and Area, click a skill), the 'Your skills' box under 'Your profile' (type, then pick from the list), "
    "and 'Upload resume'. All three change the same list.",
    "The app has no sidebar. On My careers, My skill gaps and Jobs beyond IT, your skills and learning plan are in "
    "the 'Your profile' menu at the right of the screen's header.",
    "Do what the Steps say, then write in 'Actual result' what the screen shows, with its numbers and names.",
    "Mark Pass only if everything under 'Expected result' is on the screen. Otherwise mark Fail and say what differed. "
    "Do not change the app during the run; note any problem and fix it afterwards, then run the case again and keep "
    "both results.",
    "Save a screenshot for each case (Cmd+Shift+4) as MT-01.png, MT-02.png ... in reports/app_screenshots/manual/.",
    "Section J downloads career reports: they go to your browser's Downloads folder (open them in Preview). Delete "
    "them afterwards, or keep one as evidence; the app itself saves nothing.",
    f"Section I (resume import) uses the fictional sample resumes in the folder {FIX} (if it is missing, make it with "
    ".venv/bin/python tests/resume_fixtures.py). Upload a file by choosing 'Upload resume' at the top of My skills "
    "and dragging the file from Finder onto the upload box, or with its 'Browse files' button. Start the app with the "
    "project's .venv as above: reading PDFs needs the pypdf package, which the system Python does not have.",
]
SCOPE = ("This checklist tests whether Carevolve's features work as intended, by hand, in a real browser. It repeats "
         "the automated test cases of Phase 9 and checks the features added in Phase 10 (the redesign, the resume "
         "import, the simpler screens and layout of 12-14 Dec 2026, and the improvements of 15-17 Dec 2026). Every profile "
         "and resume is fictional, and no "
         "students take part (ERC4 exemption). It does not measure whether students find the app easy to use.")
COLUMNS = ["Section", "ID", "Repeats automated case", "Screen", "Simulated profile or input", "Steps",
           "Expected result", "Actual result", "Pass / Fail", "Screenshot", "Notes"]


def write_csv():
    CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(CSV, "w", newline="", encoding="utf-8-sig") as f:       # utf-8-sig so that Excel reads the dashes
        w = csv.writer(f)
        w.writerow(COLUMNS)
        for case in CASES:
            w.writerow(list(case) + ["", "", "", ""])


def _run(text, bold=False, size=None):
    props = ("<w:b/>" if bold else "") + (f'<w:sz w:val="{size}"/>' if size else "")
    rpr = f"<w:rPr>{props}</w:rPr>" if props else ""
    return f'<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def _para(text="", bold=False, size=None, after=120):
    return f'<w:p><w:pPr><w:spacing w:after="{after}"/></w:pPr>{_run(text, bold, size) if text else ""}</w:p>'


def _table(rows, height=None):
    """Two columns: a shaded label and a value (an empty value is a box to fill in)."""
    border = "".join(f'<w:{b} w:val="single" w:sz="4" w:color="999999"/>'
                     for b in ("top", "left", "bottom", "right", "insideH", "insideV"))
    out = [f'<w:tbl><w:tblPr><w:tblW w:w="9000" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:tblBorders>{border}</w:tblBorders>'
           '<w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr>'
           '<w:tblGrid><w:gridCol w:w="2600"/><w:gridCol w:w="6400"/></w:tblGrid>']
    for label, value in rows:
        tall = f'<w:trPr><w:trHeight w:val="{height}"/></w:trPr>' if (height and not value) else ""
        out.append(f'<w:tr>{tall}<w:tc><w:tcPr><w:tcW w:w="2600" w:type="dxa"/><w:shd w:val="clear" w:color="auto" '
                   f'w:fill="E8EEF7"/></w:tcPr>{_para(label, bold=True, size=20, after=0)}</w:tc>'
                   f'<w:tc><w:tcPr><w:tcW w:w="6400" w:type="dxa"/></w:tcPr>{_para(value or NBSP, size=20, after=0)}</w:tc></w:tr>')
    out.append("</w:tbl>")
    return "".join(out)


def write_docx():
    body = [_para("Carevolve: manual test checklist", bold=True, size=36),
            _para("Phase 9 Step 6, functional evaluation of the prototype (RO3: to build a prototype that gives "
                  "students personalised career suggestions and skill recommendations). Updated for the Phase 10 "
                  "redesign, the resume import, the screens and layout of 14 Dec 2026, and the improvements of 15 Dec 2026."),
            _para(SCOPE, bold=True),
            _table([(k, "") for k in ["Tested by", "Date", "Computer and operating system", "Browser and version",
                                      "Time taken", f"Cases passed (of {len(CASES)})"]], height=400),
            _para(""), _para("Before you start", bold=True, size=28)]
    body += [_para(f"{i}. {b}") for i, b in enumerate(BEFORE, 1)]
    section = None
    for sec, cid, auto, screen, profile, steps, expected in CASES:
        if sec != section:
            body.append(_para(sec, bold=True, size=28, after=160))
            section = sec
        body.append(_para(cid, bold=True, size=24, after=60))
        body.append(_table([("Repeats automated case", auto), ("Screen", screen),
                            ("Simulated profile or input", profile), ("Steps", steps),
                            ("Expected result", expected), ("Actual result", ""),
                            ("Pass / Fail", "☐ Pass     ☐ Fail"), ("Screenshot", f"{cid}.png"),
                            ("Notes", "")], height=900))
        body.append(_para(""))
    body.append(_para("Summary", bold=True, size=28))
    body.append(_table([(k, "") for k in ["Cases run", "Passed", "Failed (IDs)",
                                          "Problems found and what was done"]], height=600))
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    document = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document {ns}><w:body>{"".join(body)}'
                '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" '
                'w:left="1134" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>')
    styles = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles {ns}><w:docDefaults><w:rPrDefault>'
              '<w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="Calibri" w:cs="Calibri"/>'
              '<w:sz w:val="22"/></w:rPr></w:rPrDefault></w:docDefaults></w:styles>')
    types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/'
             'package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-'
             'package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override '
             'PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.'
             'wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/'
             'vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats'
            '.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
            'officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    doc_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.'
                'openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.'
                'openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
    with zipfile.ZipFile(DOCX, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", document)
        z.writestr("word/styles.xml", styles)
        z.writestr("word/_rels/document.xml.rels", doc_rels)


if __name__ == "__main__":
    ids = [c[1] for c in CASES]
    assert len(ids) == len(set(ids)), "duplicate case IDs"
    write_csv()
    write_docx()
    print(f"{len(CASES)} cases. Saved {DOCX.relative_to(ROOT)} and {CSV.relative_to(ROOT)}")
