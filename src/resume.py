"""Resume import (Phase 10 addition to the prototype, RO3): suggest skills from a student's resume.

A student can upload a resume (a text-based PDF or a Word .docx file) or paste its text, and Carevolve suggests the
skills it mentions, chosen only from the 436 skills the app offers. The student reviews the suggestions; only the ones
they confirm are added to their profile, the same list the manual picker changes, so the careers and skill gaps are
worked out exactly as for skills chosen by hand.

The matching is local and explainable (no AI service, no API key, no trained model):
1. read_resume() reads the file in memory: a PDF with pypdf (only PDFs that contain text: a scanned picture has none),
   a .docx with the standard library (the document's XML, with its tables, text boxes, headers and footers).
   E-mail addresses, web addresses and phone numbers are removed first, so they are never matched or quoted.
2. find_skills() splits the text into lines and short clauses and follows the resume's sections (Skills, Coursework,
   Projects, Experience, Education, Interests ...) from their headings.
3. In each clause it looks for each skill's own name and the other names in ALIASES (everyday names, spellings,
   abbreviations, and tools that belong to a skill, such as Power BI for business intelligence): whole words only,
   ignoring capitals and punctuation, British and American spellings alike ("visualization" = "visualisation"), and
   with the verb forms of skills named by a verb ("solve problems": solved, solving problems).
4. A mention is a clear match, ticked in the review, unless its context says otherwise; then it is left unticked with
   the reason: the student wants to learn it ("interested in learning Python"), says they have not used it, it is only
   in a degree title, it is listed under interests, the word often means something else (R, Swift, Ruby ...), or it
   looks like a company name ("intern at Oracle"). Words that plainly are not the skill are dropped ("I excel at
   teamwork" is not Excel). A degree title never adds skills by itself: only skills that are named count.
5. One suggestion per skill, with the resume section and a short quote of where it was found. No proficiency levels.

Nothing here writes files, keeps the text after a call or logs it.
"""
import io
import logging
import re
import unicodedata
import zipfile
from xml.etree import ElementTree as ET

from .app_helpers import EVERYDAY_NAMES

# pypdf reports problems in a file through logging; its messages could quote parts of the file, so keep them out of
# the app's logs.
logging.getLogger("pypdf").setLevel(logging.CRITICAL)

MAX_BYTES = 10 * 1024 * 1024        # the largest file read (also server.maxUploadSize in .streamlit/config.toml)
MAX_PAGES = 10                      # a resume has 1-3 pages; only the first 10 pages of a longer PDF are read
MAX_PART_BYTES = 20 * 1024 * 1024   # a .docx part larger than this when unpacked is refused (protects against zip bombs)
MIN_TEXT_CHARS = 30                 # a PDF with fewer letters than this has no text layer: a scanned picture


class ResumeError(Exception):
    """A resume that cannot be read. kind: empty, too_large, unsupported, doc, protected, no_text, unreadable,
    no_pdf_reader (the app turns it into a message)."""

    def __init__(self, kind):
        super().__init__(kind)
        self.kind = kind


# ---------------------------------------------------------------- reading the file
PDF_MAGIC = b"%PDF-"
ZIP_MAGIC = b"PK\x03\x04"
OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"     # old Word .doc files, and password-protected .docx files
_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"   # XML namespace names, not web addresses
_MC_FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"


def read_resume(name, data):
    """{"lines": [...], "source": "pdf" or "docx", "truncated": bool} from a file's bytes, read in memory.

    The file type is told by its content, not its name; the name only words the message for a file that is neither.
    Raises ResumeError when the file cannot be read.
    """
    if not data:
        raise ResumeError("empty")
    if len(data) > MAX_BYTES:
        raise ResumeError("too_large")
    if PDF_MAGIC in data[:1024]:
        return _read_pdf(data)
    if data.startswith(ZIP_MAGIC):
        return _read_docx(data)
    if data.startswith(OLE_MAGIC):
        raise ResumeError("doc")
    if str(name or "").lower().endswith((".pdf", ".docx")):
        raise ResumeError("unreadable")              # named like a resume file, but its content is something else
    raise ResumeError("unsupported")


def text_lines(text):
    """The same result for text the student pasted."""
    return {"lines": _clean_lines(str(text or "").splitlines()), "source": "text", "truncated": False}


def _read_pdf(data):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ResumeError("no_pdf_reader") from None
    try:
        reader = PdfReader(io.BytesIO(data), strict=False)
        if reader.is_encrypted:
            try:
                opened = reader.decrypt("")       # some PDFs are encrypted only to set permissions, with no password
            except Exception:
                opened = 0
            if not opened:
                raise ResumeError("protected")
        n = len(reader.pages)
        texts = [reader.pages[i].extract_text() or "" for i in range(min(n, MAX_PAGES))]
    except ResumeError:
        raise
    except Exception:
        raise ResumeError("unreadable") from None
    text = "\n".join(texts)
    if sum(ch.isalnum() for ch in text) < MIN_TEXT_CHARS:
        raise ResumeError("no_text")
    return {"lines": _clean_lines(_join_broken_words(text.splitlines())), "source": "pdf", "truncated": n > MAX_PAGES}


def _join_broken_words(lines):
    """A PDF line that ends in a hyphen and a next line that starts in lower case are one word: 'pro-' + 'gramming'."""
    out = []
    for line in lines:
        line = line.rstrip()
        if out and out[-1].endswith("-") and line[:1].islower() and not out[-1].endswith(" -"):
            out[-1] = out[-1][:-1] + line
        else:
            out.append(line)
    return out


