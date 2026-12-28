"""Skill taxonomy for IT vacancies (Phase 4, step 3).

Every ESCO skill gets:
  skill_type  noise | language | soft | broad | technical | business & domain
  group       a finer group (for technical skills these are the building blocks of specialisations)
  rule        how the type was decided, so each decision can be checked

Order of decisions (first match wins):
  1. manual review  : hand-checked overrides (NOISE, BROAD, FORCE)
  2. ESCO language  : skill is in ESCO's Language collection
  3. ESCO structure : ESCO hierarchy / reuse level (transversal -> soft, ICT knowledge -> technical, ...)
  4. keywords       : technical keywords in the skill name (catches ICT tools ESCO files elsewhere)
  5. otherwise      : business & domain
Then technical skills are placed in one TECH_GROUP by keywords (first match wins).
"""
import re

import pandas as pd

# ---------------------------------------------------------------- 1. manual review
# Probable text-matching errors: ESCO skills ADEM's software matched to the wrong word in IT ads.
# Checked by hand against the ESCO description and how implausible the skill is for an IT job.
NOISE = {
    "electrical machines": "likely matched 'machine' (e.g. virtual machine)",
    "keep company": "likely matched 'company'",
    "dies": "likely a word fragment, not the tooling skill",
    "periodisation": "likely matched 'period'",
    "security panels": "likely matched 'security'",
    "design buildings": "likely matched 'build' (software builds)",
    "conduct cleaning tasks": "likely matched 'cleaning' (data cleaning)",
    "in-circuit test": "likely matched 'test'",
    "alter management": "unclear label, likely a mistranslation of 'change management'",
    "crafting": "likely matched 'craft' (software craftsmanship)",
    "precious metals": "unrelated to IT work",
    "monitor operations in the leather industry": "unrelated to IT work",
    "translate soundtrack": "unrelated to IT work",
    "provide directions to guests": "unrelated to IT work",
    "monitor swimming-pool infrastructure": "unrelated to IT work",
    "Source (digital game creation systems)": "likely matched 'source' (source code)",
    "linguistics__": "malformed label",
    "supervise court hearings": "unrelated to IT work",
    "assign homework": "unrelated to IT work",
    "betting": "unrelated to IT work",
    "fingerspelling": "unrelated to IT work",
    "dressmaking": "unrelated to IT work",
    "sporting events": "unrelated to IT work",
    "monitor artistic activities": "unrelated to IT work",
    "climbing equipment": "unrelated to IT work",
    "maintain cores": "likely matched 'core'",
    "maintain core parts": "likely matched 'core'",
    "international regulations for preventing collisions at sea": "unrelated to IT work",
    "judge performances": "likely matched 'performance'",
    "organise supporters": "likely matched 'support'",
    "communication disorders": "likely matched 'communication'",
    "portfolio management in textile manufacturing": "likely matched 'portfolio'",
    "monitor performers": "likely matched 'performance'/'monitor'",
    "entertain people": "unrelated to IT work",
    "research passenger needs": "unrelated to IT work",
    "train planning": "likely matched 'train' (training)",
    "manufacturing of tools": "likely matched 'tools'",
    "authenticate documents": "likely matched 'authentication'",
    "cinematography": "unrelated to IT work",
    "unload equipment": "unrelated to IT work",
    "secure goods ": "likely matched 'secure'",
    "receive goods": "unrelated to IT work",
    "vehicle cargo capacity": "likely matched 'capacity'",
    "monitor programming": "likely matched 'programming' (broadcast programming)",
    "perform warehousing operations": "likely matched 'warehouse' (data warehouse)",
    "politics": "likely matched 'politique' (French for policy)",
    "history": "likely matched 'history' (version history)",
    "ecosystems": "likely matched 'ecosystem' (technology ecosystem)",
    "international development": "likely matched 'development' (software development)",
    "tuning techniques": "musical-instrument tuning; likely matched 'performance tuning'",
    "create model": "ESCO meaning is making physical models; IT meaning unclear",
    # found when reviewing every skill that passes the Step 4 rare-skill limit
    "architecture regulations": "likely matched 'architecture' (software architecture)",
    "scaffolding components": "likely matched 'scaffolding' (code scaffolding)",
    "electric generators": "likely matched 'generator'",
    "engine components": "likely matched 'engine' (search or game engine)",
    "transportation engineering": "likely matched 'transport' (transport layer, logistics)",
    "acoustics": "unrelated to IT work",
    "correctional procedures": "likely matched 'correction'",
    "learning difficulties": "unrelated to IT work",
    "philosophy": "likely matched 'philosophy' (company philosophy)",
    "philosophical schools of thought": "likely matched 'philosophy' (company philosophy)",
    "collection management": "likely matched 'collection' (data collection)",
    "job market offers": "likely matched 'job offer' (boilerplate text of the ad)",
    "journalism": "unrelated to IT work",
    "photography": "unrelated to IT work",
    "outplacement": "likely matched 'placement'",
    "machinery products": "likely matched 'products'",
    "pack goods": "likely matched 'package'",
    "sugar, chocolate and sugar confectionery products": "unrelated to IT work",
}

