"""Recognisable skill names (15 Dec 2026, master prompt improvement 4; RO3).

The job ads tag skills with ESCO's formal names ("use spreadsheets software", "tools for software configuration
management", "work in teams"). Students recognise "Spreadsheets", "Version control" and "Teamwork" faster, so the app
shows those, everywhere a skill is named: the skill studio and the search box, the resume review, the career cards,
the comparisons, the skill gaps, the learning plan and the career report. This module is the one place they come from.

Rules:
- NAMES is keyed by the skill's ID in the job data (the `skill` column of the role model's features), never by the
  shown name. Only skills whose formal name is hard to recognise are listed; the others keep their formal name, with a
  capital first letter and ESCO's tags such as "(computer programming)" left out (Python, not "Python (computer
  programming)").
- A tool or product in brackets ("Spreadsheets (Excel)", "Version control (Git)", "Business intelligence (Power BI,
  Tableau)") is shown only when the student's own resume names it: TOOLS lists the tools each broad skill covers, as
  the resume import found them. A broad skill alone never says which product the student uses.
- Where students choose skills, HINTS add examples to help them find a skill ("Spreadsheets (e.g. Excel)"). They are
  for finding only, and they are not the resume import's aliases (carevolve/domain/resume/ and app_helpers.EVERYDAY_NAMES are
  unchanged, so the resume rules find exactly the same skills as before).
- The formal (ESCO) name stays available as a detail (formal()), for example in "Why this skill" and the report.
Nothing here changes a skill's ID, label, the model's inputs or any result: names are for display only.
"""
import re

# Skill IDs whose label in the app differs from the ID in the job data (checked by tests/test_skill_names.py).
LABEL_IDS = {"C++": "C\\+\\+", "Oracle (general)": "Oracle Warehouse Builder", "SAP (general)": "SAP Data Services",
             "manage security": "manage securities",
             "critically evaluate information and its sources": "critically evaluate information and its sources ",
             "promote ideas, products, services": "promote ideas, products, services "}

# ESCO tags in brackets that add nothing for a student: "Python (computer programming)" -> "Python".
_TAGS = re.compile(r"\s*\((computer programming|mobile operating systems|general|tools for software configuration "
                   r"management|integrated development environment software)\)$")

