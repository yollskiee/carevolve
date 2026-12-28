# UI review (26 December 2026)

Screens checked at 1440 px, My careers and Home also at 390 px, with the data-science example. All eight findings
below have since been addressed on this branch; the verdict describes the app before the changes. The app has not been
tested with real students.

## Verdict

- **AI slop?** Mostly not. The data is real, the limits are stated, the style is consistent. Three things look
  generic: the 25-second laptop film with glowing lines, the glass 3D icons by each heading, and the italic
  "next step." headline accent.
- **Bloated?** Yes, on My careers and About.
- **UX focused?** The three-step flow is good. The results screen then makes the student work to understand it.
- **Colour?** Dark green, lime and off-white work together, and purple for projections is a useful distinction.
  The grey caption text fails accessibility.

## Findings, most important first

| # | Finding | What was done |
|---|---|---|
| 1 | A card is titled "Data Scientist / Machine Learning Engineer" but its 78% belongs to "Software Developer role". Students will read it as 78% data scientist. | The percentage sits with its role; the career is under it, labelled as the closest in that role |
| 2 | Caption text is 2.65:1 contrast; WCAG AA needs 4.5:1. It carries real information (ad counts, trend summary). | Captions use the darker colour token at full opacity |
| 3 | My careers has cards, skill comparison, career explorer, more details, full comparison and a help panel. Two of these compare the same skills. | The two comparisons are one closed section |
| 4 | Four stat tiles on My skill gaps (7, 15, 7, 0) repeat what the list shows. | The tiles are one sentence |
| 5 | On mobile the navigation is only a "»" symbol. | The button now says Menu |
| 6 | The film fills the first screen under the buttons. | The film is replaced by the example student's real best fit (its own commit, so it can be reverted) |
| 7 | About is very long and mixes student information with research results. | Limits and privacy come first; results and references sit under "For examiners" |
| 8 | Jobs beyond IT suggests Economists and Biologists to a data science student. Correct by the data, odd to read. | Removed from the main menu; still linked from Home and My skill gaps |

## Are the categories relevant?

| Grouping | Assessment |
|---|---|
| Skill filters (Technical, Business, Soft, Languages) | Clear. The extra "Area" list is useful for 436 skills |
| 7 broad roles | Too uneven: Software Developer holds over half the ads and covers data science |
| 17 careers | Some names say little ("Software & Data Specialist", role "IT Support and Expertise") |
| Malaysian job group | Coarse: a data scientist shows as "Systems analysts". Keep it in details |

Renaming a career changes text the thesis may quote. Agree the names first.