# Sector-rule exceptions: ESCO files these under an unrelated sector, but they are real work in IT ads.
SECTOR_EXEMPT = {"assist customers", "assess customers", "assist in fund management", "learning technologies",
                 "Order products", "alarm systems", "manage alarm system"}

# Too general to say anything useful about a job or to recommend (mentioned in many IT ads).
BROAD = {
    "computer technology", "computer science", "computer programming", "computer engineering",
    "plan", "consultation", "economics", "project commissioning", "database", "business knowledge",
    "use technical documentation", "process data", "mathematics", "electronics", "energy",
    "modern languages", "emergent technologies", "characteristics of services", "characteristics of products",
    "product comprehension", "process applications", "application process", "office software",
}

# Hand corrections where ESCO's structure gives the wrong type for an IT job: skill -> (type, group)
FORCE = {
    "ML (computer programming)": ("technical", "Data & AI"),   # in IT ads 'ML' almost always means machine learning
    "R": ("technical", "Data & AI"),
    "statistics": ("technical", "Data & AI"),
    "GDPR": ("technical", "Cybersecurity"),
    "data protection": ("technical", "Cybersecurity"),
    "observe confidentiality": ("soft", "professional conduct"),
    "respect confidentiality obligations": ("soft", "professional conduct"),
    "use microsoft office": ("technical", "Office software"),
    "troubleshoot": ("technical", "Infrastructure & systems"),
    "algorithms": ("technical", "Programming & software engineering"),
    "Agile project management": ("technical", "Project & process methods"),
    "ICT project management methodologies": ("technical", "Project & process methods"),
    "project management": ("technical", "Project & process methods"),
    "perform project management": ("technical", "Project & process methods"),
    "business analysis": ("business & domain", "Business analysis & management"),
    "perform business analysis": ("business & domain", "Business analysis & management"),
    "C\\+\\+": ("technical", "Programming & software engineering"),     # ESCO stores the name as C\+\+
    "manage securities": ("technical", "Cybersecurity"),   # behaves like a security skill, see RELABEL
    "manage budgets": ("business & domain", "Finance & banking"),
    "manage accounts": ("business & domain", "Finance & banking"),
    "write specifications": ("business & domain", "Business analysis & management"),
    "define technical requirements": ("business & domain", "Business analysis & management"),
    "analyse business requirements": ("business & domain", "Business analysis & management"),
    "provide technical expertise": ("business & domain", "Business analysis & management"),
    "improve business processes": ("business & domain", "Business analysis & management"),
    "manage processes": ("business & domain", "Business analysis & management"),
    "design process": ("business & domain", "Business analysis & management"),
    "develop new products": ("business & domain", "Business analysis & management"),
    "control production": ("business & domain", "Business analysis & management"),
    "perform clerical duties": ("business & domain", "Business analysis & management"),
    "handle incidents": ("technical", "Infrastructure & systems"),
    "root cause analysis": ("technical", "Infrastructure & systems"),
    "detect bottlenecks": ("technical", "Infrastructure & systems"),
    "decommissioning": ("technical", "Infrastructure & systems"),
    "natural language processing": ("technical", "Data & AI"),   # ESCO files it under linguistics
    "build trust": ("soft", "communication, collaboration and creativity"),
    "Oracle Warehouse Builder": ("technical", "Databases"),
    "SAP Data Services": ("technical", "ERP & business software"),
}

# Probable over-matches: a niche tool name given to any mention of the vendor. Shown under a general
# label so students are not told to learn a niche (and discontinued) product. skill -> (label, note)
RELABEL = {
    "Oracle Warehouse Builder": ("Oracle (general)", "in 13% of IT ads, far too many for this niche ETL tool; "
                                                     "likely any mention of 'Oracle'"),
    "SAP Data Services": ("SAP (general)", "in 9% of IT ads, far too many for this niche SAP module; "
                                           "likely any mention of 'SAP'"),
    "manage securities": ("manage security", "ESCO meaning is financial securities, but in IT ads it behaves like a "
                                             "security skill (27% also list 'security threats', 2% 'financial markets'); "
                                             "likely 'manage security' matched to the wrong ESCO skill"),
}