def _read_docx(data):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        names = set(z.namelist())
    except Exception:
        raise ResumeError("unreadable") from None
    if "word/document.xml" not in names:
        raise ResumeError("unsupported")          # another kind of zip file: .xlsx, .pptx, .odt, .pages ...
    parts = sorted(n for n in names if re.fullmatch(r"word/header\d*\.xml", n)) + ["word/document.xml"] + \
        sorted(n for n in names if re.fullmatch(r"word/footer\d*\.xml", n))
    lines = []
    for part in parts:
        if z.getinfo(part).file_size > MAX_PART_BYTES:
            raise ResumeError("too_large")
        try:
            xml = z.read(part)
        except RuntimeError:                      # a zip-level password
            raise ResumeError("protected") from None
        except Exception:
            raise ResumeError("unreadable") from None
        if b"<!DOCTYPE" in xml or b"<!ENTITY" in xml:   # Word never writes these; refuse rather than expand entities
            raise ResumeError("unreadable")
        try:
            root = ET.fromstring(xml)
        except ET.ParseError:
            raise ResumeError("unreadable") from None
        out = []
        _walk_docx(root, out, [])
        lines.extend(out)
    return {"lines": _clean_lines(lines), "source": "docx", "truncated": False}


def _walk_docx(el, out, buf):
    """Paragraphs in document order, one line each: table cells and text boxes give lines of their own."""
    for child in el:
        tag = child.tag
        if tag == _MC_FALLBACK:                   # the same text box again, for old versions of Word
            continue
        if tag == _W + "p":
            inner = []
            _walk_docx(child, out, inner)
            out.append("".join(inner))
        elif tag == _W + "t":
            buf.append(child.text or "")
        elif tag in (_W + "tab", _W + "ptab"):
            buf.append("   ")                     # a tab separates like a column gap
        elif tag in (_W + "br", _W + "cr"):
            buf.append("\n")
        elif tag == _W + "noBreakHyphen":
            buf.append("-")
        else:
            _walk_docx(child, out, buf)


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_URL = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|my|org|io|dev|edu|gov|co|me|app|info|biz)\b(?:/\S*)?",
                  re.I)
_PHONE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)")
_YEARS = re.compile(r"(?:19|20)\d\d\s*[-–/]\s*(?:19|20)\d\d")      # "2023-2027" is a date, not a phone number


def _clean_lines(raw):
    out = []
    for text in raw:
        for line in unicodedata.normalize("NFKC", str(text)).replace("\t", "   ").split("\n"):
            line = _PHONE.sub(lambda m: m.group() if _YEARS.fullmatch(m.group()) else " ",
                              _URL.sub(" ", _EMAIL.sub(" ", line)))
            if line.strip():
                out.append(line.rstrip())
    return out


