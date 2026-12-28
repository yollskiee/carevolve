"""Other names for the app's skills, context cues and resume section headings."""
from carevolve.domain.skill_names import EVERYDAY_NAMES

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
