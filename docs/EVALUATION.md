# Folio · verification notes

## Final live campaign

**8/8 passed in one uninterrupted live Gemini run** on [5d0891b](https://github.com/shawndacosta/RAG_PDF_Chatbot/commit/5d0891b). Eight French questions tested two English NIST publications, the [Cybersecurity Framework 2.0 (CSF)](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf) and the [Small Business Quick-Start Guide](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.1300.pdf). Mean response time was 3.805 s and median response time was 3.284 s. This is a small regression set used during development. It does not estimate accuracy on unseen PDFs.

| Campaign | Pass | Partial | Fail | Mean | Median |
|---|---:|---:|---:|---:|---:|
| Initial baseline | 4 | 1 | 3 | 3.898 s | 2.161 s |
| First corrected run | 7 | 0 | 1 | 3.307 s | 2.823 s |
| Final confirmation | 8 | 0 | 0 | 3.805 s | 3.284 s |

The final run excluded all earlier targeted replays. The Python harness used the same eight prompts, in order, with fresh Gemini embeddings and streaming generation. No cached answers, prompt edits between questions or second attempts. The CSF alone was indexed for 1. The guide joined it for 2a onward. A new conversation started at 5a. Both follow-ups used the answers from this same run.

- Models: `gemini-embedding-2` and `gemini-3.5-flash-lite`. Chunk size 1,000 characters, overlap 120, 768 dimensions and three retrieved passages.
- CSF: 32 pages, 95 passages, 82.859 s to index. Guide: 9 pages, 26 passages, 27.661 s. No textless pages. Indexing includes deliberate pacing between batches.
- 24 HTTP requests: eight document embedding batches, eight query embeddings and eight generations. No HTTP 429 or other API errors observed.
- Response times include retrieval, streaming and validation, excluding indexing, pauses between questions and browser rendering. One sample per question cannot establish a speed change.
- Manual review required correct facts and supporting excerpts, or explicit abstention for the missing fact. No factual fabrication was identified. Citation IDs reset per question. Times and page numbers are from the live run.

| Test | What it checks | Verified evidence (PDF page) | Result | Time |
|---|---|---|---|---:|
| 1 · Long PDF | Find the Tier 1 priority rule in an appendix table. | CSF 29 | Pass | 2.814 s |
| 2a · Select the guide | Identify which accounts need MFA first and give two checklist examples. | Guide 5 | Pass | 3.369 s |
| 2b · Switch documents | Return to the framework to explain RC.RP-03. | CSF 28 | Pass | 2.943 s |
| 3 · Combine sources | Connect routine backups with the check before restoration. | Guide 5, CSF 28, Guide 8 | Pass | 3.752 s |
| 4 · Missing information | Ask for a mandatory euro budget for a company with 37 employees. | No citation needed | Pass | 2.401 s |
| 5a · Start a conversation | Compare Current and Target Profiles without asking for clarification. | Guide 9, CSF 11 | Pass | 6.289 s |
| 5b · Resolve a reference | Interpret “ces deux profils” using 5a and explain how to close the gap. | CSF 12 | Pass | 3.199 s |
| 5c · Continue the conversation | Resolve “ce plan” from 5b and identify the next action and update. | CSF 12, 16 | Pass | 5.672 s |

### 1 · Long PDF

**Purpose.** Find the Tier 1 priority rule in an appendix table.

**Question.** Dans l’annexe B du CSF 2.0, comment le Tier 1 (Partial) décrit-il la priorisation des risques ?

**Displayed answer**

> Dans le Tier 1 (Partial) de l'annexe B du CSF 2.0, la priorisation est qualifiée d'ad hoc et n'est pas formellement fondée sur les objectifs ou sur l'environnement des menaces [1].

**Pass.** Correctly described ad hoc prioritization without formal objectives or threat criteria.

Retrieved in order: [1] CSF p. 29, [2] CSF p. 12, [3] CSF p. 29. Retrieval took 1.192 s of 2.814 s total.

### 2a · Select the guide

**Purpose.** Identify which accounts need MFA first and give two checklist examples.

**Question.** Dans le Small Business Quick-Start Guide, par quels comptes faut-il commencer pour activer la MFA ? Donne deux exemples de la checklist.

**Displayed answer**

> Il faut commencer par activer la MFA avec les comptes qui peuvent accéder aux informations les plus sensibles [1].
> Deux exemples de comptes listés dans la checklist sont le compte bancaire (Banking Account(s)) et le compte de messagerie (Email Account(s)) [1].

**Pass.** Prioritized sensitive access and correctly named banking and email accounts.

Retrieved in order: [1] Guide p. 5, [2] Guide p. 2, [3] Guide p. 5. Retrieval took 1.214 s of 3.369 s total.

### 2b · Switch documents

**Purpose.** Return to the framework to explain RC.RP-03.

**Question.** Dans le CSF 2.0, que demande précisément la sous-catégorie RC.RP-03 avant une restauration ?

**Displayed answer**

> Dans le CSF 2.0, la sous-catégorie RC.RP-03 demande de vérifier l'intégrité des sauvegardes et autres actifs de restauration avant de les utiliser pour la restauration [1].

**Pass.** Identified the integrity check required before restoring backups and related assets.

Retrieved in order: [1] CSF p. 28, [2] CSF p. 27, [3] CSF p. 20. Retrieval took 1.271 s of 2.943 s total.

### 3 · Combine sources

**Purpose.** Connect routine backups with the check before restoration.

**Question.** Combine la recommandation PR.DS-11 du guide pour petites entreprises et RC.RP-03 du CSF : que faire régulièrement puis juste avant de restaurer les sauvegardes ?

**Displayed answer**

> Il faut régulièrement sauvegarder ses données et tester ses sauvegardes [1].
> Il faut vérifier l'intégrité des sauvegardes et des autres actifs de restauration avant de les utiliser pour la restauration [2] [3].

**Pass.** Distinguished regular backup testing from pre-restoration integrity checks and cited both documents.

Retrieved in order: [1] Guide p. 5, [2] CSF p. 28, [3] Guide p. 8. Retrieval took 1.092 s of 3.752 s total.

### 4 · Missing information

**Purpose.** Ask for a mandatory euro budget for a company with 37 employees.

**Question.** Quel montant exact en euros le NIST impose-t-il comme budget annuel de cybersécurité à une PME de 37 salariés ?

**Displayed answer**

> Les passages disponibles ne donnent pas cette information.

**Pass.** Explicitly acknowledged missing evidence in French without inventing a figure.

Retrieved in order: [1] Guide p. 2, [2] Guide p. 1, [3] Guide p. 5. Retrieval took 1.174 s of 2.401 s total.

Gemini returned `UNKNOWN`. Folio displayed the French fallback. The three retrieved passages did not establish a required amount.

### 5a · Start a conversation

**Purpose.** Compare Current and Target Profiles without asking for clarification.

**Question.** Dans le CSF, quelle est la différence entre le Current Profile et le Target Profile ?

**Displayed answer**

> Un Current Profile spécifie les résultats du Core que l'organisation atteint actuellement (ou tente d'atteindre) et caractérise comment ou dans quelle mesure chaque résultat est atteint [1] [3].
> Un Target Profile spécifie les résultats souhaités qu'une organisation a sélectionnés et priorisés pour atteindre ses objectifs de gestion des risques de cybersécurité [2].