# skill ID -> recognisable name (only where the formal name is hard to recognise; keep them unique)
NAMES = {
    # technical
    "administer ICT system": "IT system administration",
    "analyse big data": "Big data analysis",
    "apply change management": "Change management",
    "apply information security policies": "Information security policies",
    "concepts of telecommunications": "Telecommunications concepts",
    "control objectives for information and related technology": "COBIT (IT governance framework)",
    "create prototype of user experience solutions": "UX prototyping",
    "cyber security": "Cybersecurity",
    "data extraction, transformation and loading tools": "ETL tools (extract, transform, load)",
    "deploy ICT systems": "IT system deployment",
    "develop ICT test suite": "Test suite development",
    "develop predictive models": "Predictive modelling",
    "distributed directory information services": "Directory services",
    "do cloud refactoring": "Cloud refactoring",
    "ensure information security": "Information security",
    "execute software tests": "Software testing",
    "handle incidents": "Incident handling",
    "have computer literacy": "Computer literacy",
    "ICT communications protocols": "Network protocols",
    "ICT encryption": "Encryption",
    "ICT networking hardware": "Networking hardware",
    "ICT project management methodologies": "IT project management methods",
    "ICT security standards": "IT security standards",
    "ICT system integration": "IT system integration",
    "implement ICT recovery system": "IT disaster recovery",
    "integrated development environment software": "Development environments (IDEs)",
    "JavaScript Framework": "JavaScript frameworks",
    "maintain database": "Database maintenance",
    "maintain internet protocol configuration": "IP configuration",
    "manage data": "Data management",
    "manage database": "Database management",
    "manage digital documents": "Digital document management",
    "manage ICT virtualisation environments": "Virtualisation",
    "manage keys for data protection": "Encryption key management",
    "manage quantitative data": "Quantitative data management",
    "manage software releases": "Software release management",
    "manage system security": "System security management",
    "manage tests": "Test management",
    "normalise data": "Data normalisation",
    "online analytical processing": "OLAP (online analytical processing)",
    "operate 3D computer graphics software": "3D graphics software",
    "operate relational database management system": "Relational databases",
    "penetration testing tool": "Penetration testing",
    "perform backups": "Backups",
    "principles of artificial intelligence": "Artificial intelligence",
    "quality assurance methodologies": "Quality assurance methods",
    "systems development life-cycle": "Systems development life cycle (SDLC)",
    "tools for ICT test automation": "Test automation tools",
    "tools for software configuration management": "Version control",
    "unified modelling language": "UML (unified modelling language)",
    "use creative suite software": "Creative design software",
    "use data processing techniques": "Data processing",
    "use databases": "Databases",
    "use markup languages": "Markup languages",
    "use microsoft office": "Microsoft Office",
    "use online tools to collaborate": "Online collaboration tools",
    "use presentation software": "Presentation software",
    "use spreadsheets software": "Spreadsheets",
    "use word processing software": "Word processing",
    "web application security threats": "Web application security",
    "World Wide Web Consortium standards": "W3C web standards",
    # business & domain
    "analyse business requirements": "Business requirements analysis",
    # soft skills: ESCO uses verbs ("work in teams"), students and job titles use nouns
    "address an audience": "Public speaking",
    "adapt to change": "Adaptability",
    "attend to detail": "Attention to detail",
    "build networks": "Professional networking",
    "communicate with stakeholders": "Stakeholder communication",
    "cooperate with colleagues": "Working with colleagues",
    "cooperate with professionals": "Working with professionals",
    "cope with stress": "Coping with stress",
    "demonstrate willingness to learn": "Willingness to learn",
    "lead a team": "Team leadership",
    "lead others": "Leadership",
    "listen actively": "Active listening",
    "make decisions": "Decision making",
    "manage a team": "Team management",
    "manage time": "Time management",
    "meet deadlines": "Meeting deadlines",
    "negotiate compromises": "Negotiation",
    "resolve conflicts": "Conflict resolution",
    "show initiative": "Initiative",
    "solve problems": "Problem solving",
    "think analytically": "Analytical thinking",
    "think creatively": "Creative thinking",
    "think critically": "Critical thinking",
    "think innovately": "Innovative thinking",
    "think proactively": "Proactive thinking",
    "work in an organised manner": "Being organised",
    "work in teams": "Teamwork",
    "work independently": "Working independently",
    # languages
    "interact verbally in English": "Spoken English",
    "write English": "Written English",
}