# ---------------------------------------------------------------- other names for the app's skills
# A skill label (as the app has it) and other ways a resume names that skill. Four kinds of names: spellings and
# abbreviations of the same skill (PostgreSQL: postgres); everyday names (XML as a markup language; the app's own
# everyday names, app_helpers.EVERYDAY_NAMES, the ones the search box shows in brackets, are added from there, see
# other_names()); tools and products that belong to the skill (Power BI and Tableau are business intelligence tools;
# ESCO's own description of a skill names some of them, as noted); and everyday phrases for soft skills, which ESCO
# names with a verb ("work in teams") and resumes mostly with a noun ("teamwork"). Words written with capitals count
# only when written with capitals in the resume (JS, BI, AI, Windows). The review shows the words found, so a student
# sees why a skill is suggested.
ALIASES = {
    # programming languages, and frameworks that are written in them
    "Python (computer programming)": ["python3", "numpy", "pandas", "django"],
    "Java (computer programming)": ["j2ee", "java ee", "jdk", "spring boot"],
    "JavaScript": ["java script", "JS", "es6", "ecmascript", "node.js", "nodejs", "node js"],
    "JavaScript Framework": ["javascript frameworks", "React", "react.js", "reactjs", "react js", "react native", "Vue",
                             "vue.js", "vuejs", "jquery", "next.js", "nextjs", "express.js", "expressjs"],
    "Angular": ["angularjs", "angular.js", "angular js"],
    "C#": ["c sharp", "csharp"],
    "C++": ["cpp", "c plus plus"],
    "ASP.NET": ["asp net", "asp .net"],
    "Visual Studio .NET": ["visual studio", "vb.net", "vb .net", "visual basic"],
    "integrated development environment software": ["IDE", "IDEs", "vs code", "vscode", "visual studio code", "intellij",
                                                     "intellij idea", "pycharm", "netbeans"],
    "Objective-C": ["objective c", "objc"],
    "Swift (computer programming)": ["swiftui"],
    "Ruby (computer programming)": ["ruby on rails"],
    "PHP": ["laravel", "codeigniter"],
    "R": ["r programming", "r language", "rstudio", "r studio", "tidyverse", "ggplot2"],
    "MATLAB": ["simulink"],
    "algorithms": ["algorithm", "data structures and algorithms"],
    "object-oriented modelling": ["oop", "object oriented programming", "object oriented design",
                                  "object oriented analysis", "ooad"],
    "unified modelling language": ["uml"],
    "service-oriented modelling": ["SOA", "service oriented architecture"],
    # data and AI
    "SQL": ["tsql", "t sql", "pl sql", "plsql", "structured query language"],
    "SQL Server": ["ms sql", "mssql", "ms sql server", "microsoft sql server", "ssms"],
    "SQL Server Integration Services": ["ssis"],
    "MySQL": ["my sql"],
    "PostgreSQL": ["postgres", "postgre sql", "postgre"],
    "NoSQL": ["no sql", "mongodb", "mongo db", "cassandra", "couchdb", "dynamodb"],
    "Oracle (general)": ["oracle database", "oracle db", "oracle sql"],
    "DB2": ["ibm db2"],
    "use databases": ["database", "databases", "database systems", "database management system", "dbms"],
    "operate relational database management system": ["rdbms", "relational database", "relational databases",
                                                      "relational database management system"],
    "data models": ["data modelling", "database design", "erd", "entity relationship diagram", "er diagram"],
    "data warehouse": ["data warehousing"],
    "data extraction, transformation and loading tools": ["etl", "etl tools", "extract transform load"],
    "business intelligence": ["BI", "power bi", "powerbi", "tableau", "qlik", "qlikview", "qlik sense", "looker studio"],
    "data analytics": ["data analysis"],
    "use data processing techniques": ["data processing", "data preprocessing", "data pre processing", "data cleaning",
                                       "data visualisation"],      # ESCO: "... represent figures and data using charts"
    "machine learning": ["ML", "scikit learn", "sklearn", "supervised learning", "unsupervised learning"],
    "deep learning": ["neural network", "neural networks", "tensorflow", "pytorch", "keras"],
    "principles of artificial intelligence": ["artificial intelligence", "AI", "generative ai", "gen ai"],
    "natural language processing": ["NLP"],
    "computer vision": ["opencv", "image recognition", "object detection"],
    "analyse big data": ["big data", "big data analytics", "apache spark", "pyspark"],
    "Hadoop": ["hdfs", "mapreduce"],
    "statistics": ["statistical analysis", "spss", "stata"],
    "develop predictive models": ["predictive modelling", "predictive models", "predictive analytics"],
    "gather data": ["data collection"],
    "online analytical processing": ["olap"],
    # web and mobile
    "use markup languages": ["html", "html5", "xhtml", "xml"],
    "CSS": ["css3", "scss", "sass"],
    "web programming": ["web development", "web application development", "front end development",
                        "frontend development", "full stack development", "full stack", "fullstack"],
    "search engine optimisation": ["seo"],
    "World Wide Web Consortium standards": ["w3c", "w3c standards"],
    "create prototype of user experience solutions": ["ux design", "ui ux", "ui ux design", "user experience design",
                                                      "wireframes", "wireframing", "figma", "adobe xd"],
    "design prototypes": ["prototyping"],
    "Android (mobile operating systems)": ["android development", "android studio", "android app", "android apps"],
    "iOS": ["ios development"],
    # cloud, systems and networks
    "cloud technologies": ["cloud computing", "aws", "amazon web services", "Azure", "microsoft azure", "google cloud",
                           "google cloud platform", "gcp", "cloud services"],
    "DevOps": ["ci cd", "continuous integration", "continuous delivery", "continuous deployment"],
    "manage ICT virtualisation environments": ["virtualisation", "vmware", "docker", "kubernetes", "k8s",
                                               "virtual machines", "hyper v"],      # ESCO names VMware, Docker, Kubernetes
    "tools for software configuration management": ["git", "github", "gitlab", "bitbucket", "subversion", "svn",
                                                    "version control"],            # ESCO names GIT and Subversion
    "Apache Maven": ["maven"],
    "Apache Tomcat": ["tomcat"],
    "IBM WebSphere": ["websphere"],
    "Oracle WebLogic": ["weblogic"],
    "operating systems": ["linux", "ubuntu", "debian", "centos", "Red Hat", "redhat", "unix", "Windows",
                          "windows server", "macos", "mac os"],
    "administer ICT system": ["system administration", "systems administration", "sysadmin"],
    "perform backups": ["backups", "data backup"],
    "implement ICT recovery system": ["disaster recovery"],
    "embedded systems": ["arduino", "raspberry pi", "microcontroller", "microcontrollers"],
    "Internet of Things": ["iot"],
    "programmable logic controller": ["PLC"],
    "sensors": ["sensor"],
    "ICT networking hardware": ["networking", "computer networking", "computer networks", "network hardware", "routers",
                                "routing and switching", "LAN", "WAN", "network administration",
                                "network infrastructure", "structured cabling"],   # 'networking' as in the search box
    "ICT communications protocols": ["tcp ip", "network protocols", "communication protocols",
                                     "communications protocols", "osi model"],
    "maintain internet protocol configuration": ["ip addressing", "ip configuration", "subnetting", "ipconfig"],
    "Cisco": ["ccna", "ccnp", "packet tracer", "cisco packet tracer"],
    "concepts of telecommunications": ["telecommunications", "telecommunication"],
    "build networks": ["professional networking", "networking event", "networking events", "networking session",
                       "networking sessions"],                                      # professional contacts
    # security
    "cyber security": ["cybersecurity", "it security", "network security"],
    "penetration testing tool": ["penetration testing", "pen testing", "pentesting", "pentest", "ethical hacking",
                                 "metasploit", "burp suite", "nmap", "kali linux"],  # ESCO names Metasploit, Burp suite
    "computer forensics": ["digital forensics", "cyber forensics"],
    "ICT encryption": ["encryption", "cryptography"],
    "ICT security standards": ["iso 27001", "iso iec 27001", "nist"],
    "web application security threats": ["owasp", "sql injection", "xss", "cross site scripting"],
    "data protection": ["pdpa", "data privacy", "personal data protection"],        # PDPA: Malaysia's data protection act
    # testing
    "tools for ICT test automation": ["selenium", "test automation", "automated testing", "automation testing", "appium",
                                      "Cypress", "junit", "testng", "katalon"],     # ESCO names Selenium
    "execute software tests": ["software testing", "unit testing", "manual testing", "functional testing",
                               "integration testing", "test cases"],
    "quality assurance methodologies": ["quality assurance", "QA"],
    # office and creative software
    "use microsoft office": ["microsoft office", "ms office", "office 365", "microsoft 365"],
    "use spreadsheets software": ["excel", "microsoft excel", "ms excel", "spreadsheet", "spreadsheets",
                                  "google sheets", "pivot tables"],
    "use word processing software": ["microsoft word", "ms word", "word processing", "google docs"],
    "use presentation software": ["powerpoint", "power point", "microsoft powerpoint", "ms powerpoint", "google slides"],
    "Microsoft Access": ["ms access"],
    "Microsoft Visio": ["visio", "ms visio"],
    "use online tools to collaborate": ["microsoft teams", "ms teams", "google workspace", "g suite", "Slack", "trello",
                                        "google meet"],
    "have computer literacy": ["computer literacy", "computer literate", "it literacy", "digital literacy"],
    "use creative suite software": ["adobe creative suite", "adobe creative cloud", "photoshop", "adobe photoshop",
                                    "adobe illustrator", "indesign", "adobe indesign", "premiere pro", "adobe premiere",
                                    "after effects"],
    "operate 3D computer graphics software": ["3d modelling", "3d graphics"],
    "learning management systems": ["LMS", "moodle"],
    "SAP R3": ["sap r 3"],
    # methods and business
    "Agile development": ["Agile", "agile methodology", "agile methodologies", "agile software development", "scrum",
                          "agile scrum"],
    "project management": ["pmp", "managing projects"],
    "Prince2 project management": ["prince2", "prince 2"],
    "business process modelling": ["bpmn"],
    "systems development life-cycle": ["sdlc", "software development life cycle", "system development life cycle",
                                       "software development lifecycle", "system development lifecycle",
                                       "systems development lifecycle"],
    "analyse business requirements": ["requirements gathering", "requirements analysis", "requirement analysis",
                                      "requirements elicitation", "business requirements"],
    "customer relationship management": ["crm", "salesforce"],
    "marketing principles": ["marketing", "digital marketing", "social media marketing"],
    "manage budgets": ["budgeting", "budget management"],
    "human resource management": ["HRM", "human resources management"],
    "geographic information systems": ["gis", "arcgis", "qgis"],
    "continuous improvement philosophies": ["kaizen", "tqm", "total quality management", "continuous improvement"],
    "health and safety in the workplace": ["occupational safety and health", "workplace safety"],
    "coaching techniques": ["coaching", "mentoring"],
    # soft skills: resumes name them with nouns, ESCO with verbs
    "work in teams": ["teamwork", "team work", "team player", "work in a team", "work well in a team",
                      "work well in teams", "team oriented"],
    "communication": ["communication skills", "communication skill"],
    "manage time": ["time management", "manage my time"],
    "think critically": ["critical thinking", "critical thinker"],
    "solve problems": ["problem solving", "problem solver"],
    "think creatively": ["creative thinking", "creativity", "creative thinker"],
    "think analytically": ["analytical thinking", "analytical skills", "analytical skill", "analytical mind",
                           "analytical thinker"],
    "lead others": ["leadership", "leadership skills"],
    "lead a team": ["team leader", "team lead"],
    "manage a team": ["team management"],
    "make decisions": ["decision making", "decision maker"],
    "attend to detail": ["attention to detail", "detail oriented", "attentive to detail", "eye for detail"],
    "adapt to change": ["adaptability", "adaptable"],
    "work independently": ["independent worker", "ability to work independently"],
    "meet deadlines": ["deadline driven", "deadline oriented"],
    "cope with stress": ["stress management", "work under pressure", "perform under pressure", "handle pressure"],
    "listen actively": ["active listening", "active listener"],
    "address an audience": ["public speaking", "presentation skills"],
    "resolve conflicts": ["conflict resolution"],
    "negotiate compromises": ["negotiation", "negotiation skills"],
    "show initiative": ["self starter", "take initiative", "taking initiative", "took initiative"],
    "think proactively": ["proactive"],
    "demonstrate willingness to learn": ["willingness to learn", "willing to learn", "eager to learn", "keen to learn",
                                         "eagerness to learn", "fast learner", "quick learner"],
    "work in an organised manner": ["well organised", "highly organised", "organisational skills",
                                    "organisation skills", "organised person", "organised individual"],
    "think innovately": ["innovative thinking"],
    "cooperate with colleagues": ["collaboration", "collaborative"],
    "communicate with stakeholders": ["stakeholder communication", "stakeholder management"],
    # languages
    "English": ["english language", "muet", "ielts", "toefl", "bahasa inggeris"],   # MUET: Malaysian University English Test
    "interact verbally in English": ["spoken english", "english speaking", "verbal english", "oral english"],
    "write English": ["written english", "english writing"],
}


