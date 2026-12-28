"""Names of everything kept in the student's session (st.session_state)."""

PICKER_KEY = "picker"        # the "Your skills" box: type to add a skill, x to remove one

STUDIO_KEY = "studio"        # the skill studio sends {"skills": [...], "seq": n}

SEQ_KEY = "_studio_seq"      # the newest studio change already applied

SKILLS_KEY = "skills"

PLAN_KEY = "plan"            # {career: [skill labels]} saved to learn

FLASH_KEY = "_flash"         # a short confirmation shown once, after the action

GAP_LAST_KEY = "_gap_last"   # the career last viewed on My skill gaps (kept when moving between screens)

IMPORTED_KEY = "_resume_imported"   # skills added from a resume in this session

DECLINED_KEY = "_resume_declined"   # of those found in a resume: unticked by the student, or removed after importing

FILES_KEY = "_resume_files"         # SHA-256 fingerprints of the resume files imported (recognises a file uploaded again)

MODE_KEY = "_skills_mode"           # My skills: "Select skills" or "Upload resume", kept when moving between screens

TOOLS_KEY = "_skill_tools"          # {skill label: [tools the student's resume named for it]}, e.g. Excel (display only)

DONE_KEY = "_plan_done"             # {"career::label"}: saved skills whose practice task the student marked done

RESULTS_KEY = "_results"            # this session's engine answers, by skill set (see result_for)

CONFIRM_KEY = "_confirm"            # an action that would throw work away, waiting for the student's answer

GO_KEY = "_go"                      # a screen to open after an action (a button's callback cannot switch screens)

PAGE_KEY = "_page"                  # the screen of the last run: where a button pressed now was pressed

LINK_KEY = "_example_link"          # the ?example=... link already handled in this session (applied, asked or cancelled)

EXAMPLE_ON_HOME = "Data science student"   # "Try an example" on the homepage
WHATIF_KEY = "_whatif"      # the "What if I learn this skill?" result (whatif.py)