# Tools and products that belong to one broad skill, as a resume names them (lower case, words only) -> shown name.
# Used only for the words the resume import actually found (resume.py's ALIASES map these words to the broad skill).
TOOLS = {
    "use spreadsheets software": {"excel": "Excel", "microsoft excel": "Excel", "ms excel": "Excel",
                                  "google sheets": "Google Sheets"},
    "business intelligence": {"power bi": "Power BI", "powerbi": "Power BI", "tableau": "Tableau", "qlik": "Qlik",
                              "qlikview": "QlikView", "qlik sense": "Qlik Sense", "looker studio": "Looker Studio"},
    "tools for software configuration management": {"git": "Git", "github": "GitHub", "gitlab": "GitLab",
                                                    "bitbucket": "Bitbucket", "subversion": "Subversion",
                                                    "svn": "Subversion"},
    "manage ICT virtualisation environments": {"vmware": "VMware", "docker": "Docker", "kubernetes": "Kubernetes",
                                               "k8s": "Kubernetes", "hyper v": "Hyper-V"},
    "cloud technologies": {"aws": "AWS", "amazon web services": "AWS", "azure": "Azure", "microsoft azure": "Azure",
                           "google cloud": "Google Cloud", "google cloud platform": "Google Cloud", "gcp": "Google Cloud"},
    "JavaScript Framework": {"react": "React", "react js": "React", "reactjs": "React", "react native": "React Native",
                             "vue": "Vue", "vue js": "Vue", "vuejs": "Vue", "jquery": "jQuery", "next js": "Next.js",
                             "nextjs": "Next.js", "express js": "Express", "expressjs": "Express"},
    "operating systems": {"linux": "Linux", "ubuntu": "Ubuntu", "debian": "Debian", "centos": "CentOS",
                          "red hat": "Red Hat", "redhat": "Red Hat", "unix": "Unix", "windows": "Windows",
                          "windows server": "Windows Server", "macos": "macOS", "mac os": "macOS"},
    "use markup languages": {"html": "HTML", "html5": "HTML", "xhtml": "XHTML", "xml": "XML"},
    "NoSQL": {"mongodb": "MongoDB", "mongo db": "MongoDB", "cassandra": "Cassandra", "couchdb": "CouchDB",
              "dynamodb": "DynamoDB"},
    "statistics": {"spss": "SPSS", "stata": "Stata"},
    "deep learning": {"tensorflow": "TensorFlow", "pytorch": "PyTorch", "keras": "Keras"},
    "machine learning": {"scikit learn": "scikit-learn", "sklearn": "scikit-learn"},
    "integrated development environment software": {"vs code": "VS Code", "vscode": "VS Code",
                                                    "visual studio code": "VS Code", "intellij": "IntelliJ IDEA",
                                                    "intellij idea": "IntelliJ IDEA", "pycharm": "PyCharm",
                                                    "netbeans": "NetBeans"},
    "tools for ICT test automation": {"selenium": "Selenium", "appium": "Appium", "cypress": "Cypress",
                                      "junit": "JUnit", "testng": "TestNG", "katalon": "Katalon"},
    "penetration testing tool": {"metasploit": "Metasploit", "burp suite": "Burp Suite", "nmap": "Nmap",
                                 "kali linux": "Kali Linux"},
    "use presentation software": {"powerpoint": "PowerPoint", "power point": "PowerPoint",
                                  "microsoft powerpoint": "PowerPoint", "ms powerpoint": "PowerPoint",
                                  "google slides": "Google Slides"},
    "use word processing software": {"microsoft word": "Word", "ms word": "Word", "google docs": "Google Docs"},
    "use online tools to collaborate": {"microsoft teams": "Microsoft Teams", "ms teams": "Microsoft Teams",
                                        "google workspace": "Google Workspace", "g suite": "Google Workspace",
                                        "slack": "Slack", "trello": "Trello", "google meet": "Google Meet"},
    "use creative suite software": {"photoshop": "Photoshop", "adobe photoshop": "Photoshop",
                                    "adobe illustrator": "Illustrator", "indesign": "InDesign",
                                    "adobe indesign": "InDesign", "premiere pro": "Premiere Pro",
                                    "adobe premiere": "Premiere Pro", "after effects": "After Effects"},
    "create prototype of user experience solutions": {"figma": "Figma", "adobe xd": "Adobe XD"},
    "customer relationship management": {"salesforce": "Salesforce"},
    "geographic information systems": {"arcgis": "ArcGIS", "qgis": "QGIS"},
    "analyse big data": {"apache spark": "Apache Spark", "pyspark": "PySpark"},
    "computer vision": {"opencv": "OpenCV"},
    "embedded systems": {"arduino": "Arduino", "raspberry pi": "Raspberry Pi"},
    "learning management systems": {"moodle": "Moodle"},
}