def other_names():
    """ALIASES plus the app's everyday names (app_helpers.EVERYDAY_NAMES: HTML, Linux, Windows, macOS, Excel,
    professional contacts), so the matcher and the search box know the same names. A name already in ALIASES keeps
    its rule there (Excel is also an ordinary verb, so ALIASES has it with a guard; "Windows" needs its capital)."""
    out = {lab: list(names) for lab, names in ALIASES.items()}
    for lab, text in EVERYDAY_NAMES.items():
        have = {n.lower() for n in out.get(lab, [])}
        out.setdefault(lab, []).extend(n for n in (p.strip() for p in text.split(",")) if n and n.lower() not in have)
    return out


# Phrases that contain a skill's name but are not that skill: they are read as one piece and suggest nothing.
NOT_SKILLS = ["data communication", "data communications", "mass communication", "mass communications", "work ethic"]

# Names that are also ordinary words or people's names. They count only when written as shown ("upper": in capitals,
# like R; "cap": with a capital letter, like Swift) and in a technical context: the Skills section, another technical
# skill on the same line, or a word such as "programming", "app" or "framework". Otherwise they are left unticked.
CONTEXT_WORDS = {"r": "upper", "less": "upper", "swift": "cap", "ruby": "cap", "eclipse": "cap", "jenkins": "cap",
                 "puppet": "cap", "groovy": "cap", "perl": "cap", "scala": "cap", "angular": "cap", "react": "cap",
                 "maven": "cap", "agile": "cap", "plc": "upper", "logic": None, "logging": None, "networking": None}
CASE_ONLY = {"sap": "upper"}                 # SAP in capitals; "sap" is an ordinary word
VERB_WORDS = {"excel", "react"}              # also verbs: "I excel at teamwork", "react to change"
COMPANY_WORDS = {"oracle", "cisco", "sap"}   # also companies: "intern at Oracle"