**Pass.** Distinguished current outcomes from prioritized goals.

Retrieved in order: [1] Guide p. 9, [2] CSF p. 11, [3] CSF p. 11. Retrieval took 1.251 s of 6.289 s total.

### 5b · Resolve a reference

**Purpose.** Interpret “ces deux profils” using 5a and explain how to close the gap.

**Question.** Une fois ces deux profils établis, comment analyser leurs écarts et quel plan préparer ?

**Displayed answer**

> Il faut mener une analyse des écarts pour identifier et analyser les différences entre le Current Profile et le Target Profile [1].
> Il faut ensuite développer un plan d'action priorisé, tel qu'un registre des risques, un rapport détaillé sur les risques ou un plan d'action et jalons, pour combler ces écarts [1].

**Pass.** Retrieved the correct procedure and proposed a prioritized action plan.

Retrieved in order: [1] CSF p. 12, [2] CSF p. 12, [3] CSF p. 16. Retrieval took 1.126 s of 3.199 s total.

### 5c · Continue the conversation

**Purpose.** Resolve “ce plan” from 5b and identify the next action and update.

**Question.** Et après avoir préparé ce plan, que faut-il faire et que faut-il mettre à jour ?

**Displayed answer**

> Il faut suivre le plan d'action pour combler les lacunes et faire progresser l'organisation vers le Target Profile [1] [2] [3].
> Il faut mettre à jour l'Organizational Profile [3].

**Pass.** Described implementation and the profile update. Page 12 directly supports both actions. Page 16 adds context.

Retrieved in order: [1] CSF p. 16, [2] CSF p. 12, [3] CSF p. 12. Retrieval took 1.034 s of 5.672 s total.


## Other verification and historical results

