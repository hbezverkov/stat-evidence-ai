# OpenStax permission inquiry (draft, not sent)

**Status: draft. Not sent. OpenStax has not been contacted.** Prepared on 2026-12-15 at the product owner's request, point 8 of the M2 closure verification (D-109). Only the product owner decides whether to send it, and sends it.

**Sources of this draft.** The project's own records, namely [sources](../.claude/skills/statistical-evidence/references/sources.md), [licensing](licensing.md), D-02 of the [decision log](decision-log.md) and finding F-04 of the [v0.1.0 validation](validation/v0.1.0-validation.md); and the [legal code of CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode.en), read on 2026-12-15. **No OpenStax page was opened** for this draft, as the skill has required since v0.2.0 (SE-04). What only an OpenStax page can confirm is marked *to confirm*. Nothing here is legal advice.

## The books

| | Book 1 | Book 2 |
|---|---|---|
| Title, as recorded | *Introductory Business Statistics 2e* | *Introductory Statistics 2e* |
| Authors, as recorded | Holmes, Illowsky and Dean | Illowsky and Dean |
| Edition | Second edition ("2e"). *To confirm:* the publication date, ISBN and any later revision | As book 1 |
| Link recorded | [Preface](https://openstax.org/books/introductory-business-statistics-2e/pages/preface) | [Preface](https://openstax.org/books/introductory-statistics-2e/pages/preface) |
| Use today | A link for human readers in `sources.md` | A link for human readers in `sources.md`, with one line on which chapters cover descriptive statistics, intervals and tests |

## The license and the restriction

- **License, as recorded:** Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0), for both books.
- **Restriction, as recorded in this repository:** the books' preface says that they may not be ingested into large language models or generative AI offerings without OpenStax's prior written permission. *To confirm:* the exact wording, which a person should copy from the preface before sending; this draft relies on the repository's summary of it.
- **What the license grants** (section 2(a)(1)): reproducing and sharing the material, and producing and sharing adapted material, "for NonCommercial purposes only". NonCommercial means not primarily intended for or directed towards commercial advantage or monetary compensation (section 1). The licensor otherwise reserves the right to collect royalties, including for commercial uses (section 2(b)(3)).
- **What the license does not address:** linking to a work or citing it, and any use by machine learning or AI. Section 8(a) says that the license does not restrict uses that are lawful without permission. So the AI restriction comes from OpenStax's statement in the preface, not from the license.

## Attribution required when material is shared

Section 3(a)(1), where OpenStax supplied the information:

- Identify the creators.
- Keep the copyright notice.
- Keep the notices referring to the license and to the disclaimer of warranties.
- Give a link to the material where reasonably practicable.
- Say whether the material was modified, and keep earlier indications of modification.
- Say that the material is licensed under CC BY-NC-SA 4.0, with the license's text or link.

Section 3(a)(2) allows any reasonable manner suited to the medium, such as a link to a page that holds this information. Section 3(a)(3) requires removing it if the licensor asks. *To confirm:* whether OpenStax asks for a particular form of attribution.

## Uses, and whether permission appears necessary

The project's intent is the first two rows: references for people, and possibly letting the assistant open a cited section. The other rows are listed so that the decision covers them, not because they are planned.

| Use | Kind | What the license allows | Additional permission appears necessary? |
|---|---|---|---|
| Linking to the books, and citing title, authors, edition, chapter and section numbers and titles, for human readers. Done today | Citation | Not addressed by the license | Probably not; ask OpenStax to confirm, and for its preferred attribution |
| Claude opens a cited section on a user's request, to check that it fits the method and to point the user to it, without storing or quoting it | Retrieval by a generative AI | Not addressed by the license | **Yes**: the preface's restriction asks for prior written permission |
| Short quotations in the project's documents or in the skill's reference files | Excerpts | Allowed for NonCommercial purposes, with attribution | **Yes** for the skill's files, which are given to Claude; and for any commercial edition |
| Explanations or worked examples adapted from the books | Adaptation | Allowed for NonCommercial purposes, and the adaptation must then be licensed under CC BY-NC-SA or a compatible license (section 3(b)) | **Yes** for the skill, whose MIT license is not compatible with ShareAlike. Not intended: the project writes its own examples |
| A paid edition that includes or serves the books' content | Commercial redistribution | **Not allowed** by the license | **Yes**: a separate license from OpenStax, if one is available |
| Training or fine-tuning a model on the books | Ingestion | Not addressed by the license | **Yes**. Not intended: the project trains no model |

## Draft message

The bracketed items are filled in by the product owner. OpenStax's permissions contact is *to confirm* on its website; this draft does not guess an address.

> **Subject:** Permission inquiry: citing two OpenStax statistics books in an open-source AI-assisted statistics tool
>
> Dear OpenStax team,
>
> I maintain StatEvidence AI (https://github.com/hbezverkov/stat-evidence-ai), an open-source, MIT-licensed skill for Anthropic's Claude. It checks the quality of business data and computes statistics with a deterministic Python engine that runs without any AI service; Claude explains the engine's results.
>
> The project links to *Introductory Statistics 2e* and *Introductory Business Statistics 2e* as references for human readers. Because the preface of the books asks for prior written permission before they are used with generative AI, the skill tells Claude never to open the books and to give the user the link instead. No text, figure, table or exercise from the books is stored in the project.
>
> I would like to ask:
>
> 1. Is it acceptable to cite the books by title, authors, edition, chapter and section number and title, with a link, for human readers, and which form of attribution do you prefer?
> 2. May Claude open a cited section of a book when a user asks, to check that the section matches the method and to point the user to it, without storing, quoting or reproducing its text? If so, on which conditions?
> 3. Does your restriction apply to a list of section numbers and titles that a person prepares and that ships with the skill?
> 4. If a paid edition of the tool is offered in the future, is a license available for these uses, and whom should I contact?
>
> We do not ask to reproduce, adapt, redistribute or train on the books. We would follow your attribution requirements, and remove any reference on request.
>
> Thank you for your time.
>
> [Name]
> [Contact address]

## Before sending

1. The product owner approves sending it (D-109).
2. A person checks, on the books' own pages, the editions, publication dates and ISBNs, the license, and the exact wording of the AI restriction, and corrects this draft. Claude does not open those pages.
3. The product owner finds OpenStax's permissions contact and sends the message.
4. The date sent, and any reply, are recorded in the decision log under D-02. Until a written permission is received, the skill's rule stays as it is: Claude never opens or loads the books.