TECH_WORDS = {"programming", "program", "programs", "programmer", "language", "languages", "framework", "frameworks",
              "library", "libraries", "code", "coding", "coded", "script", "scripts", "scripting", "software", "app",
              "apps", "application", "applications", "api", "apis", "sdk", "ide", "database", "databases", "stack",
              "developer", "developers", "development", "developed", "developing", "backend", "frontend", "web",
              "mobile", "server", "cloud", "pipeline", "pipelines", "deployment", "deployed", "automation", "testing",
              "tools", "tool", "technologies", "technology", "data", "analysis", "analytics", "statistical", "model",
              "models", "build", "builds", "built", "css", "html", "ios", "android", "network", "networks", "routing",
              "router", "routers", "switch", "switches", "cisco", "ccna", "lan", "wan", "tcp", "ip", "hardware", "it",
              "ict", "computer", "computing", "system", "systems", "scrum", "sprint", "sprints", "kanban", "jira",
              "methodology", "methodologies"}
TECH_PREVIOUS = {"in", "using", "use", "used", "via"}    # "analysed survey data in R"

# What the words around a mention say about it, as sequences of words. A cue applies to the skills after it in the
# same clause, up to a word such as "but".
LEARN_CUES = [("interested", "in"), ("interest", "in"), ("keen", "on"), ("to", "learn"), ("currently", "learning"),
              ("am", "learning"), ("im", "learning"), ("now", "learning"), ("started", "learning"), ("learning", "to"),
              ("currently", "exploring")]
FUTURE_CUES = [("would", "like", "to"), ("hope", "to"), ("hoping", "to"), ("plan", "to"), ("planning", "to"),
               ("want", "to"), ("wants", "to"), ("wish", "to"), ("aim", "to"), ("aiming", "to"), ("intend", "to"),
               ("eager", "to"), ("keen", "to"), ("looking", "to"), ("aspire", "to"), ("willing", "to"),
               ("goal", "is", "to")]
LEARN_VERBS = {"learn", "study", "explore", "pick", "master", "try", "gain", "acquire", "get", "become", "begin", "start",
               "venture", "move", "transition", "pursue", "specialise", "delve", "dive"}   # "want to learn", not "to apply"
NOT_USED_CUES = [("no", "experience"), ("not", "familiar"), ("never", "used"), ("never", "worked"),
                 ("no", "knowledge"), ("not", "yet"), ("unfamiliar",), ("lack",), ("lacking",),
                 ("not", "used"), ("havent", "used"), ("hasnt", "used"), ("not", "worked"), ("havent", "worked"),
                 ("no", "prior", "experience")]          # "I have not used Docker yet", "haven't worked with Java"
CUE_STOPS = {"but", "however", "while", "whereas", "although", "though", "yet"}
VERB_NEXT = {"at", "in", "on", "as", "to", "when", "under", "academically", "both"}      # "excel at", "react to"
VERB_PREVIOUS = {"i", "we", "they", "you", "to", "will", "can", "could", "always", "who", "also", "really", "strive",
                 "aim"}
COMPANY_PREVIOUS = {"at"}
COMPANY_NEXT = {"corporation", "corp", "inc", "ltd", "limited", "sdn", "bhd", "berhad", "malaysia", "asia", "global",
                "international", "technologies", "services"}
COMPANY_SUFFIX = {"sdn", "bhd", "berhad", "ltd", "limited", "inc", "corporation", "corp", "plc", "llc", "gmbh"}
# "build networks" means professional contacts (app_helpers.EVERYDAY_NAMES): next to technical words it means computer
# networks, which is a different skill, so there it is not suggested; and its verb forms ("building networks") are not used.
SOCIAL_NAMES = {"build networks"}
DEGREE_CUES = [("bachelor",), ("bachelors",), ("degree", "in"), ("diploma",), ("bsc",), ("b.sc",), ("beng",),
               ("b.eng",), ("masters",), ("master", "of"), ("master", "in"), ("msc",), ("m.sc",), ("mba",), ("phd",),
               ("ph.d",), ("doctorate",), ("asasi",), ("matriculation",), ("stpm",), ("spm",), ("hons",),
               ("honours",), ("honors",), ("cgpa",), ("gpa",), ("major", "in"), ("majoring", "in"), ("minor", "in"),
               ("faculty", "of")]

# Resume headings and the sections they start (lower case, letters only, "&" read as "and").
_SECTIONS = {
    "skills": ["skills", "skill", "technical skills", "key skills", "core skills", "skills summary", "skill set",
               "skillset", "skills and tools", "tools", "tools and technologies", "technologies", "tech stack",
               "competencies", "core competencies", "technical competencies", "programming languages",
               "software skills", "computer skills", "it skills", "soft skills", "hard skills", "areas of expertise",
               "expertise", "technical proficiencies", "proficiencies", "strengths", "key strengths"],
    "coursework": ["coursework", "relevant coursework", "courses", "relevant courses", "modules", "relevant modules",
                   "subjects", "relevant subjects", "academic modules", "courses taken"],
    "projects": ["projects", "project", "academic projects", "personal projects", "university projects",
                 "final year project", "fyp", "project experience", "key projects", "selected projects", "portfolio"],
    "experience": ["experience", "work experience", "professional experience", "employment", "employment history",
                   "work history", "career history", "internship", "internships", "internship experience",
                   "industrial training", "practical training", "relevant experience", "job experience"],
    "education": ["education", "academic background", "academic qualifications", "qualifications",
                  "educational background", "education background", "academic history"],
    "certifications": ["certifications", "certification", "certificates", "licenses and certifications",
                       "licences and certifications", "courses and certifications", "training", "trainings",
                       "professional development", "online courses"],
    "languages": ["languages", "language", "language proficiency", "language skills"],
    "activities": ["activities", "extracurricular activities", "extra curricular activities", "co curricular activities",
                   "cocurricular activities", "leadership experience", "leadership and activities", "volunteering",
                   "volunteer experience", "achievements", "awards", "awards and achievements", "honours and awards",
                   "honors and awards", "publications", "involvement", "societies"],
    "interests": ["interests", "hobbies", "hobbies and interests", "interests and hobbies", "personal interests",
                  "areas of interest"],
    "summary": ["profile", "summary", "professional summary", "career summary", "about me", "objective",
                "career objective", "career objectives", "career goal", "career goals", "personal statement",
                "personal profile"],
    "references": ["references", "reference", "referees", "referee"],
    "personal": ["personal details", "personal information", "personal particulars", "contact", "contact details",
                 "contact information"],
}
HEADINGS = {h: key for key, names in _SECTIONS.items() for h in names}
STRICT_HEADINGS = {"leadership": "activities"}         # also a skill on a line of its own: a heading only in capitals
SKIPPED_SECTIONS = {"references", "personal"}          # referees' names and contact details: not read
SECTION_NAMES = {"top": "Top of your resume", "summary": "Profile", "skills": "Skills", "coursework": "Coursework",
                 "projects": "Projects", "experience": "Experience", "education": "Education",
                 "certifications": "Certifications", "languages": "Languages", "activities": "Activities",
                 "interests": "Interests", "text": "Your text"}