LUXEMBOURG_LANGUAGES = {"French", "German", "Luxembourgish"}

# ESCO branches that belong to unrelated sectors. A sector- or occupation-specific skill from one of
# these branches in an IT ad is almost always a text-matching error (e.g. 'monitor swimming-pool
# infrastructure'). Applied only after the technical checks, so real ICT skills are never caught.
OFF_DOMAIN = {
    "assisting and caring", "handling and moving", "arts and humanities", "health and welfare", "services",
    "agriculture, forestry, fisheries and veterinary", "education", "working with machinery and specialised equipment",
    "constructing", "physical and manual skills and competences",
}

# ---------------------------------------------------------------- 4. technical keywords
TECH_WORDS = re.compile(
    r"\b(ICT|software|program|programming|computer|database|SQL|data|cloud|web|network|cyber|security"
    r"|digital|online|internet|server|Linux|Unix|Windows|Java|Python|JavaScript|SAP|Oracle|Microsoft"
    r"|algorithm|encryption|virtualisation|DevOps|IT)\b", re.I)

# ---------------------------------------------------------------- technical groups (first match wins)
TECH_GROUPS = [
    ("Data & AI", r"machine learning|artificial intelligence|deep learning|neural network|natural language processing"
                  r"|computer vision|predictive model|data mining|statistic|data analytic|data analysis|analyse big data"
                  r"|big data|unstructured data|Hadoop|Spark|business intelligence|data warehouse|online analytical"
                  r"|extraction, transformation and loading|SQL Server Integration Services|Informatica|DataStage"
                  r"|Pentaho|Data Integrator|SAP Data Services|Oracle Warehouse Builder|MATLAB|SAS language|^R$"
                  r"|visual presentation of data|visual data|data cleansing|normalise data|data quality|data scien"
                  r"|quantitative data|data processing|inspect data|gather data|MDX|SPARQL|machine translation"),
    ("Mobile development", r"Android|iOS|Swift|Objective-C|Kotlin|mobile"),
    ("Cybersecurity", r"cyber|security|encryption|attack vector|firewall|penetration|ISO/IEC 27001|data protection"
                      r"|GDPR|confidentiality|ICT safety|identity and access|authentication|forensic|Nessus|Wireshark|closed-circuit"),
    ("Cloud & DevOps", r"DevOps|cloud|Docker|Kubernetes|Jenkins|Ansible|Puppet|Chef|Maven|Gradle|\bGit\b|GitLab"
                       r"|continuous integration|configuration management|software release|virtualisation|Terraform"
                       r"|solution deployment|deploy|distributed computing"),
    ("Web & front-end", r"JavaScript|TypeScript|Angular|React|Vue|jQuery|AJAX|HTML|CSS|style sheet|markup language"
                        r"|PHP|web|World Wide Web|WordPress|Drupal|Joomla|user experience|user interface|search engine optim"
                        r"|^LESS$|Sass|information architecture|human-computer interaction|prototyp|digital marketing"),
    ("Databases", r"SQL|database|MySQL|PostgreSQL|Oracle|NoSQL|MongoDB|DB2|Teradata|data model|data storage"
                  r"|query language|manage data|ICT data architecture"),
    ("Networking & telecom", r"network|Cisco|telecom|internet protocol|transmission|routing|TCP|ICT communications protocol"
                             r"|ground segment|signal processing"),
    ("Testing & quality", r"test|quality assurance|Selenium"),
    ("ERP & business software", r"^SAP|ABAP|ERP|enterprise resource|customer relationship management software|Dynamics"
                                r"|Salesforce|SharePoint|learning management system"),
    ("Project & process methods", r"Agile|Scrum|Kanban|Prince2|project management|Lean|ITIL|business process model"
                                  r"|control objectives for information|systems development life-cycle|change management"),
    ("Office software", r"microsoft office|spreadsheet|word processing|presentation software|Microsoft Access|office software"
                        r"|personal organization software|creative suite|digital documents|online tools|Visio|Photoshop|computer literacy"
                        r"|digitise documents|digital communication"),
    ("Infrastructure & systems", r"operating system|Linux|Unix|Windows|administer ICT system|system integration"
                                 r"|recovery system|directory|LDAP|hardware|migration|install software|system performance"
                                 r"|logging|observe logs|Tomcat|WebLogic|Jboss|server|monitor system|deploy ICT|firmware|computer equipment"
                                 r"|ICT infrastructure|backup|support ICT system users|ICT system problems"),
    ("Hardware & embedded", r"embedded|integrated circuit|electronic|automation technology|control system|Internet of Things"
                            r"|robotics|sensor|control engineering|industrial software|microprocessor|printed circuit"),
    ("Programming & software engineering", r"Java|Python|C\\?\+\\?\+|C#|LINQ|VBScript|Unity|blockchain|\.NET|Ruby|Perl|Scala|Groovy|COBOL|Go \(|Rust|programming"
                                           r"|algorithm|integrated development environment|Eclipse|Visual Studio|unified modelling"
                                           r"|object-oriented|design principles|architectural design|service-oriented|reverse engineering"
                                           r"|ICT system programming|software"),
]
_TECH_GROUPS = [(g, re.compile(p, re.I)) for g, p in TECH_GROUPS]