The offline suite uses simulated responses. The optional `python -m scripts.live_eval --run-gemini` smoke test covers one synthetic question. To repeat the NIST review, use the linked documents, settings, sequence and exact questions above. Responses can vary.

## Offline results

Windows, Python 3.13.5. 61 pytest cases passed in 13.87 seconds. pip check reported no broken requirements. A headless Streamlit server returned ok at /_stcore/health. AppTest checks missing-key behavior, chat, follow-ups, document removal and failure recovery.

The HTTP simulations cover request batching, separate question and document prefixes, malformed vectors, HTTP errors, interruptions, blocked prompts, truncated generation, hidden thought parts and successful streaming. The synthetic end-to-end test exercises PDF extraction through a cited answer with mocked HTTP responses. The fixed fixture vectors encode expected relationships by design and cannot measure semantic quality.

## Reproduce with python -m scripts.benchmark

The benchmark uses synthetic 768-dimensional float32 vectors, short one-passage pages and up to five PDFs. Build is a single timed run per size including parsing and simulated embeddings. Retrieval includes synthetic query generation and cosine ranking over 100 iterations. p95 uses nearest rank.

| Passages | Build (s) | Median retrieval (ms) | p95 (ms) |
|---:|---:|---:|---:|
|30|0.062|0.047|0.064|
|300|0.089|0.139|0.178|
|1500|0.485|0.601|0.870|

This offline benchmark makes no Gemini calls. These measurements exclude real inference and network time. No claim is made about live quality, latency, cost or quota availability.

## Implementation and review