# Languages a resume may list that are not among the app's skills (only English is: the job ads come from Luxembourg).
OTHER_LANGUAGES = {"malay": "Malay", "melayu": "Malay", "bahasa melayu": "Malay", "bahasa malaysia": "Malay",
                   "mandarin": "Mandarin", "chinese": "Chinese", "cantonese": "Cantonese", "hokkien": "Hokkien",
                   "tamil": "Tamil", "arabic": "Arabic", "japanese": "Japanese", "korean": "Korean",
                   "french": "French", "german": "German", "luxembourgish": "Luxembourgish", "spanish": "Spanish",
                   "hindi": "Hindi", "indonesian": "Indonesian", "thai": "Thai", "iban": "Iban"}
LANGUAGE_WORDS = {"language", "languages", "fluent", "native", "proficient", "spoken", "written", "mother", "tongue"}

REASONS = ("removed", "learn", "not_used", "interest", "degree", "company", "unclear")   # order of preference

# ---------------------------------------------------------------- words
_TOKEN = re.compile(r"\.?[^\W_]+(?:[.&'’][^\W_]+)*[+#]*")
_SPELLING = (("isations", "izations"), ("isation", "ization"), ("ising", "izing"), ("ised", "ized"), ("ises", "izes"),
             ("ise", "ize"), ("ysing", "yzing"), ("ysed", "yzed"), ("yses", "yzes"), ("yse", "yze"))
_SPELLING_WORDS = {"modeling": "modelling", "modeled": "modelled", "color": "colour", "behavior": "behaviour",
                   "center": "centre", "catalog": "catalogue", "organizational": "organisational"}


def _spell(word):
    """American spellings in British form, as ESCO writes its skills: visualization -> visualisation."""
    if word in _SPELLING_WORDS:
        return _SPELLING_WORDS[word]
    for uk, us in _SPELLING:
        if word.endswith(us) and len(word) > len(us) + 2:
            return word[:-len(us)] + uk
    return word


def _norm(word):
    return _spell(word.lower().replace("'", "").replace("’", ""))


def _tokens(text):
    """[(normalised word, original word, start, end)]: whole words, keeping C++, C#, .NET, Node.js and R&D whole."""
    return [(_norm(m.group()), m.group(), m.start(), m.end()) for m in _TOKEN.finditer(text)]


def _words(text):
    return tuple(t[0] for t in _tokens(text))


# ---------------------------------------------------------------- verb forms of skills named by a verb
VERBS = {"address", "adjust", "administer", "advise", "analyse", "apply", "arrange", "assist", "assume", "attend",
         "brainstorm", "build", "circulate", "coach", "collaborate", "communicate", "contact", "control", "cooperate",
         "coordinate", "cope", "counsel", "create", "define", "delegate", "demonstrate", "deploy", "design", "detect",
         "develop", "ensure", "execute", "express", "gather", "guide", "handle", "identify", "implement", "improve",
         "inspect", "install", "instruct", "interact", "lead", "liaise", "listen", "maintain", "make", "manage", "meet",
         "monitor", "motivate", "negotiate", "normalise", "observe", "obtain", "operate", "optimise", "organise",
         "participate", "perform", "plan", "process", "promote", "provide", "report", "research", "resolve", "respect",
         "satisfy", "schedule", "seek", "show", "solve", "stay", "supervise", "support", "think", "track",
         "troubleshoot", "use", "work", "write", "adapt", "take"}
_IRREGULAR = {"lead": ["led", "leading", "leads"], "make": ["made", "making", "makes"],
              "build": ["built", "building", "builds"], "meet": ["met", "meeting", "meets"],
              "write": ["wrote", "written", "writing", "writes"], "think": ["thinking", "thinks"],
              "show": ["showed", "shown", "showing", "shows"], "take": ["took", "taken", "taking", "takes"],
              "seek": ["sought", "seeking", "seeks"], "control": ["controlled", "controlling", "controls"],
              "plan": ["planned", "planning", "plans"],
              "troubleshoot": ["troubleshot", "troubleshooted", "troubleshooting", "troubleshoots"]}
DETERMINERS = ("the", "a", "an", "my", "our", "their", "his", "her", "its", "all")


def _verb_forms(verb):
    if verb in _IRREGULAR:
        return _IRREGULAR[verb]
    if verb.endswith("e"):
        return [verb + "d", verb[:-1] + "ing", verb + "s"]
    if verb.endswith("y") and verb[-2:-1] not in "aeiou":
        return [verb[:-1] + "ied", verb + "ing", verb[:-1] + "ies"]
    return [verb + "ed", verb + "ing", verb + "s"]


def _variants(words, plural):
    """Other ways to write a skill's name: the plural or singular last word (names of 2 words or more), and, when the
    name starts with a verb, the verb's other forms with an optional word such as 'the' after it (managed the database)."""
    out = {words}
    if plural and len(words) > 1 and len(words[-1]) > 3:
        last = words[-1]
        if last.endswith("s") and not last.endswith(("ss", "us", "is", "ics")):
            out.add(words[:-1] + (last[:-1],))
        elif not last.endswith("s"):
            out.add(words[:-1] + (last + "s",))
    if words[0] in VERBS:
        for base in list(out):
            rest = base[1:]
            for v in [base[0]] + _verb_forms(base[0]):
                out.add((v,) + rest)
                if rest and rest[0] in DETERMINERS:
                    out.update((v, d) + rest[1:] for d in DETERMINERS)
                elif rest:
                    out.update((v, d) + rest for d in DETERMINERS)
    return out