# Examples shown where students choose a skill, to help them find it (search only; not a claim about the student).
HINTS = {
    "use spreadsheets software": "e.g. Excel",
    "use markup languages": "e.g. HTML",
    "operating systems": "e.g. Linux, Windows, macOS",
    "build networks": "professional contacts",
    "tools for software configuration management": "e.g. Git",
    "business intelligence": "e.g. Power BI, Tableau",
    "manage ICT virtualisation environments": "e.g. Docker, VMware",
    "cloud technologies": "e.g. AWS, Azure",
    "JavaScript Framework": "e.g. React, Vue",
}


def skill_id(label):
    """The skill's ID in the job data (the same as its label, except for the few in LABEL_IDS)."""
    return LABEL_IDS.get(label, label)


def formal(label):
    """The skill's formal (ESCO) name as the job data has it, with a capital first letter ('Use spreadsheets software')."""
    label = str(label)
    if len(label) > 1 and label[0].islower() and not label[1].isupper():
        return label[0].upper() + label[1:]
    return label


def name(label, tools=()):
    """The name students see: the recognisable name, plus the tools their own resume named, if any.

    name("use spreadsheets software") -> "Spreadsheets"; name("use spreadsheets software", ["Excel"]) ->
    "Spreadsheets (Excel)"; name("Python (computer programming)") -> "Python".
    """
    base = NAMES.get(skill_id(label))
    if base is None:
        base = formal(_TAGS.sub("", str(label)))
    tools = [t for t in dict.fromkeys(tools or ()) if t]
    return f"{base} ({', '.join(tools)})" if tools else base


def renamed(label):
    """Whether the shown name differs from the formal one (then the formal name is offered as a detail)."""
    return name(label).lower() != formal(label).lower()


def picker_name(label):
    """The name where students choose skills: the shown name, plus examples that help them find it, e.g.
    'Spreadsheets (e.g. Excel)'. The same text for everyone, every time (the search box needs fixed option names)."""
    hint = HINTS.get(skill_id(label))
    return f"{name(label)} ({hint})" if hint else name(label)


def hint_words(label):
    """The words of a skill's hint, for search: 'e.g. Linux, Windows, macOS' -> 'Linux, Windows, macOS'."""
    hint = HINTS.get(skill_id(label), "")
    return hint[5:] if hint.startswith("e.g. ") else hint


def _key(text):
    return " ".join(re.sub(r"[^0-9a-z+#]+", " ", str(text).lower()).split())


def tools_found(label, words):
    """The tools named in a resume for one skill: the words the import found that are tools of that skill, as shown
    names, in order and without repeats (['Power BI', 'Tableau']). Words that are the skill itself give nothing."""
    table = TOOLS.get(skill_id(label), {})
    out = []
    for w in words or ():
        t = table.get(_key(w))
        if t and t not in out:
            out.append(t)
    return out


def grouping_note(label, tools):
    """Why two or more tools count as one skill, for the resume review: 'Power BI and Tableau both count as Business
    intelligence: the job ads name the skill, not the tool.' None for fewer than two tools."""
    tools = list(dict.fromkeys(tools or ()))
    if len(tools) < 2:
        return None
    both = "both" if len(tools) == 2 else "all"
    listed = ", ".join(tools[:-1]) + " and " + tools[-1]
    return f"{listed} {both} count as {name(label)}: the job ads name the skill, not the tool."


# Everyday names for skills that students would not find under their ESCO name (Phase 9 Step 6, case T1-3: on the
# first run the search box found nothing for HTML, Linux or Excel). They are shown in brackets only where students
# choose skills (the search box and the browse buttons on My skills); the skill itself, and every result, stay the same.
EVERYDAY_NAMES = {
    "use markup languages": "HTML",                  # ESCO description: "... process types of documents such as HTML"
    "operating systems": "Linux, Windows, macOS",    # ESCO description names Linux, Windows and MacOS
    "use spreadsheets software": "Excel",            # by meaning: Excel is a spreadsheet program (ESCO does not name it here)
    "build networks": "professional contacts",       # ESCO description: "... maintain alliances, contacts or partnerships";
}                                                    # not computer networks, which a student typing 'network' may expect