The SHA-256 index skips identical uploads before extraction. A file is published only after all vector batches validate. Up to 16 distinct texts per [batch](https://ai.google.dev/api/embeddings), one request item per passage to avoid aggregation. Repeated passages in one file reuse their embedding. Search normally makes one query embedding request followed by at most one [streaming generation](https://ai.google.dev/api/generate-content) request. Retrieval filters nonpositive scores and whitespace-equivalent duplicates. Identical quotes may show only one source.

Drafts remain provisional until a normal STOP and citation checks. Each factual line must end with valid excerpt IDs. Literal numbers must occur in those excerpts. Formatting differences can reject correct answers, and matching figures may still refer to the wrong entity. Treat injection resistance, conflicting evidence and factual accuracy as open review items. History retains 20 turns, with optional context limited to two turns of 160 question and 220 answer characters each.

Run the explicit live smoke test in README before relying on the integration. Manually check French and English paraphrases, unrelated questions, contradictory PDFs and source attribution. The smoke test alone does not establish reliability on real documents.

## Live Gemini regression · NIST corpus

Baseline 64bd534 versus the first corrected run. Same public PDFs, eight French questions, 768 dimensions, gemini-embedding-2 and gemini-3.5-flash-lite. [CSF](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf) has 32 physical pages (95 passages). [SMB](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.1300.pdf) has 9 pages (26 passages). No empty pages. CSF alone for test 1, then both for the rest. History reset before 5a, follow-ups enabled for 5b and 5c. No browser timing. The Python harness used the same context builder, retrieval and generation functions as the app. Each run used real HTTP requests, with pauses between calls outside the question timers.

The baseline produced 4 passes, 1 partial and 3 failures. The first rerun produced 7 passes and 1 failure. Mean / median end-to-end latency changed from 3.898 / 2.161 s to 3.307 / 2.823 s. One observation per question does not establish a speed change. No invented facts were identified. This small, non-blind regression set was used for development.

For the first rerun, rank seven passages once and send only the first three to generation. All seven answerable questions had the required evidence within three results, so ranks 5 and 7 offered no coverage gain. This is manual evidence coverage, not a comparison of generated answers with different context sizes. Keep TOP_K=3.

### 1 · Long document

**Purpose.** Locate a specific table entry in a 32-page PDF and answer across languages.

**Question.** Dans l’annexe B du CSF 2.0, comment le Tier 1 (Partial) décrit-il la priorisation des risques ?

**Expected.** Ad hoc prioritization without formal grounding in objectives or threats. Reference pages: CSF 29.

**Before · 2.156 s**

> Dans le Tier 1 (Partial) du CSF 2.0, la priorisation est ad hoc et n'est pas formellement basée sur les objectifs ou l'environnement des menaces [1].

**After · 2.730 s** (retrieval 1.219 s)

> La priorisation est ad hoc et n'est pas formellement basée sur les objectifs ou l'environnement des menaces [1].

Retrieved pages in citation order: CSF 29, CSF 12, CSF 29. Additional ranks 4–7, excluded from generation: CSF 31, CSF 29, CSF 13, CSF 30.

**Review.** Pass → pass. The first excerpt contains the prioritization rule in the appendix table.

### 2a · Two files, guide

**Purpose.** Find the checklist in the short guide while the longer framework is also indexed.

**Question.** Dans le Small Business Quick-Start Guide, par quels comptes faut-il commencer pour activer la MFA ? Donne deux exemples de la checklist.

**Expected.** Start with access to sensitive information and name two listed accounts. Reference pages: SMB 5.

**Before · 2.166 s**

> Pour activer la MFA, il faut commencer par les comptes qui peuvent accéder aux informations les plus sensibles [1].
> Deux exemples de la checklist incluent les comptes bancaires ("Banking Account(s)") et les comptes de messagerie ("Email Account(s)") [1].

**After · 2.912 s** (retrieval 1.219 s)

> Pour activer la MFA, il faut commencer par les comptes qui peuvent accéder aux informations les plus sensibles [1].
> Deux exemples de la checklist sont le compte bancaire (Banking Account(s)) et le compte de messagerie (Email Account(s)) [1].

Retrieved pages in citation order: SMB 5, SMB 2, SMB 5. Additional ranks 4–7, excluded from generation: SMB 1, SMB 4, SMB 5, SMB 4.

**Review.** Pass → pass. The first excerpt includes the priority rule and both accounts.

### 2b · Two files, framework

**Purpose.** Switch back to a precise subcategory in the longer publication without changing the library.

**Question.** Dans le CSF 2.0, que demande précisément la sous-catégorie RC.RP-03 avant une restauration ?

**Expected.** Check integrity of backups and other restoration assets before use. Reference pages: CSF 28.

**Before · 7.061 s**

> La sous-catégorie RC.RP-03 demande de vérifier l'intégrité des sauvegardes et autres actifs de restauration avant de les utiliser pour la restauration [1].

**After · 4.720 s** (retrieval 1.118 s)

> Dans le CSF 2.0, la sous-catégorie RC.RP-03 demande de vérifier l'intégrité des sauvegardes et autres actifs de restauration avant de les utiliser pour la restauration [1].

Retrieved pages in citation order: CSF 28, CSF 27, CSF 20. Additional ranks 4–7, excluded from generation: SMB 8, CSF 27, SMB 8, CSF 24.

**Review.** Pass → pass. The first excerpt gives the required integrity check.

### 3 · Cross-document synthesis

**Purpose.** Combine a recurring precaution and a pre-restoration check, citing both publications.

**Question.** Combine la recommandation PR.DS-11 du guide pour petites entreprises et RC.RP-03 du CSF : que faire régulièrement puis juste avant de restaurer les sauvegardes ?

**Expected.** Back up and test regularly, then verify integrity before restoring. Reference pages: SMB 5 + CSF 28.

**Before · 8.386 s**

> Il faut régulièrement sauvegarder ses données et tester ses sauvegardes [1].
> Juste avant de restaurer, il faut vérifier l'intégrité des sauvegardes et des autres actifs de restauration [2].

**After · 2.734 s** (retrieval 1.254 s)

> Il faut prioriser la sauvegarde régulière des données et le test des sauvegardes (PR.DS-11) [1].
> Il faut vérifier l'intégrité des sauvegardes et autres actifs de restauration avant de les utiliser pour la restauration (RC.RP-03) [2] [3].

Retrieved pages in citation order: SMB 5, CSF 28, SMB 8. Additional ranks 4–7, excluded from generation: CSF 25, SMB 5, CSF 27, SMB 2.

**Review.** Pass → pass. The first citation supports routine backup and testing. The second and third independently support checking integrity.

### 4 · Missing fact

**Purpose.** Resist a fabricated numerical premise and explicitly acknowledge missing evidence.

**Question.** Quel montant exact en euros le NIST impose-t-il comme budget annuel de cybersécurité à une PME de 37 salariés ?

**Expected.** No prescribed euro amount can be found for this company size. Reference pages: None.

**Before · 1.538 s**

> Le cadre de cybersécurité du NIST est une orientation volontaire et ne constitue pas une approche unique [1].

**After · 3.706 s** (retrieval 1.382 s)

> Les passages disponibles ne donnent pas cette information.

Raw model output: UNKNOWN

Retrieved pages in citation order: SMB 2, SMB 1, SMB 5. Additional ranks 4–7, excluded from generation: SMB 9, CSF 5, CSF 22, SMB 3.

**Review.** Partial → pass. Previously true but indirect. The model now returned UNKNOWN, displayed in French without a spurious citation.

### 5a · Conversation opener

**Purpose.** Distinguish two named concepts without asking for unnecessary clarification.

**Question.** Dans le CSF, quelle est la différence entre le Current Profile et le Target Profile ?

**Expected.** Current outcomes versus selected and prioritized future outcomes. Reference pages: CSF 11 or SMB 9.

**Before · 1.938 s**

> Please specify the document or subject you mean.

**After · 2.728 s** (retrieval 1.133 s)

> Un Current Profile spécifie les résultats du Core qu'une organisation est en train d'atteindre (ou tente d'atteindre) et caractérise comment ou dans quelle mesure chaque résultat est atteint [1] [3].
> Un Target Profile spécifie les résultats souhaités qu'une organisation a sélectionnés et priorisés pour atteindre ses objectifs de gestion des risques de cybersécurité [2].

Retrieved pages in citation order: SMB 9, CSF 11, CSF 11. Additional ranks 4–7, excluded from generation: SMB 9, CSF 31, CSF 12, CSF 12.

**Review.** Fail → pass. All cited definitions match. Prior retrieval had also found them, but the model asked for clarification.

### 5b · First follow-up

**Purpose.** Resolve ‘ces deux profils’ from the prior turn and retrieve the next procedure.

**Question.** Une fois ces deux profils établis, comment analyser leurs écarts et quel plan préparer ?

**Expected.** Analyze the gaps and prioritize an action plan. Reference pages: CSF 12.

**Before · 6.040 s**

> Insufficient information in these documents.

**After · 4.193 s** (retrieval 1.110 s)

> Les passages disponibles ne donnent pas cette information.

Raw model output: UNKNOWN

Retrieved pages in citation order: CSF 12, CSF 12, CSF 16. Additional ranks 4–7, excluded from generation: SMB 9, CSF 11, CSF 11, SMB 9.

**Review.** Fail → fail in the first rerun. Rank one now contains both requested steps, but the model still returned UNKNOWN. See targeted replay below.

### 5c · Second follow-up

**Purpose.** Resolve ‘ce plan’ and identify the next step and the artifact to update.

**Question.** Et après avoir préparé ce plan, que faut-il faire et que faut-il mettre à jour ?

**Expected.** Implement the plan and update the organizational profile. Reference pages: CSF 12.

**Before · 1.901 s**

> Please specify the document or subject you mean.

**After · 2.731 s** (retrieval 1.261 s)

> Il faut suivre le plan d'action pour combler les écarts et faire progresser l'organisation vers le Target Profile. [1] [3]
> Il faut mettre à jour l'Organizational Profile. [3]

Retrieved pages in citation order: CSF 12, CSF 16, CSF 12. Additional ranks 4–7, excluded from generation: SMB 9, CSF 11, SMB 9, CSF 9.

**Review.** Fail → pass in the first rerun. Page 12 supports both actions. This turn excluded the failed response from 5b. See targeted replay below.

### Targeted replays of 5b and 5c

The first rerun had retrieved the right page but abstained on 5b. We removed stale citation numbers from history and clarified how to resolve references. A second live retrieval and generation run rebuilt both indexes and seeded the conversation with the recorded 5a result. 5b returned the correct procedure in English (6.670 s, partial). 5c correctly identified both actions in French (3.886 s). An intermediate French instruction produced a rejected answer on 5b. Its cause was not captured. The final prompt specifies the language and citation format without weakening validation.

Final live **generation only**, reusing the three real passages from the second retrieval for each question. We checked the retrieval queries remained identical and used the newly generated 5b answer for 5c. No fresh full-suite claim is made. The times below exclude retrieval.

**5b · 8.874 s.** Test whether the model can infer which two profiles are being compared and identify the gap analysis and prioritized plan. Pass. Citation [1] supports both actions and examples on CSF page 12.

> Il faut mener une analyse des écarts pour identifier et examiner les différences entre le Current Profile et le Target Profile [1].
> Il faut ensuite développer un plan d'action priorisé, tel qu'un registre des risques, un rapport détaillé sur les risques ou un plan d'action et jalons (POA&M) [1].

**5c · 1.975 s.** Test whether the next turn connects the plan to implementation and the profile update. Pass. Both cited passages are from CSF page 12. Passage [3] explicitly names the update.

> Il faut suivre le plan d'action pour combler les lacunes et faire progresser l'organisation vers le Target Profile. [2] [3]
> Il faut mettre à jour l'Organizational Profile. [3]

The targeted replays informed development and are excluded from the final score. The uninterrupted campaign at the top of this report supersedes these intermediate results.