# ---------------------------------------------------------------- the matcher
class SkillMatcher:
    """Finds the app's skills in resume text. Built once from the app's skill table; it holds no resume data."""

    def __init__(self, table):
        self.kind = dict(zip(table.label, table.kind))
        self.index = {}                       # first word -> [(words, label or None, rule)], longest first
        seen = set()

        def add(words, label, rule):
            if words and words not in seen:
                seen.add(words)
                self.index.setdefault(words[0], []).append((words, label, rule))

        names = [(lab, re.sub(r"\s*\([^)]*\)", "", lab).strip()) for lab in table.label]
        for lab, base in names:                                    # 1. the skills' own names
            for text in (lab, base):
                add(_words(text), lab, self._rule(text, own_name=True))
        aliases_by_label = other_names()
        unknown = sorted(set(aliases_by_label) - set(self.kind))
        assert not unknown, f"aliases for skills the app does not offer: {unknown}"
        for lab, aliases in aliases_by_label.items():              # 2. other names
            for text in aliases:
                add(_words(text), lab, self._rule(text, own_name=False))
        for text in NOT_SKILLS:
            add(_words(text), None, {})
        for lab, base in names:                                    # 3. other forms of the own names
            if lab in SOCIAL_NAMES:
                continue
            for text in (lab, base):
                rule = self._rule(text, own_name=True)
                for v in sorted(_variants(_words(text), plural=True)):
                    add(v, lab, rule)
        for lab, aliases in aliases_by_label.items():              # 4. other forms of verb phrases ("worked in a team")
            for text in aliases:
                if _words(text)[:1] and _words(text)[0] in VERBS:
                    for v in sorted(_variants(_words(text), plural=False)):
                        add(v, lab, self._rule(text, own_name=False))
        for entries in self.index.values():
            entries.sort(key=lambda e: -len(e[0]))

    @staticmethod
    def _rule(text, own_name):
        """How a name must be written and what it needs around it."""
        words = _tokens(text)
        rule = {}
        if len(words) == 1:
            w = words[0][0]
            if w in CONTEXT_WORDS:
                rule["context"] = True
                if CONTEXT_WORDS[w]:
                    rule["case"] = (CONTEXT_WORDS[w],)
            if w in CASE_ONLY:
                rule["case"] = (CASE_ONLY[w],)
            if w in VERB_WORDS:
                rule["verb"] = True
            if w in COMPANY_WORDS:
                rule["company"] = True
        if not own_name and any(ch.isupper() for ch in text):     # an alias written with capitals needs them
            rule["case"] = tuple("upper" if o.rstrip("s").isupper() else "cap" if o[:1].isupper() else None
                                 for _, o, _, _ in words)
        if own_name and text in SOCIAL_NAMES:
            rule["social"] = True
        return rule

    # ------------------------------------------------------------ one line
    def _scan(self, toks):
        """Longest names first, left to right: [(start, end, label or None, rule)]."""
        found, i = [], 0
        while i < len(toks):
            for words, label, rule in self.index.get(toks[i][0], ()):
                n = len(words)
                if tuple(t[0] for t in toks[i:i + n]) == words:
                    found.append((i, i + n, label, rule))
                    i += n
                    break
            else:
                i += 1
        return found

    def find_skills(self, doc):
        """{"skills": [suggestion], "other_languages": [names]} for a read resume (read_resume or text_lines).

        A suggestion: {"label", "status": "clear" (tick it) or "check" (leave it unticked), "reason" (None for clear;
        learn, not_used, interest, degree, company or unclear), "found" (the words in the resume), "where" (resume
        sections), "quote" (the clause it is in, shortened)}. Skills in the order of the app's kinds, then of the resume.
        """
        section = "top" if doc.get("source") != "text" else "text"
        mentions, other_languages = [], []
        for line in doc["lines"]:
            heading = _heading(line)
            if heading:
                section = heading
                continue
            line_section, body = section, line
            label_heading = _inline_heading(line)
            if label_heading:
                line_section, body = label_heading
            if line_section in SKIPPED_SECTIONS:
                continue
            clauses = [c for c in _CLAUSE_SPLIT.split(body) if c and c.strip()]
            line_found = []
            for clause in clauses:
                toks = _tokens(clause)
                words = tuple(t[0] for t in toks)
                for i, j, label, rule in self._scan(toks):
                    if label is not None:
                        line_found.append({"clause": clause, "toks": toks, "words": words, "i": i, "j": j,
                                           "label": label, "rule": rule})
                if line_section == "languages" or LANGUAGE_WORDS & set(words):
                    for k, w in enumerate(words):
                        two = " ".join(words[k:k + 2])
                        name = OTHER_LANGUAGES.get(two) or OTHER_LANGUAGES.get(w)
                        if name and name not in other_languages:
                            other_languages.append(name)
            line_words = {w for m in line_found for w in m["words"]}
            for m in line_found:
                verdict = self._judge(m, line_section, line_found, line_words)
                if verdict is not None:
                    status, reason = verdict
                    s, e = m["toks"][m["i"]][2], m["toks"][m["j"] - 1][3]
                    mentions.append({"label": m["label"], "status": status, "reason": reason,
                                     "found": m["clause"][s:e], "where": SECTION_NAMES.get(line_section, ""),
                                     "quote": _quote(m["clause"], s, e)})
        return {"skills": self._suggestions(mentions), "other_languages": other_languages}

    def _judge(self, m, section, line_found, line_words):
        """("clear", None), ("check", reason), or None when the words are not the skill at all."""
        rule, toks, i, j, words = m["rule"], m["toks"], m["i"], m["j"], m["words"]
        prev = words[i - 1] if i else ""
        nxt = words[j] if j < len(words) else ""
        case = rule.get("case")
        if case:
            for (_, orig, _, _), mode in zip(toks[i:j], case):
                letters = [ch for ch in orig if ch.isalpha()]
                if mode == "upper" and not all(ch.isupper() for ch in "".join(letters).rstrip("s")):
                    return None
                if mode == "cap" and not (letters and letters[0].isupper()):
                    return None
        if rule.get("verb") and (nxt in VERB_NEXT or prev in VERB_PREVIOUS):
            return None
        reasons = []
        if _after_cue(words, i, LEARN_CUES) or _after_future_cue(words, i):
            reasons.append("learn")
        if _after_cue(words, i, NOT_USED_CUES):
            reasons.append("not_used")
        if section == "interests":
            reasons.append("interest")
        if _has_cue(words, DEGREE_CUES) or (words[:2] == ("foundation", "in")):
            reasons.append("degree")
        if (rule.get("company") and (prev in COMPANY_PREVIOUS or nxt in COMPANY_NEXT)) or COMPANY_SUFFIX & set(words[j:j + 3]):
            reasons.append("company")                 # "intern at Oracle", "ABC Marketing Sdn Bhd"
        technical = any(o is not m and self.kind.get(o["label"]) == "Technical" and not o["rule"].get("context")
                        for o in line_found)
        if rule.get("social") and (technical or TECH_WORDS & line_words):
            return None
        if rule.get("context"):
            if section == "top":
                return None                       # a name or an address at the top of the resume, not a skill
            if not (section == "skills" or technical or TECH_WORDS & line_words or prev in TECH_PREVIOUS):
                reasons.append("unclear")
        if reasons:
            return "check", min(reasons, key=REASONS.index)
        return "clear", None

    def _suggestions(self, mentions):
        by = {}
        for m in mentions:
            by.setdefault(m["label"], []).append(m)
        out = []
        for label, ms in by.items():
            clear = [m for m in ms if m["status"] == "clear"]
            best = clear[0] if clear else min(ms, key=lambda m: REASONS.index(m["reason"]))
            # "names": every way the resume named the skill in the mentions behind its status (Power BI and Tableau
            # for business intelligence), so the app can say which tools the student named (15 Dec 2026). Display
            # only: which skills are found, and whether they are ticked, do not depend on it.
            names = list(dict.fromkeys(m["found"] for m in (clear or ms)))
            out.append({"label": label, "status": best["status"], "reason": best["reason"], "found": best["found"],
                        "where": list(dict.fromkeys(m["where"] for m in ms if m["where"])), "quote": best["quote"],
                        "names": names})
        order = ["Technical", "Business & domain", "Soft skills", "Languages"]
        rank = {s["label"]: k for k, s in enumerate(out)}
        return sorted(out, key=lambda s: (order.index(self.kind[s["label"]]) if self.kind.get(s["label"]) in order
                                          else len(order), rank[s["label"]]))


