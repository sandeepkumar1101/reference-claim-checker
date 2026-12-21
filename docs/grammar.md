# Supported grammar

This is a deliberately limited grammar, not a general English parser:

- Subjects and objects are one alphabetic word, optionally preceded by `the`. Indefinite noun phrases (`a`/`an`) and pronouns request review because their referents may differ. Unicode letters, internal hyphens, and apostrophes are accepted. Determiners remain significant: `company` and `the company` are not automatically equated.
- Present-tense verbs: `support`, `offer`, `accept`, `require`, `include`, `provide`, `allow`, and `permit`, plus their third-person singular forms. Entities and product names are not hard-coded.
- Explicit negation: `does not` / `do not` followed by a supported verb.
- Positive object coordination: `The library accepts cards and cash.` yields two claims. Shared negation over coordinated objects is ambiguous and is not split.
- `but` can join complete clauses or reuse the preceding subject: `The library accepts cards but does not accept cash.`
- The narrow availability construction: `<subject> is/are [not] available`, or positive `<subject> is/are available only with <noun>`. Matching conditions can support an identical claim; omitting a reference condition requests review. Negation combined with `only with` is ambiguous and requests review.
- Questions ending in `?` and standalone `hello`, `hi`, `thanks`, or `thank you` are ignored. Other unrecognized sentences remain visible for review, including fragments or opinions that the grammar cannot classify confidently.

Disjunctions, pronouns, modality, quantities, dates, unrestricted conditions, and unfamiliar constructions are not simplified into confident verdicts. An unparsed answer sentence gets `NOT_MENTIONED / AMBIGUOUS_SCOPE` and `review_required: true`, even when its exact wording appears in the reference.