BUSINESS_GROUPS = [
    ("Finance & banking", r"financ|securit|fund|accounting|stock market|valuta|bank|leasing|credit|portfolio|risk financing"
                          r"|reporting standards|investment|insurance|budget|cost"),
    ("Business analysis & management", r"business|process|strateg|requirement|key performance|risk|audit|manage|organisational"
                                       r"|knowledge management|contract|procurement|supply chain|logistics"),
    ("Sales, marketing & customers", r"sales|market|customer|client|brand|product"),
    ("Law & compliance", r"law|legal|regulation|legislation|patent|trademark|compliance|policy"),
]
_BUSINESS_GROUPS = [(g, re.compile(p, re.I)) for g, p in BUSINESS_GROUPS]


def tech_group(skill):
    for g, rx in _TECH_GROUPS:
        if rx.search(skill):
            return g
    return "Other technical"


def business_group(skill):
    for g, rx in _BUSINESS_GROUPS:
        if rx.search(skill):
            return g
    return "Other domain knowledge"


def classify(row):
    """row: one skill with ESCO fields (skill, collections, reuse_level, esco_root, esco_level1, esco_path)."""
    s = row["skill"]
    path = str(row.get("esco_path", "")).lower()
    reuse = str(row.get("reuse_level", "")).lower()
    if s in NOISE:
        return "noise", "probable text-matching error", "manual review"
    if s in FORCE:
        t, g = FORCE[s]
        return t, g, "manual review"
    if s in BROAD:
        return "broad", "too general", "manual review"
    if "language" in str(row.get("collections", "")).lower() or path.endswith("languages") or " > languages" in path:
        g = ("Luxembourg language" if any(l in s for l in LUXEMBOURG_LANGUAGES)
             else "English" if "English" in s else "Other language")
        return "language", g, "ESCO language collection"
    if ("transversal" in reuse or path.startswith("transversal")) and row.get("esco_level1") == "working with computers":
        return "technical", tech_group(s), "ESCO digital (working with computers)"
    if "transversal" in reuse or path.startswith("transversal"):
        return "soft", (row.get("esco_level1") or "transversal"), "ESCO transversal skill"
    if "information and communication technologies" in path or "working with computers" in path:
        return "technical", tech_group(s), "ESCO ICT branch"
    if TECH_WORDS.search(s) or tech_group(s) != "Other technical":
        return "technical", tech_group(s), "technical keyword"
    if path.startswith("attitudes and values"):
        return "soft", "attitudes and values", "ESCO attitudes and values"
    if (s not in SECTOR_EXEMPT and row.get("esco_level1") in OFF_DOMAIN and ("sector specific" in reuse or "occupation specific" in reuse)):
        return "noise", "skill of an unrelated sector", "ESCO: specific to an unrelated sector"
    if any(k in path for k in ("communication, collaboration and creativity", "personal skills",
                               "management skills", "self-management", "thinking", "social and communication")):
        return "soft", (row.get("esco_level1") or "personal"), "ESCO personal/social branch"
    return "business & domain", business_group(s), "otherwise"


def build_taxonomy(skills: pd.DataFrame) -> pd.DataFrame:
    """skills: one row per skill with the ESCO columns. Adds skill_type, group, rule and student flags."""
    out = skills.copy()
    out[["skill_type", "group", "rule"]] = out.apply(lambda r: pd.Series(classify(r)), axis=1)
    out["label"] = out.skill.str.replace("\\+", "+", regex=False).str.strip("_ ")   # readable name (C\+\+ -> C++)
    out["note"] = out.skill.map(NOISE).fillna("")
    for sk, (label, note) in RELABEL.items():
        out.loc[out.skill == sk, ["label", "note"]] = [label, note]
    out["luxembourg_only"] = out.group.eq("Luxembourg language")
    # Shown to Malaysian students in the prototype: no noise, no too-general skills, no Luxembourg/other languages.
    out["show_to_students"] = ~out.skill_type.isin(["noise", "broad"]) & ~(
        (out.skill_type == "language") & (out.group != "English"))
    return out