_CLAUSE_SPLIT = re.compile(r"(?<=[.!?;])\s+|\s*[•▪●◦‣∙■□➢➤►✓✔]\s*|\s+[–—|]\s+|\s+-\s+|:\s+|\s{3,}")
_INLINE = re.compile(r"^\s*[-•*▪●◦‣∙■➢➤►]?\s*([A-Za-z][A-Za-z &/-]{1,40}?)\s*:\s*(\S.*)$")


def _heading_key(text):
    t = re.sub(r"[^a-z ]", " ", text.lower().replace("&", " and "))
    return " ".join(t.split())


def _heading(line):
    """The section a heading line starts ('SKILLS', 'Work Experience', 'Hobbies & Interests:'), or None."""
    key = _heading_key(line)
    if not key or len(key.split()) > 6:
        return None
    if key in HEADINGS:
        return HEADINGS[key]
    if key in STRICT_HEADINGS and (line.strip().isupper() or line.strip().endswith(":")):
        return STRICT_HEADINGS[key]
    first = key.split(" and ")[0]
    if " and " in key and first in HEADINGS:
        return HEADINGS[first]
    return None


def _inline_heading(line):
    """('languages', 'English, Malay') for a line such as 'Languages: English, Malay', or None."""
    m = _INLINE.match(line)
    if not m:
        return None
    key = _heading_key(m.group(1))
    section = HEADINGS.get(key) or (HEADINGS.get(key.split(" and ")[0]) if " and " in key else None)
    return (section, m.group(2)) if section else None


def _cue_spans(words, cues):
    spans = []
    for cue in cues:
        n = len(cue)
        for k in range(len(words) - n + 1):
            if words[k:k + n] == cue:
                spans.append((k, k + n))
    return spans


def _has_cue(words, cues):
    return bool(_cue_spans(words, cues))


def _after_cue(words, i, cues, spans=None):
    for start, end in (spans if spans is not None else _cue_spans(words, cues)):
        if end <= i and not CUE_STOPS & set(words[end:i]):
            return True
    return False


def _after_future_cue(words, i):
    """'want to learn Python', 'hope to explore Docker' (but not 'looking to apply my Python skills')."""
    spans = [(s, e) for s, e in _cue_spans(words, FUTURE_CUES) if e < len(words) and words[e] in LEARN_VERBS]
    return _after_cue(words, i, None, spans)


def _quote(text, start, end, width=110):
    """The clause around a mention, shortened to about `width` characters at word boundaries."""
    if len(text) > width:
        mid = (start + end) // 2
        left = max(0, min(mid - width // 2, len(text) - width))
        right = left + width
        piece = text[left:right]
        if left > 0:
            sp = piece.find(" ")
            piece = "…" + (piece[sp + 1:] if 0 <= sp < 20 else piece)
        if right < len(text):
            sp = piece.rfind(" ")
            piece = (piece[:sp] if sp > len(piece) - 20 else piece) + "…"
        text = piece
    return " ".join(text.split())


def find_skills(doc, matcher):
    """Shorthand for matcher.find_skills(doc)."""
    return matcher.find_skills(doc)
